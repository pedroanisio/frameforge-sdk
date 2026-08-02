"""Turn a contract rejection into a sentence about the author's own file.

SDK-OWNED MODULE. Unlike everything else under ``src/frameforge_sdk/`` this
file is not extracted from the monorepo; it is declared in
``tooling/extract_sdk.py`` under ``SDK_OWNED``. See that script for why.

WHAT PROBLEM THIS SOLVES
------------------------
The contract is closed, so a mistyped key never reaches a renderer — pydantic
raises. But it raises in the contract's coordinates::

    pages.0.page.layers.0.objects.0.rect.strok_opacity
      Extra inputs are not permitted

while the author is looking at a file with forty ``page.rect(...)`` calls and
no way to tell which one produced object 0 of layer 0 of page 0. The error is
*detected* precisely and *located* not at all.

The missing half was already there. ``provenance.capture_author_site`` records
the file, line and function behind every authored node, keyed by JSON pointer.
Until now that map was built and then thrown away at exactly the moment it
would have paid for itself. This module joins the two:

    my_deck.py:41 in cover_page
      unknown key 'strok_opacity' — did you mean 'stroke_opacity'?

Capture is opt-in (``capture_provenance=True`` or ``FRAMEFORGE_SDK_PROVENANCE=1``)
because a stack per authored node is not free. When it is off the suggestion
still works and :meth:`ExplainedError.format` says how to switch locations on,
rather than quietly reporting less.

WHY A NOTE AND NOT A NEW EXCEPTION
----------------------------------
``build()`` still raises ``pydantic.ValidationError``. That type is API —
``tests/test_authoring.py`` catches it and so does every existing user — so
the explanation is attached with ``add_note`` (PEP 678) rather than by raising
something new. Tracebacks show it, ``except ValidationError`` still works, and
on Python 3.10, where ``add_note`` does not exist, the raw error is unchanged.
The explanation is strictly additive in every version.
"""
from __future__ import annotations

import difflib
import functools
from dataclasses import dataclass
from typing import Any, Union, get_args, get_origin, get_type_hints

from pydantic import BaseModel, ValidationError

from frameforge_sdk.model import model_module
from frameforge_sdk.provenance import PROVENANCE_ENV

__all__ = [
    "DesignProblem",
    "ExplainedError",
    "ExplainedReport",
    "FieldProblem",
    "explain_validation_error",
    "explain_validation_report",
    "explained",
]

#: Shown when nothing could be located, on both report types. Provenance capture
#: is OFF unless asked for, because recording a stack per authored node is not
#: free — and the person reading a diagnostic is exactly the person who would
#: pay that price, so name the switch rather than silently reporting less.
_NO_SITES_HINT = (
    "\n\nNo authoring sites recorded — to get file and line here, build with "
    "DocumentBuilder(capture_provenance=True) or set {env}=1."
)

#: How alike a mistyped key must be to a real one before we name it. Tuned so
#: that a transposition or a dropped letter suggests ('strok_width' ->
#: 'stroke_width', 0.96) but an unrelated word stays silent. Guessing wrongly
#: is worse than not guessing: it sends the author to the wrong fix.
_SUGGESTION_CUTOFF = 0.72


