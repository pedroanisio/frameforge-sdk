#!/usr/bin/env python3
"""audit_api_coverage.py — can the SDK express every class and key in the contract?

WHY THIS EXISTS
---------------
`frameforge-api` owns the contract: ~200 Pydantic classes reachable from
`Document`, each with a closed (`extra="forbid"`) set of keys. `frameforge-sdk`
authors documents against it by lowering to plain dicts and validating at
`build()`. Because most builders end in `**fields: Any`, it is tempting to
assume everything is expressible and never check. That assumption hides two
real failure modes:

  1. a contract class the SDK has no way to reach, because no builder produces
     the container it lives in;
  2. a key that IS accepted at author time but is silently DROPPED by the
     SDK's own round trip (`to_plain_dict` dumps `by_alias=True,
     exclude_none=True`, and alias pairs collapse) — the author writes it, the
     document validates, and the key is simply gone downstream.

The second is the dangerous one: it fails quietly, at author time, in the
direction that looks like success.

WHAT IS ACTUALLY ASSERTED
-------------------------
Three lanes, reported separately because they prove different things:

  A. NAMED SURFACE (static).  Does the SDK mention this class/key by name —
     a discriminator literal it emits, a keyword parameter, a dict key it
     writes? Evidence is an AST scan of `src/frameforge_sdk/**/*.py`. This is
     ergonomics, not reachability: a key with no named helper is still
     writable through `**fields`.

  B. EXPRESSIBILITY (dynamic, the real assertion).  For every class, a payload
     is synthesised with EVERY key it accepts, planted at its shortest path
     from `Document`, and pushed through the SDK's own surface:
     `validate_document` then `to_plain_dict`. The output is navigated back to
     the planted node and its keys are diffed against the input. A key that
     went in and did not come out is BLOCKED — a defect, and the reason this
     script exits non-zero. A key that comes back under a different name
     (`Style.dash` is stored as `stroke_dasharray`) is NORMALIZED, not lost;
     the two are told apart by re-running without the key and seeing what the
     output stops gaining.

  C. AUTHORING PASSTHROUGH (dynamic).  For every member of the `VisualObject`
     union, the same payload is additionally pushed through `DocumentBuilder`
     / `PageBuilder.add()` — the path a human actually writes — and diffed
     again. This catches drops introduced by the builders (`_coerce_handles`,
     provenance stamping) rather than by the model dump.

WHAT IT DOES NOT CLAIM
----------------------
A class the synthesiser cannot build a valid instance for is reported
UNPROVEN, never "covered" and never "blocked"; likewise a key the contract
refuses to hold alongside its siblings is reported with no verdict rather than
counted as covered. Those are limits of this audit, not verdicts on the SDK,
and they get their own columns so the numbers cannot be mistaken for coverage.
`--strict-unproven` turns them into a failure for callers who want the audit
to be total.

The audit is only worth its exit code if it can fail. It was checked against a
deliberately sabotaged `to_plain_dict` that eats `Rect.opacity`: the run turns
BLOCKED and names the key.

Usage:
    python tooling/audit_api_coverage.py              # human report, exit 1 on BLOCKED
    python tooling/audit_api_coverage.py --json OUT   # machine-readable
    python tooling/audit_api_coverage.py --strict     # also fail on unnamed keys
    python tooling/audit_api_coverage.py --show CLASS # explain one class
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
import types
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Literal, Union, get_args, get_origin, get_type_hints

from pydantic import BaseModel, TypeAdapter, ValidationError
from pydantic.fields import FieldInfo

HERE = Path(__file__).resolve().parents[1]
SDK_SRC = HERE / "src" / "frameforge_sdk"


# --------------------------------------------------------------------------- #
#  Annotation plumbing                                                         #
# --------------------------------------------------------------------------- #
# The contract is written under `from __future__ import annotations`, so a
# `FieldInfo.annotation` can still be a bare `ForwardRef` — pydantic resolved it
# when it built the core schema, but never wrote the resolution back. Resolving
# per class against its own module is what makes the walk see `Paint` rather
# than `ForwardRef('Optional[Paint]')`, and it is why every annotation in this
# file goes through `annotation_of()` instead of reading the field directly.
_HINTS: dict[type, dict[str, Any]] = {}
_ADAPTERS: dict[Any, TypeAdapter] = {}


def annotation_of(cls: type[BaseModel], name: str, fi: FieldInfo) -> Any:
    """The field's type WITH its constraints reattached.

    `Field(ge=3)` / `Field(min_length=3)` do not live in the annotation —
    pydantic lifts them into `FieldInfo.metadata`, and `get_type_hints` returns
    the bare `int` or `list[Point]`. Synthesising against the bare type is how
    this audit first produced a one-vertex `Polygon` and a two-pointed `Star`:
    both validate as the annotation and are rejected by the model. Folding the
    metadata back into an `Annotated` is what makes a per-field check agree
    with the model that will judge it.
    """
    if cls not in _HINTS:
        try:
            _HINTS[cls] = get_type_hints(cls, include_extras=True)
        except Exception:
            _HINTS[cls] = {}
    resolved = _HINTS[cls].get(name, fi.annotation)
    if not fi.metadata:
        return resolved
    try:
        return Annotated[tuple([resolved, *fi.metadata])]
    except TypeError:
        return resolved


def adapter(annotation: Any) -> TypeAdapter | None:
    """A cached `TypeAdapter`, or None when the annotation cannot carry one.

    Building an adapter is the expensive part of this audit (thousands of
    candidate validations), and unresolvable annotations must degrade to "no
    verdict" rather than crash the run.
    """
    try:
        hit = _ADAPTERS.get(annotation)
    except TypeError:                                         # unhashable annotation
        hit = None
    if hit is not None:
        return hit
    try:
        built = TypeAdapter(annotation)
        built.validate_python(object())                       # force the schema to build
    except ValidationError:
        pass
    except Exception:
        return None
    with suppress(TypeError):                                 # unhashable annotation
        _ADAPTERS[annotation] = built
    return built


# --------------------------------------------------------------------------- #
#  Lane A/B input: the contract surface, walked from `Document`                #
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Step:
    """One hop from `Document` toward a class: the field, and what wraps it."""

    owner: type[BaseModel]
    key: str                      # the ALIAS — the spelling that appears in JSON
    containers: tuple[str, ...]   # ("list",), ("dict",), () — outermost first


@dataclass
class KeyInfo:
    name: str
    alias: str
    required: bool
    deprecated: bool
    annotation: Any


@dataclass
class ClassInfo:
    cls: type[BaseModel]
    name: str
    module: str
    discriminator: str | None
    extra: str
    keys: dict[str, KeyInfo]                 # by alias
    path: tuple[Step, ...]                   # shortest path from Document

    @property
    def qualname(self) -> str:
        return f"{self.module.rsplit('.', 1)[-1]}.{self.name}"


def models_in(annotation: Any) -> list[tuple[type[BaseModel], tuple[str, ...]]]:
    """Every model class inside `annotation`, with the containers wrapping it.

    `Optional[list[Rect]]` yields `[(Rect, ("list",))]`. Unions contribute each
    member separately — a discriminated union is N reachable classes, not one.
    """
    found: list[tuple[type[BaseModel], tuple[str, ...]]] = []

    def rec(ann: Any, containers: tuple[str, ...]) -> None:
        if hasattr(ann, "__metadata__"):          # Annotated[X, ...]
            rec(get_args(ann)[0], containers)
            return
        origin = get_origin(ann)
        if origin in (Union, types.UnionType):
            for arg in get_args(ann):
                rec(arg, containers)
            return
        if origin in (list, set, frozenset, tuple):
            for arg in get_args(ann):
                if arg is not Ellipsis:
                    rec(arg, (*containers, "list"))
            return
        if origin is dict:
            args = get_args(ann)
            if len(args) == 2:
                rec(args[1], (*containers, "dict"))
            return
        if isinstance(ann, type) and issubclass(ann, BaseModel):
            found.append((ann, containers))

    rec(annotation, ())
    return found


def literal_values(annotation: Any) -> list[Any]:
    """The `Literal[...]` members of an annotation, unwrapping Annotated/Union."""
    if hasattr(annotation, "__metadata__"):
        return literal_values(get_args(annotation)[0])
    origin = get_origin(annotation)
    if origin is Literal:
        return list(get_args(annotation))
    if origin in (Union, types.UnionType):
        out: list[Any] = []
        for arg in get_args(annotation):
            out.extend(literal_values(arg))
        return out
    return []


def walk_surface(root: type[BaseModel]) -> dict[type[BaseModel], ClassInfo]:
    """Breadth-first from `root`, so every class carries its SHORTEST path.

    Shortest matters: the path is later replayed as a nested payload, and the
    shallowest one is the cheapest to synthesise and the least likely to hit a
    recursive branch (`Group.children` -> `VisualObject` -> `Group`).
    """
    seen: dict[type[BaseModel], ClassInfo] = {}
    queue: list[tuple[type[BaseModel], tuple[Step, ...]]] = [(root, ())]

    while queue:
        cls, path = queue.pop(0)
        if cls in seen:
            continue

        keys: dict[str, KeyInfo] = {}
        discriminator: str | None = None
        for name, fi in cls.model_fields.items():
            alias = fi.alias or name
            annotation = annotation_of(cls, name, fi)
            keys[alias] = KeyInfo(
                name=name,
                alias=alias,
                required=fi.is_required(),
                deprecated=bool(fi.deprecated),
                annotation=annotation,
            )
            if name == "type":
                lits = literal_values(annotation)
                if len(lits) == 1:
                    discriminator = str(lits[0])

        seen[cls] = ClassInfo(
            cls=cls,
            name=cls.__name__,
            module=cls.__module__,
            discriminator=discriminator,
            extra=str(cls.model_config.get("extra", "ignore")),
            keys=keys,
            path=path,
        )

        for alias, key in keys.items():
            for child, containers in models_in(key.annotation):
                if child not in seen:
                    queue.append((child, (*path, Step(cls, alias, containers))))

    return seen


# --------------------------------------------------------------------------- #
#  Lane A: what the SDK names, from its own source                             #
# --------------------------------------------------------------------------- #
@dataclass
class Evidence:
    """Every identifier and string constant the SDK source mentions.

    Deliberately coarse. A name found here proves the SDK *talks about* the
    key; it does not prove it emits it correctly. Lane B is what proves that.
    Kept separate so a name matched by accident inflates only the ergonomics
    column, never the expressibility verdict.
    """

    literals: set[str] = field(default_factory=set)   # "stroke_width" as a dict key etc.
    params: set[str] = field(default_factory=set)     # def f(*, stroke_width=...)
    call_kwargs: set[str] = field(default_factory=set)  # f(stroke_width=...)
    identifiers: set[str] = field(default_factory=set)  # class/function names

    def names(self, *spellings: str) -> str | None:
        """The strongest kind of evidence for any of `spellings`, or None."""
        for kind, pool in (("literal", self.literals), ("param", self.params),
                           ("kwarg", self.call_kwargs), ("name", self.identifiers)):
            if any(s in pool for s in spellings):
                return kind
        return None


def scan_sdk(root: Path) -> Evidence:
    ev = Evidence()
    for path in sorted(root.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                ev.literals.add(node.value)
            elif isinstance(node, ast.arg):
                ev.params.add(node.arg)
            elif isinstance(node, ast.keyword) and node.arg:
                ev.call_kwargs.add(node.arg)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                ev.identifiers.add(node.name)
            elif isinstance(node, ast.Attribute):
                ev.identifiers.add(node.attr)
    return ev


# --------------------------------------------------------------------------- #
#  Lane B/C input: synthesise a payload that uses EVERY key of a class         #
# --------------------------------------------------------------------------- #
# Tried in order against a TypeAdapter for the annotation. The first that
# validates wins, so the pattern-gated scalars (`Length`, `Color`, angles) must
# appear before the bare numbers that would also satisfy a looser field.
SCALARS: tuple[Any, ...] = (
    "#336699",                   # Color
    "10pt",                      # Length string           (LENGTH_STR_RE)
    "45deg",                     # Angle string            (ANGLE_STR_RE)
    "50%",                       # Percent string          (PERCENT_STR_RE)
    "2.11.0",                    # semver                  (SEMVER_RE)
    "4 2",                       # dash array              (DASH_ARRAY_STR_RE)
    "sha256:" + "a" * 64,        # pinned-asset hash
    "audit",                     # free string, and the `\S` non-blank patterns
    1.0, 1, 0.5, 3, 4, True,
    [1, 1], [0, 0, 10, 10], [1, 1, 1],
    ["audit"], [1.0],
    {"audit": "audit"}, {}, [],
)

MAX_DEPTH = 6


class Unsynthesizable(Exception):
    """No valid value could be built for an annotation — audit limit, not a defect."""


def synth(annotation: Any, *, seen: frozenset, depth: int = 0) -> Any:
    """A value that validates against `annotation`.

    Structural first when the annotation contains a model, because a plain
    `{}` would often validate an all-optional model and quietly erase the very
    class the audit is trying to plant.

    Nested models are always built MINIMALLY. The key diff is about the class
    under test; filling its children maximally would multiply the cost and let
    a child's cross-field validator veto a parent key that is perfectly fine.
    """
    if depth > MAX_DEPTH:
        raise Unsynthesizable("max depth")

    lits = literal_values(annotation)
    if lits:
        return lits[0]

    nested = models_in(annotation)
    if nested:
        for cls, containers in nested:
            if cls in seen:
                continue
            try:
                value: Any = synth_model(cls, every_key=False, seen=seen, depth=depth + 1).payload
            except Unsynthesizable:
                continue
            for shaped in _shapes(value, containers):
                if _validates(annotation, shaped):
                    return shaped
        # Recursive branch (Group -> VisualObject -> Group): an empty container
        # is the honest minimum, and is what the contract itself allows.
        for candidate in ([], {}):
            if _validates(annotation, candidate):
                return candidate

    # Sized containers: `Polygon.points` needs three, `Polyline.points` two.
    # A single-element list would fail min_length and fall through to the
    # scalars, where nothing shaped like a point list lives.
    element = _element_of(annotation)
    if element is not None:
        try:
            item = synth(element, seen=seen, depth=depth + 1)
        except Unsynthesizable:
            item = None
        if item is not None:
            for count in (1, 2, 3, 4):
                candidate = [item] * count
                if _validates(annotation, candidate):
                    return candidate

    for candidate in SCALARS:
        if _validates(annotation, candidate):
            return candidate

    raise Unsynthesizable(_type_repr(annotation))


def _shapes(value: Any, containers: tuple[str, ...]) -> list[Any]:
    """`value` wrapped back into `containers`, at every arity worth trying."""
    out: list[Any] = [value]
    for container in reversed(containers):
        if container == "list":
            out = [[v] * n for v in out for n in (1, 2, 3, 4)]
        else:
            out = [{"audit": v} for v in out]
    return out


def _element_of(annotation: Any) -> Any | None:
    """The element type of a list-ish annotation, seen through Annotated/Optional."""
    if hasattr(annotation, "__metadata__"):
        return _element_of(get_args(annotation)[0])
    origin = get_origin(annotation)
    if origin in (Union, types.UnionType):
        for arg in get_args(annotation):
            found = _element_of(arg)
            if found is not None:
                return found
        return None
    if origin in (list, set, frozenset):
        args = get_args(annotation)
        return args[0] if args else None
    return None


def _validates(annotation: Any, value: Any) -> bool:
    ta = adapter(annotation)
    if ta is None:
        return False
    try:
        ta.validate_python(value)
    except (ValidationError, TypeError, ValueError, NotImplementedError):
        return False
    return True


@dataclass
class Synth:
    """A synthesised instance of one class, and what it could not hold at once."""

    payload: dict[str, Any]
    excluded: dict[str, str] = field(default_factory=dict)
    # alias -> a payload that DOES carry that key, for keys their siblings veto.
    # These get their own round trip, so a mutually exclusive key is still
    # audited rather than written off.
    solo: dict[str, dict[str, Any]] = field(default_factory=dict)


def synth_model(
    cls: type[BaseModel], *, every_key: bool, seen: frozenset, depth: int = 0,
    pinned: dict[str, Any] | None = None,
) -> Synth:
    """Build an instance of `cls`, adding optional keys one at a time.

    Incremental rather than maximal-then-prune: the payload is valid after
    every step, so each optional key is proven expressible ON ITS OWN, and a
    key rejected only in company (`Rect.matte` cannot name the object it sits
    on; alias pairs like `c1`/`control1` must agree) is separated out into
    `solo` instead of being lost. That distinction is the whole difference
    between "the SDK cannot express this key" and "the contract forbids these
    two keys together", which are opposite findings.
    """
    outer = seen
    seen = seen | {cls}
    pinned = pinned or {}
    base: dict[str, Any] = dict(pinned)
    optional: dict[str, Any] = {}
    alternates: list[tuple[str, Any]] = []
    result = Synth(payload={})

    for name, fi in cls.model_fields.items():
        alias = fi.alias or name
        if alias in pinned:                     # the caller's value wins, untouched
            continue
        annotation = annotation_of(cls, name, fi)
        try:
            value = synth(annotation, seen=seen, depth=depth)
        except Unsynthesizable as exc:
            if fi.is_required():
                raise Unsynthesizable(f"{cls.__name__}.{alias}: {exc}") from exc
            result.excluded[alias] = f"unsynthesizable ({exc})"
            continue
        (base if fi.is_required() else optional)[alias] = value
        # A `Literal` field's OTHER members are what unlock its siblings:
        # `Gradient.radius` is legal only under `kind: "radial"`, and synthesis
        # always picks the first member ("linear"). Without the alternates a
        # whole branch of the contract reads as inexpressible when it is only
        # unreached.
        if not fi.is_required():
            alternates.extend((alias, alt) for alt in literal_values(annotation)[1:4])

    # A required-only instance is often illegal: much of the contract states
    # its real obligations as "exactly one of `text` or `spans`", "`preset` or
    # `size`" — conditions over fields that are individually optional. Promote
    # optional keys into the base until it validates, so those classes get a
    # verdict instead of being written off as unsynthesizable.
    if _rejects(cls, base):
        repaired = _repair(cls, base, list(optional.items()) + alternates)
        if repaired is not None:
            base = repaired
            for alias in base:
                optional.pop(alias, None)

    why = _rejects(cls, base)
    if why:
        raise Unsynthesizable(f"{cls.__name__}: {why}")

    if not every_key:
        result.payload = base
        return result

    accepted: dict[str, Any] = {}
    for alias, value in optional.items():
        if not _rejects(cls, {**base, **accepted, alias: value}):
            accepted[alias] = value
            continue
        # Rebuild the base around this key instead of bolting it onto the one
        # already repaired. `Text.spans` conflicts with a `text` that repair
        # added only to satisfy "exactly one of"; pinning `spans` and repairing
        # again asks the contract for a document that wants THIS key, which is
        # the only way to audit either side of an exclusive pair.
        try:
            solo = synth_model(cls, every_key=False, seen=outer, depth=depth,
                               pinned={alias: value}).payload
        except Unsynthesizable as exc:
            result.excluded[alias] = f"rejected by the contract: {exc}"
            continue
        result.excluded[alias] = "not co-expressible with its siblings; audited on its own"
        result.solo[alias] = solo

    result.payload = {**base, **accepted}
    return result


def _repair(
    cls: type[BaseModel], base: dict[str, Any], candidates: list[tuple[str, Any]]
) -> dict[str, Any] | None:
    """Add up to three candidate keys until `base` validates.

    Three because that is what the deepest conditional in the contract costs:
    `Gradient.focal` needs `kind`, `radius` and `at` set together before it is
    legal. Beyond that the search is not worth its cost — the class is reported
    without a verdict instead, which is the honest answer.
    """
    for alias, value in candidates:
        if not _rejects(cls, {**base, alias: value}):
            return {**base, alias: value}
    for first, one in candidates:
        for second, two in candidates:
            if second == first:
                continue
            trial = {**base, first: one, second: two}
            if not _rejects(cls, trial):
                return trial
            for third, three in candidates:
                if third in (first, second):
                    continue
                deeper = {**trial, third: three}
                if not _rejects(cls, deeper):
                    return deeper
    return None


def _rejects(cls: type[BaseModel], payload: dict[str, Any]) -> str:
    """The first reason `cls` refuses `payload`, or "" if it accepts it."""
    try:
        cls.model_validate(payload)
    except ValidationError as exc:
        err = exc.errors()[0]
        loc = ".".join(str(p) for p in err["loc"]) or cls.__name__
        return f"{loc}: {err.get('msg', 'invalid')}"[:160]
    except Exception as exc:
        return _short(exc)
    return ""


def plant(info: ClassInfo, payload: dict[str, Any]) -> tuple[dict[str, Any], list[Any]]:
    """Wrap `payload` back up its path into a whole `Document`, leaf-first.

    Returns the document payload and the pointer that navigates back to the
    planted node, so the round trip can be diffed at exactly one place.
    """
    value: Any = payload
    pointer: list[Any] = []
    for step in reversed(info.path):
        for container in reversed(step.containers):
            if container == "list":
                value = [value]
                pointer.insert(0, 0)
            else:
                value = {"audit": value}
                pointer.insert(0, "audit")
        # The planted value is PINNED while its host is built, so the host's
        # own repair cannot add a key that contradicts it — a `ParagraphFlow`
        # carrying our `spans` must not also be given a `text`.
        value = synth_model(step.owner, every_key=False, seen=frozenset(),
                            pinned={step.key: value}).payload
        pointer.insert(0, step.key)
    return value, pointer


def navigate(doc: Any, pointer: list[Any]) -> Any:
    for hop in pointer:
        if isinstance(hop, int):
            if not isinstance(doc, list) or len(doc) <= hop:
                raise KeyError(f"index {hop} gone")
            doc = doc[hop]
        else:
            if not isinstance(doc, dict) or hop not in doc:
                raise KeyError(f"key {hop!r} gone")
            doc = doc[hop]
    return doc


# --------------------------------------------------------------------------- #
#  Lanes B and C: push the payload through the SDK and diff what comes back    #
# --------------------------------------------------------------------------- #
NAMED, PASSTHROUGH, BLOCKED, UNPROVEN = "named", "passthrough", "blocked", "unproven"


@dataclass
class Verdict:
    info: ClassInfo
    status: str
    named_by: str | None = None
    reason: str = ""
    keys_in: list[str] = field(default_factory=list)
    keys_named: dict[str, str] = field(default_factory=dict)
    keys_dropped: list[str] = field(default_factory=list)
    keys_normalized: dict[str, list[str]] = field(default_factory=dict)
    keys_excluded: dict[str, str] = field(default_factory=dict)
    authored: str = "n/a"      # Lane C


def push(info: ClassInfo, payload: dict[str, Any], sdk: Any) -> tuple[dict[str, Any] | None, str]:
    """Plant `payload` in a document, run it through the SDK, hand back the node.

    This is the whole of Lane B in one function: `to_plain_dict` is the SDK's
    own accessor — it validates against the contract and dumps the way the SDK
    dumps (`by_alias=True, exclude_none=True`), so what comes back is what an
    author would actually ship.
    """
    try:
        document, pointer = plant(info, payload)
    except Unsynthesizable as exc:
        return None, f"could not build a host document: {exc}"
    try:
        dumped = sdk.to_plain_dict(document)
    except Exception as exc:
        return None, f"rejected by validate_document: {_short(exc)}"
    try:
        landed = navigate(dumped, pointer)
    except KeyError as exc:
        return None, f"planted node did not survive the round trip ({exc})"
    if not isinstance(landed, dict):
        return None, f"planted node came back as {type(landed).__name__}, not a mapping"
    return landed, ""


def attribute_drop(
    info: ClassInfo, payload: dict[str, Any], key: str, landed: dict[str, Any], sdk: Any
) -> list[str]:
    """Where a dropped key's value went, if it went anywhere.

    A key can vanish for two opposite reasons. The contract deliberately
    collapses some legacy spellings at parse time — `Style.dash` is stored as
    `stroke_dasharray`, `_SegCubic.c1` as `control1` — and there the value
    survives under another name. Or it can be genuinely lost. Re-running
    without the key isolates which: whatever the output gains when the key is
    present is what the key turned into.
    """
    without, err = push(info, {k: v for k, v in payload.items() if k != key}, sdk)
    if without is None or err:
        return []
    return sorted(set(landed) - set(without))


def audit_class(info: ClassInfo, ev: Evidence, sdk: Any, visual: frozenset) -> Verdict:
    named_by = ev.names(*( [info.discriminator] if info.discriminator else [] ), info.name)
    verdict = Verdict(info=info, status=UNPROVEN, named_by=named_by)

    try:
        built = synth_model(info.cls, every_key=True, seen=frozenset())
    except Unsynthesizable as exc:
        verdict.reason = f"could not synthesise an instance: {exc}"
        return verdict

    verdict.keys_excluded = built.excluded

    # The main payload, then one round trip per key its siblings vetoed, so the
    # audit's key coverage is the union rather than the largest single instance.
    rounds = [built.payload, *built.solo.values()]
    covered: set[str] = set()
    lost: set[str] = set()
    for payload in rounds:
        landed, err = push(info, payload, sdk)
        if landed is None:
            verdict.status = BLOCKED if "rejected by" in err else UNPROVEN
            verdict.reason = err
            return verdict

        covered |= {k for k in payload if k in landed}
        for key in payload:
            if key in landed:
                continue
            moved = attribute_drop(info, payload, key, landed, sdk)
            if moved:
                verdict.keys_normalized[key] = moved
                covered.add(key)
            else:
                lost.add(key)

    verdict.keys_in = sorted(covered)
    verdict.keys_dropped = sorted(lost - covered)
    verdict.keys_named = {
        alias: kind for alias in covered
        if (kind := ev.names(alias, info.keys[alias].name if alias in info.keys else alias))
    }

    if verdict.keys_dropped:
        verdict.status = BLOCKED
        verdict.reason = (f"{len(verdict.keys_dropped)} key(s) accepted then dropped without "
                          f"replacement: {', '.join(verdict.keys_dropped)}")
        return verdict

    verdict.status = NAMED if named_by else PASSTHROUGH

    # Lane C — the path a human writes: builders, not the raw validator.
    verdict.authored = author_probe(info, built.payload, sdk) if info.cls in visual else "n/a"
    return verdict


def author_probe(info: ClassInfo, payload: dict[str, Any], sdk: Any) -> str:
    """Push a visual object through `DocumentBuilder`/`PageBuilder.add()`.

    Only members of the `VisualObject` union are probed here: they are the
    surface with builders in front of it (`_coerce_handles`, provenance
    stamping), and so the only one where the builders can drop a key the
    validator alone would have kept.
    """
    try:
        builder = sdk.DocumentBuilder(title="api-coverage-audit", capture_provenance=False)
        page = builder.page("audit", canvas={"size": [100, 100], "units": "px"})
        page.layer("content").add(dict(payload))
        built = builder.build_dict(expand_reuse=False)
        landed = built["pages"][0]["layers"][0]["objects"][0]
    except Exception as exc:
        return f"blocked: {_short(exc)}"
    dropped = [k for k in payload if k not in landed]
    return f"blocked: dropped {', '.join(dropped)}" if dropped else "ok"


def _short(exc: Exception) -> str:
    """One line that still says WHERE and WHY.

    `str(ValidationError)` leads with "N validation errors for Document" and
    puts the actual cause on later lines, so naive first-line truncation
    reports every distinct failure as the same useless sentence.
    """
    if isinstance(exc, ValidationError):
        err = exc.errors()[0]
        loc = ".".join(str(p) for p in err["loc"])
        return f"{loc}: {err.get('msg', 'invalid')}"[:200]
    text = str(exc).strip().splitlines()
    return (text[0] if text else exc.__class__.__name__)[:200]


def _type_repr(annotation: Any) -> str:
    return getattr(annotation, "__name__", None) or str(annotation)[:60]


# --------------------------------------------------------------------------- #
#  Report                                                                      #
# --------------------------------------------------------------------------- #
def report(verdicts: list[Verdict], unreachable: list[type], *, verbose: bool) -> None:
    total_keys = sum(len(v.info.keys) for v in verdicts)
    print(f"CONTRACT SURFACE  {len(verdicts)} classes reachable from Document, "
          f"{total_keys} declared keys")
    if unreachable:
        # Exported by `frameforge_api.model` but on no path from the root. The
        # SDK cannot be faulted for not expressing these — nothing can put one
        # in a document — but they belong in the report, because "the SDK
        # covers every class" would otherwise be measured against a surface
        # quietly shrunk to what happened to be reachable.
        print(f"                  {len(unreachable)} exported class(es) NOT reachable from "
              f"Document: {', '.join(sorted(c.__name__ for c in unreachable))}")
    print()

    buckets = {name: [v for v in verdicts if v.status == name]
               for name in (NAMED, PASSTHROUGH, BLOCKED, UNPROVEN)}
    print("CLASS EXPRESSIBILITY")
    print(f"  named        {len(buckets[NAMED]):4d}  a dedicated SDK helper emits it")
    print(f"  passthrough  {len(buckets[PASSTHROUGH]):4d}  expressible, but only by writing the "
          f"keys yourself")
    print(f"  blocked      {len(buckets[BLOCKED]):4d}  the SDK cannot express it faithfully")
    print(f"  unproven     {len(buckets[UNPROVEN]):4d}  audit could not build an instance "
          f"(no verdict)")

    probed = [v for v in verdicts if v.status in (NAMED, PASSTHROUGH)]
    declared = sum(len(v.info.keys) for v in probed)
    proven = sum(len(v.keys_in) for v in probed)
    keys_named = sum(len(v.keys_named) for v in probed)
    unproven_keys = [(v, k) for v in probed for k in v.info.keys if k not in v.keys_in]
    normalized = {f"{v.info.qualname}.{k}": t
                  for v in probed for k, t in v.keys_normalized.items()}
    print("\nKEY EXPRESSIBILITY  (over the classes with a verdict)")
    print(f"  declared      {declared:4d}  keys those classes accept")
    print(f"  proven        {proven:4d}  written through the SDK, validated, and read back")
    print(f"  named         {keys_named:4d}  ... and the SDK spells this key in its own source")
    print(f"  unnamed       {proven - keys_named:4d}  ... reachable only by writing it into "
          f"**fields")
    print(f"  normalized    {len(normalized):4d}  came back under the contract's canonical "
          f"spelling")
    print(f"  no verdict    {len(unproven_keys):4d}  not co-expressible with a sibling, or "
          f"unsynthesizable")

    if normalized:
        print("\nNORMALIZED — written as one key, stored as another (by contract design)")
        for name, targets in sorted(normalized.items()):
            print(f"  {name:<44} -> {', '.join(targets)}")

    authored = [v for v in probed if v.authored != "n/a"]
    bad = [v for v in authored if v.authored != "ok"]
    print(f"\nAUTHORING PASSTHROUGH  {len(authored) - len(bad)}/{len(authored)} page-object "
          f"classes survive DocumentBuilder -> PageBuilder.add() intact")

    if buckets[BLOCKED]:
        print("\nBLOCKED — the assertion this script exists to make")
        for v in sorted(buckets[BLOCKED], key=lambda v: v.info.qualname):
            print(f"  {v.info.qualname:<44} {v.reason}")
    for v in bad:
        print(f"  {v.info.qualname:<44} authoring: {v.authored}")

    if buckets[UNPROVEN] and verbose:
        print("\nUNPROVEN — audit limits, not SDK verdicts")
        for v in sorted(buckets[UNPROVEN], key=lambda v: v.info.qualname):
            print(f"  {v.info.qualname:<44} {v.reason}")

    if verbose:
        if unproven_keys:
            print("\nKEYS WITHOUT A VERDICT — why each was never round-tripped")
            for v, k in sorted(unproven_keys, key=lambda p: (p[0].info.qualname, p[1])):
                why = v.keys_excluded.get(k, "never synthesised")
                print(f"  {v.info.qualname}.{k:<28} {why}")
        unnamed = [(v, k) for v in probed for k in v.keys_in if k not in v.keys_named]
        if unnamed:
            print("\nUNNAMED KEYS — expressible, but the SDK never spells them")
            for v, k in sorted(unnamed, key=lambda p: (p[0].info.qualname, p[1])):
                print(f"  {v.info.qualname}.{k}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, help="write the full result as JSON")
    ap.add_argument("--strict", action="store_true",
                    help="also fail when a key is expressible but unnamed")
    ap.add_argument("--strict-unproven", action="store_true",
                    help="also fail when the audit could not build an instance")
    ap.add_argument("--show", metavar="CLASS", help="explain one class and exit")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    import frameforge_api

    import frameforge_sdk

    surface = walk_surface(frameforge_api.model.Document)
    ev = scan_sdk(SDK_SRC)
    visual = frozenset(cls for cls, _ in
                       models_in(frameforge_api.model.objects.VisualObject))
    verdicts = [audit_class(info, ev, frameforge_sdk, visual)
                for info in sorted(surface.values(), key=lambda i: i.qualname)]

    if args.show:
        for v in verdicts:
            if args.show in (v.info.name, v.info.qualname, v.info.discriminator):
                print(json.dumps(_as_dict(v), indent=2))
                return 0
        print(f"no such class: {args.show}", file=sys.stderr)
        return 2

    exported = {v for v in vars(frameforge_api.model).values()
                if isinstance(v, type) and issubclass(v, BaseModel)}
    unreachable = sorted(exported - set(surface), key=lambda c: c.__name__)

    print(f"frameforge-sdk over frameforge-api contract {frameforge_api.HEAD_VERSION}\n")
    report(verdicts, unreachable, verbose=args.verbose)

    if args.json:
        args.json.write_text(json.dumps({
            "contract_version": frameforge_api.HEAD_VERSION,
            "classes": [_as_dict(v) for v in verdicts],
        }, indent=2), encoding="utf-8")
        print(f"\nwrote {args.json}")

    blocked = [v for v in verdicts if v.status == BLOCKED]
    blocked += [v for v in verdicts if v.authored not in ("n/a", "ok")]
    unnamed = [k for v in verdicts for k in v.keys_in if k not in v.keys_named]
    unproven = [v for v in verdicts if v.status == UNPROVEN]

    failures = list(blocked)
    if args.strict and unnamed:
        print(f"\nSTRICT: {len(unnamed)} expressible key(s) have no named SDK spelling")
        failures.append(None)
    if args.strict_unproven and unproven:
        print(f"\nSTRICT: {len(unproven)} class(es) have no verdict")
        failures.append(None)

    if failures:
        print(f"\nFAIL — {len(blocked)} class(es) the SDK cannot express faithfully")
        return 1
    print("\nOK — every class with a verdict round-trips through the SDK with all its keys")
    return 0


def _as_dict(v: Verdict) -> dict[str, Any]:
    return {
        "class": v.info.qualname,
        "discriminator": v.info.discriminator,
        "extra": v.info.extra,
        "path": [f"{s.key}{''.join('[]' if c == 'list' else '{}' for c in s.containers)}"
                 for s in v.info.path],
        "status": v.status,
        "named_by": v.named_by,
        "reason": v.reason,
        "authoring": v.authored,
        "keys_declared": sorted(v.info.keys),
        "keys_round_tripped": v.keys_in,
        "keys_named": v.keys_named,
        "keys_normalized": v.keys_normalized,
        "keys_dropped": v.keys_dropped,
        "keys_excluded": v.keys_excluded,
    }


if __name__ == "__main__":
    raise SystemExit(main())