# --------------------------------------------------------------------------- #
#  The findings                                                               #
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class FieldProblem:
    """One rejection, in the author's coordinates rather than the contract's."""

    pointer: str
    """JSON pointer to the offending node, e.g. ``/pages/0/layers/0/objects/0``."""

    key: str | None
    """The field the contract objected to, when the error names one."""

    message: str
    """The contract's own explanation, unedited."""

    kind: str
    """Pydantic's error type, e.g. ``extra_forbidden`` — stable enough to switch on."""

    suggestion: str | None
    """A real key of the same class that the author probably meant."""

    site: dict[str, Any] | None
    """``{file, line, function}`` of the call that authored the node, if captured."""

    def format(self) -> str:
        """One or two lines, leading with wherever the author can act."""
        if self.site:
            where = f"{self.site.get('file')}:{self.site.get('line')}"
            function = self.site.get("function")
            if function and function != "<module>":
                where += f" in {function}"
        else:
            where = self.pointer or "<document root>"

        detail = self.message
        if self.kind == "extra_forbidden" and self.key:
            detail = f"unknown key {self.key!r}"
            if self.suggestion:
                detail += f" — did you mean {self.suggestion!r}?"
        elif self.key:
            detail = f"{self.key}: {self.message}"
        return f"{where}\n  {detail}"

    def to_dict(self) -> dict[str, Any]:
        """JSON-safe form, for an MCP server or any other machine reader."""
        return {
            "pointer": self.pointer,
            "key": self.key,
            "message": self.message,
            "kind": self.kind,
            "suggestion": self.suggestion,
            "site": dict(self.site) if self.site else None,
        }


@dataclass(frozen=True)
class ExplainedError:
    """Every problem in one rejected document."""

    problems: tuple[FieldProblem, ...]

    def __bool__(self) -> bool:
        return bool(self.problems)

    def __len__(self) -> int:
        return len(self.problems)

    @property
    def located(self) -> bool:
        """True when at least one problem carries an authoring site."""
        return any(problem.site for problem in self.problems)

    def format(self) -> str:
        body = "\n".join(problem.format() for problem in self.problems)
        if self.problems and not self.located:
            body += _NO_SITES_HINT.format(env=PROVENANCE_ENV)
        return body

    def to_dict(self) -> dict[str, Any]:
        return {
            "problems": [problem.to_dict() for problem in self.problems],
            "located": self.located,
        }


# --------------------------------------------------------------------------- #
#  Walking the contract to find the class an error is about                   #
# --------------------------------------------------------------------------- #
_HINTS: dict[type, dict[str, Any]] = {}


def _hints(cls: type[BaseModel]) -> dict[str, Any]:
    """Resolved annotations for ``cls``.

    The contract is written under ``from __future__ import annotations``, so a
    ``FieldInfo.annotation`` can still be a bare ``ForwardRef``; pydantic
    resolved it when it built the core schema but never wrote the resolution
    back. Without this the walk stops at the first forward-referenced field.
    """
    if cls not in _HINTS:
        try:
            _HINTS[cls] = get_type_hints(cls, include_extras=True)
        except Exception:  # pragma: no cover - a contract that cannot self-resolve
            _HINTS[cls] = {}
    return _HINTS[cls]


def _unwrap(annotation: Any) -> Any:
    """See through ``Annotated[...]`` to the type underneath."""
    while hasattr(annotation, "__metadata__"):
        annotation = get_args(annotation)[0]
    return annotation


def _union_members(annotation: Any) -> list[Any]:
    annotation = _unwrap(annotation)
    if get_origin(annotation) is Union:
        return [a for a in get_args(annotation) if a is not type(None)]
    try:  # `X | Y` on 3.10+
        import types as _types

        if isinstance(annotation, _types.UnionType):
            return [a for a in get_args(annotation) if a is not type(None)]
    except Exception:  # pragma: no cover
        pass
    return []


_TAGS: dict[type, frozenset[str]] = {}


def _tags_of(cls: Any) -> frozenset[str]:
    """Every single-valued ``Literal`` a model pins, i.e. its discriminator(s).

    The contract does not use one discriminator field: visual objects tag
    themselves with ``type`` (``"rect"``), page producers with ``mode``
    (``"page"``). Reading whichever field is pinned to exactly one literal
    covers both without this module having to keep a list of field names that
    the contract is free to extend.
    """
    if not (isinstance(cls, type) and issubclass(cls, BaseModel)):
        return frozenset()
    if cls not in _TAGS:
        tags = set()
        for name, field in cls.model_fields.items():
            values = get_args(_unwrap(_hints(cls).get(name, field.annotation)))
            if len(values) == 1 and isinstance(values[0], str):
                tags.add(values[0])
        _TAGS[cls] = frozenset(tags)
    return _TAGS[cls]


def _descend(annotation: Any, segment: Any) -> Any:
    """Follow one segment of a pydantic error location into the contract."""
    annotation = _unwrap(annotation)

    if isinstance(segment, int):
        origin = get_origin(annotation)
        if origin in (list, tuple, set, frozenset):
            args = get_args(annotation)
            return args[0] if args else None
        # An index into a union of containers: try each member.
        for member in _union_members(annotation):
            found = _descend(member, segment)
            if found is not None:
                return found
        return None

    # A string segment is either a discriminator tag selecting a union member,
    # or a field name on a model.
    members = _union_members(annotation)
    if members:
        for member in members:
            if segment in _tags_of(member):
                return member
        for member in members:
            found = _descend(member, segment)
            if found is not None:
                return found
        return None

    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if segment in _tags_of(annotation):
            return annotation  # the tag repeated for a single-member union
        field = annotation.model_fields.get(segment)
        if field is None:
            for name, candidate in annotation.model_fields.items():
                if (candidate.alias or name) == segment:
                    field = candidate
                    segment = name
                    break
        if field is None:
            return None
        return _hints(annotation).get(segment, field.annotation)

    if get_origin(annotation) is dict:
        args = get_args(annotation)
        return args[1] if len(args) == 2 else None

    return None


def _class_at(location: tuple[Any, ...]) -> type[BaseModel] | None:
    """The contract class that owns the node at ``location``, if resolvable."""
    try:
        annotation: Any = model_module().Document
        for segment in location:
            annotation = _descend(annotation, segment)
            if annotation is None:
                return None
        annotation = _unwrap(annotation)
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            return annotation
        members = _union_members(annotation)
        return members[0] if len(members) == 1 else None
    except Exception:  # pragma: no cover - explanation must never mask the error
        return None


def _legal_keys(cls: type[BaseModel]) -> list[str]:
    return [field.alias or name for name, field in cls.model_fields.items()]


# --------------------------------------------------------------------------- #
#  Joining an error location to an authoring site                             #
# --------------------------------------------------------------------------- #
def _pointer_prefixes(provenance: dict[str, Any]) -> set[str]:
    prefixes = {""}
    for key in provenance:
        parts = [p for p in key.split("/") if p]
        for depth in range(len(parts) + 1):
            prefixes.add("".join(f"/{p}" for p in parts[:depth]))
    return prefixes


def _site_for(location: tuple[Any, ...], provenance: dict[str, Any],
              prefixes: set[str]) -> tuple[str, dict[str, Any] | None]:
    """The deepest authored node on the way to ``location``.

    Error locations carry discriminator tags that JSON pointers do not
    (``.../objects/0/rect/stroke_width`` versus ``/pages/0/layers/0/objects/0``),
    so this walks segment by segment and steps over anything that is not a real
    pointer segment, rather than stopping at the first mismatch.
    """
    pointer = ""
    for segment in location:
        candidate = f"{pointer}/{segment}"
        if candidate in prefixes:
            pointer = candidate
    site = provenance.get(pointer)
    return pointer, dict(site) if isinstance(site, dict) else None


def explain_validation_error(
    error: ValidationError, provenance: dict[str, Any] | None = None
) -> ExplainedError:
    """Re-express ``error`` in the author's coordinates.

    ``provenance`` is a :meth:`~frameforge_sdk.DocumentBuilder.provenance_map`
    result. It is optional and may be empty: without it every problem is still
    reported, with its JSON pointer standing in for a file and a line.
    """
    provenance = provenance or {}
    prefixes = _pointer_prefixes(provenance)
    problems: list[FieldProblem] = []

    for raw in error.errors():
        location = tuple(raw.get("loc", ()))
        pointer, site = _site_for(location, provenance, prefixes)
        key = location[-1] if location and isinstance(location[-1], str) else None
        kind = str(raw.get("type", ""))

        suggestion = None
        if kind == "extra_forbidden" and key:
            owner = _class_at(location[:-1])
            if owner is not None:
                close = difflib.get_close_matches(
                    key, _legal_keys(owner), n=1, cutoff=_SUGGESTION_CUTOFF)
                suggestion = close[0] if close else None

        problems.append(FieldProblem(
            pointer=pointer,
            key=key,
            message=str(raw.get("msg", "")),
            kind=kind,
            suggestion=suggestion,
            site=site,
        ))

    return ExplainedError(problems=tuple(problems))


# --------------------------------------------------------------------------- #
#  The wiring                                                                 #
# --------------------------------------------------------------------------- #
# --------------------------------------------------------------------------- #
#  Design diagnostics — the same join, for the other reporter                  #
#                                                                              #
#  A contract rejection is not the only thing that reaches an author in the     #
#  DOCUMENT's coordinates rather than their own. `validate_static_rules` (the   #
#  engine's rules, text fit, collisions) and `lint_deprecations` (retired       #
#  spellings) both answer with a `ValidationReport` whose every `Issue` carries #
#  a JSON pointer — the very keys `provenance_map()` is keyed by. So the join   #
#  was already built and simply wired to one of its two users.                  #
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class DesignProblem:
    """One reported issue, in the author's coordinates rather than the document's."""

    rule_id: str
    """The rule that fired, e.g. ``deprecated-alias-circle`` — stable to switch on."""

    severity: str
    """``error``, ``warning``, or an advisory level such as ``info``."""

    path: str
    """The JSON pointer the validator reported, e.g. ``/pages/0/layers/0/objects/0``."""

    message: str
    """The validator's own explanation, unedited."""

    site: dict[str, Any] | None
    """``{file, line, function}`` of the call that authored the node, if captured."""

    def format(self) -> str:
        """One or two lines, leading with wherever the author can act."""
        if self.site:
            where = f"{self.site.get('file')}:{self.site.get('line')}"
            function = self.site.get("function")
            if function and function != "<module>":
                where += f" in {function}"
        else:
            where = self.path or "<document root>"
        return f"{where}\n  [{self.severity}] {self.rule_id}: {self.message}"

    def to_dict(self) -> dict[str, Any]:
        """JSON-safe form, for an MCP server or any other machine reader."""
        return {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "path": self.path,
            "message": self.message,
            "site": dict(self.site) if self.site else None,
        }


@dataclass(frozen=True)
class ExplainedReport:
    """Every diagnostic in one validated document, located."""

    problems: tuple[DesignProblem, ...]
    ok: bool = True
    """The verdict carried through from the report, so a caller that only holds
    the explanation still knows whether the document passed."""

    def __bool__(self) -> bool:
        return bool(self.problems)

    def __len__(self) -> int:
        return len(self.problems)

    @property
    def located(self) -> bool:
        """True when at least one problem carries an authoring site."""
        return any(problem.site for problem in self.problems)

    @property
    def errors(self) -> tuple[DesignProblem, ...]:
        """Problems that make the document invalid."""
        return tuple(p for p in self.problems if p.severity == "error")

    @property
    def warnings(self) -> tuple[DesignProblem, ...]:
        return tuple(p for p in self.problems if p.severity == "warning")

    @property
    def notices(self) -> tuple[DesignProblem, ...]:
        """Everything below a warning — advisories such as ``info``.

        Named rather than lumped into `warnings` because a deprecation advisory
        and a rule violation call for different responses, and a caller that
        gates on severity should not have to re-derive the ladder.
        """
        return tuple(p for p in self.problems if p.severity not in ("error", "warning"))

    def format(self) -> str:
        body = "\n".join(problem.format() for problem in self.problems)
        if self.problems and not self.located:
            body += _NO_SITES_HINT.format(env=PROVENANCE_ENV)
        return body

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "located": self.located,
            "problems": [problem.to_dict() for problem in self.problems],
        }


def explain_validation_report(
    report: Any, provenance: dict[str, Any] | None = None
) -> ExplainedReport:
    """Re-express a :class:`~frameforge_sdk.validate.ValidationReport` in the
    author's coordinates.

    Works for any producer of that type — :func:`~frameforge_sdk.validate.
    validate_static_rules` and :func:`~frameforge_sdk.lint_deprecations` today —
    because it is typed on the report, not on whoever made it.

    ``provenance`` is a :meth:`~frameforge_sdk.DocumentBuilder.provenance_map`
    result. It is optional and may be empty: without it every issue is still
    reported, with its JSON pointer standing in for a file and a line.
    """
    provenance = provenance or {}
    prefixes = _pointer_prefixes(provenance)
    problems: list[DesignProblem] = []

    for issue in getattr(report, "issues", ()):
        path = str(getattr(issue, "path", "") or "")
        # An `Issue.path` is already a JSON pointer, but it can point DEEPER than
        # any authored node (`.../objects/0/style/fill`). Walking it segment by
        # segment finds the deepest node that was actually authored, which is the
        # line the author can act on — the same rule the error path uses.
        _, site = _site_for(tuple(p for p in path.split("/") if p), provenance, prefixes)
        problems.append(DesignProblem(
            rule_id=str(getattr(issue, "rule_id", "") or ""),
            severity=str(getattr(issue, "severity", "") or ""),
            path=path,
            message=str(getattr(issue, "message", "") or ""),
            site=site,
        ))

    return ExplainedReport(tuple(problems), ok=bool(getattr(report, "ok", True)))


def attach_report_explanation(error: Any, provenance: dict[str, Any] | None) -> None:
    """Attach a design explanation to a raised error as a PEP 678 note.

    Best effort, for the same reason :func:`attach_explanation` is: an explainer
    that raises would replace a precise diagnostic with a bug in the explainer.
    """
    try:
        report = explain_validation_report(getattr(error, "report", None), provenance)
        if not report.problems:
            return
        note = error.add_note  # absent on Python 3.10; nothing else to do there
    except Exception:  # pragma: no cover
        return
    try:
        note("\nAuthored at:\n" + report.format())
    except Exception:  # pragma: no cover
        return


def attach_explanation(error: ValidationError, provenance: dict[str, Any] | None) -> None:
    """Attach the explanation to ``error`` as a PEP 678 note, best effort.

    Deliberately swallows everything: an explanation that raises would replace
    a precise contract error with a bug in the explainer, which is strictly
    worse than the message we started with.
    """
    try:
        report = explain_validation_error(error, provenance)
        if not report.problems:
            return
        note = error.add_note  # absent on Python 3.10; nothing else to do there
    except Exception:  # pragma: no cover
        return
    try:
        note("\nAuthored at:\n" + report.format())
    except Exception:  # pragma: no cover
        return


def explained(method):
    """Wrap a builder method so a rejection carries its authoring sites.

    Applied by the extraction script to ``DocumentBuilder.build``, ``.build_dict``
    and ``.write`` — the places that hold both the document and its provenance
    map at the moment something says no.

    Both kinds of "no" are handled, because an author does not experience them
    as different problems: the CONTRACT's rejection (``ValidationError``, from
    ``build``) and the STATIC RULES' (``StaticValidationError``, from
    ``write(fail_on_error=True)``) are each reported in the document's
    coordinates and each need to be re-expressed in the author's.
    """
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except Exception as exc:
            # Imported here, not at module scope: `validate` reaches for the
            # engine and this module is imported by `author`, which every
            # document build goes through.
            from frameforge_sdk.validate import StaticValidationError

            if not isinstance(exc, (ValidationError, StaticValidationError)):
                raise
            provenance: dict[str, Any] | None
            try:
                provenance = self.provenance_map()
            except Exception:  # pragma: no cover
                provenance = None
            if isinstance(exc, ValidationError):
                attach_explanation(exc, provenance)
            else:
                attach_report_explanation(exc, provenance)
            raise

    return wrapper
