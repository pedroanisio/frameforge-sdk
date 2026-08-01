"""Validation API for the Python SDK."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any

from pydantic import ValidationError

from frameforge_sdk.metrics import MetricsProvider
from frameforge_sdk.model import validate_document


class EngineUnavailable(RuntimeError):
    """The engine-side static-rule validator could not be located.

    Raised rather than silently returning "no issues": a validation pass that
    quietly skipped half its rules would report a clean document that was never
    fully checked, which is the failure mode this project treats as a design
    defect rather than a runtime inconvenience.
    """

_PRIMITIVE_FILTER_PRESETS = frozenset(
    {"turbulence", "displacement_map", "diffuse_lighting", "specular_lighting"}
)


@dataclass(frozen=True)
class Issue:
    """One validation issue reported by the SDK."""

    rule_id: str
    severity: str
    path: str
    message: str


@dataclass(frozen=True)
class ValidationReport:
    """Validation result for a FrameForge document."""

    ok: bool
    issues: tuple[Issue, ...]


class StaticValidationError(ValueError):
    """Static validation failed; carries the full :class:`ValidationReport`.

    Raised by :meth:`DocumentBuilder.write(fail_on_error=True)
    <frameforge_sdk.DocumentBuilder.write>`. The message lists every
    error-severity issue with its JSON-pointer path so callers (human or agent)
    can fix all of them in one pass; ``report`` holds the complete report
    (warnings included) and ``errors`` the error-severity issues.
    """

    def __init__(self, report: ValidationReport) -> None:
        self.report = report
        self.errors = tuple(issue for issue in report.issues if issue.severity == "error")
        if self.errors:
            lines = "\n".join(
                f"  [{issue.rule_id}] {issue.path or '/'}: {issue.message}"
                for issue in self.errors
            )
            message = f"static validation failed with {len(self.errors)} error(s):\n{lines}"
        else:
            message = "static validation failed"
        super().__init__(message)


def validate_static_rules(
    model: Any,
    targets: list[str] | None = None,
    *,
    text_fit: bool = True,
    real_metrics: bool | None = None,
    metrics_provider: MetricsProvider | None = None,
) -> ValidationReport:
    """Validate structure, static rules, and text fit by default.

    ``text_fit=False`` provides an explicit structure-only fast path.
    ``real_metrics`` selects the same glyph-advance mode as rendering; ``None``
    follows ``FRAMEFORGE_REAL_METRICS``.

    ``targets`` names render targets to additionally validate: each requested
    name must be defined under ``/targets``, and each requested target's
    ``adjustments`` are applied to the reference graph — an object hidden by
    the target may not be referenced by a page ``reading_order`` entry or by a
    ``from``/``to`` anchor (id or ``{ref, port}``), since the reference would
    dangle in that target's output (rule id ``target-adjustment``). Rendering
    adjustments that cannot break references (``font_scale``,
    ``padding_delta``) need no per-target re-check.
    """
    issues: list[Issue] = []
    try:
        validated = validate_document(model)
        raw = validated.model_dump(by_alias=True, exclude_none=True)
    except ValidationError as exc:
        for err in exc.errors():
            issues.append(
                Issue(
                    rule_id="structure",
                    severity="error",
                    path=_json_pointer(err.get("loc", ())),
                    message=str(err.get("msg", "")),
                )
            )
        return ValidationReport(ok=False, issues=tuple(issues))

    issues.extend(_tooling_issues(
        raw,
        text_fit=text_fit,
        real_metrics=real_metrics,
        metrics_provider=metrics_provider,
    ))
    issues.extend(_sdk_issues(raw, targets or []))
    ok = not any(issue.severity == "error" for issue in issues)
    return ValidationReport(ok=ok, issues=tuple(issues))


def _tooling_issues(
    raw: dict[str, Any], *, text_fit: bool, real_metrics: bool | None,
    metrics_provider: MetricsProvider | None,
) -> list[Issue]:
    tooling_validate = _load_tooling_validate()

    fd, path = tempfile.mkstemp(suffix=".fg.json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(raw, fh)
        kwargs: dict[str, Any] = {
            "text_fit": text_fit,
            "real_metrics": real_metrics,
        }
        if metrics_provider is not None:
            kwargs["metrics_provider"] = metrics_provider
        _, findings, _code = tooling_validate.validate_doc(path, **kwargs)
    finally:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
    return [
        Issue(
            rule_id=f.code,
            severity="error" if f.severity == "ERROR" else "warning",
            path=_finding_path_to_pointer(f.path),
            message=f.msg,
        )
        for f in findings
    ]


def _engine_checkout() -> Path | None:
    """The `frameforge` engine checkout that carries `tooling/validate.py`.

    The static rules this SDK reports are engine-side: several of them
    (text fit, ink collisions, paint intent) have to render before they can
    answer. Before the SDK was its own distribution they lived a fixed number
    of directories up from this file — which stopped being true the moment the
    package moved out of the monorepo, and did so silently, because it is a
    *filesystem* dependency that no import graph shows.

    So resolve it the only way that survives the split: through the installed
    engine package, with an explicit environment override for a checkout that
    is not pip-installed. Returns None when neither is available.
    """
    configured = os.environ.get("FRAMEFORGE_REPO")
    if configured:
        candidate = Path(configured).expanduser().resolve()
        return candidate if (candidate / "tooling" / "validate.py").is_file() else None
    try:
        import frameforge  # the engine distribution, if it is installed
    except ImportError:
        return None
    # `<root>/src/frameforge/__init__.py` -> `<root>`; a non-editable install
    # has no `tooling/` beside it, which the is_file() check below catches.
    root = Path(frameforge.__file__).resolve().parents[2]
    return root if (root / "tooling" / "validate.py").is_file() else None


def _load_tooling_validate():
    # tooling/validate.py imports the model package-qualified (frameforge.model,
    # inside the package since 2.5.0), so it loads without any sys.modules
    # manipulation — the historical model/package swap dance is gone for good.
    import importlib.util

    root = _engine_checkout()
    if root is None:
        raise EngineUnavailable(
            "the static-rule validator lives with the FrameForge engine, which "
            "is not importable here. Install the engine (`pip install "
            "frameforge`) or point FRAMEFORGE_REPO at a checkout. Model "
            "validation and the SDK's own rules do not need it.")
    path = root / "tooling" / "validate.py"
    name = "_frameforge_sdk_tooling_validate"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise EngineUnavailable(f"could not load the static-rule validator at {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sdk_issues(raw: dict[str, Any], requested_targets: list[str]) -> list[Issue]:
    issues: list[Issue] = []
    defs = raw.get("defs") if isinstance(raw.get("defs"), dict) else {}
    masters = defs.get("masters") if isinstance(defs.get("masters"), dict) else {}
    assets = defs.get("assets") if isinstance(defs.get("assets"), dict) else {}
    targets = raw.get("targets") if isinstance(raw.get("targets"), list) else []
    target_names = {
        target.get("name")
        for target in targets
        if isinstance(target, dict) and isinstance(target.get("name"), str)
    }

    for name in requested_targets:
        if name not in target_names:
            issues.append(_error("target", "/targets", f"requested target {name!r} is not defined"))

    for page_index, page in enumerate(raw.get("pages") or []):
        if not isinstance(page, dict):
            continue
        base = f"/pages/{page_index}"
        master = page.get("master")
        if isinstance(master, str) and master not in masters:
            issues.append(_error("reference", f"{base}/master", f"master {master!r} is not defined"))

        object_ids = _page_object_ids(page)
        for order_index, object_id in enumerate(page.get("reading_order") or []):
            if isinstance(object_id, str) and object_id not in object_ids:
                issues.append(
                    _error(
                        "reference",
                        f"{base}/reading_order/{order_index}",
                        f"reading_order id {object_id!r} does not resolve to a page object",
                    )
                )

        for path, obj in _walk_objects(page, base):
            kind = obj.get("type")
            if kind == "path" and "d" in obj and not _path_is_parseable(obj.get("d")):
                issues.append(_error("path-data", f"{path}/d", "path data is not parseable"))
            if kind == "image":
                src = obj.get("src")
                if _looks_like_asset_ref(src) and src not in assets:
                    issues.append(_error("reference", f"{path}/src", f"asset {src!r} is not defined"))
            warning = _filter_chain_preset_warning(obj, path)
            if warning is not None:
                issues.append(warning)

    issues.extend(_master_region_issues(masters))
    issues.extend(_target_adjustment_issues(targets, raw))
    issues.extend(_requested_target_issues(targets, raw, requested_targets))
    return issues


def _filter_chain_preset_warning(obj: dict[str, Any], path: str) -> Issue | None:
    style = obj.get("style")
    if not isinstance(style, dict):
        return None
    chain = style.get("filter")
    if not isinstance(chain, list) or len(chain) < 2:
        return None
    names = {
        item.get("fn")
        for item in chain
        if isinstance(item, dict) and isinstance(item.get("fn"), str)
    }
    if not names.intersection(_PRIMITIVE_FILTER_PRESETS):
        return None
    return Issue(
        rule_id="filter-chain-presets",
        severity="warning",
        path=f"{path}/style/filter",
        message=(
            "filter lists are stacked self-contained presets, not one composed SVG "
            "primitive graph; each entry paints independently. For displacement noise, "
            "put base_frequency, num_octaves, seed, and type on displacement_map and "
            "do not prepend turbulence."
        ),
    )


def _master_region_issues(masters: dict[str, Any]) -> list[Issue]:
    issues: list[Issue] = []
    for master_name, master in masters.items():
        if not isinstance(master, dict):
            continue
        regions = master.get("regions") if isinstance(master.get("regions"), list) else []
        region_ids = {
            region.get("id")
            for region in regions
            if isinstance(region, dict) and isinstance(region.get("id"), str)
        }
        edges: dict[str, str] = {}
        for index, region in enumerate(regions):
            if not isinstance(region, dict):
                continue
            region_id = region.get("id")
            next_id = region.get("next")
            if not isinstance(next_id, str):
                continue
            path = f"/defs/masters/{_ptr(master_name)}/regions/{index}/next"
            if next_id not in region_ids:
                issues.append(_error("reference", path, f"region {next_id!r} is not defined"))
            elif isinstance(region_id, str):
                edges[region_id] = next_id
        seen: set[str] = set()
        for start in edges:
            if start in seen:
                continue
            trail: set[str] = set()
            node = start
            while node in edges:
                if node in trail:
                    issues.append(
                        _error(
                            "reference-cycle",
                            f"/defs/masters/{_ptr(master_name)}/regions",
                            f"region flow contains a cycle at {node!r}",
                        )
                    )
                    break
                trail.add(node)
                seen.add(node)
                node = edges[node]
    return issues


def _target_adjustment_issues(targets: list[Any], raw: dict[str, Any]) -> list[Issue]:
    ids = _document_object_ids(raw)
    issues: list[Issue] = []
    for index, target in enumerate(targets):
        if not isinstance(target, dict):
            continue
        adjustments = target.get("adjustments")
        if not isinstance(adjustments, dict):
            continue
        hidden = adjustments.get("hide")
        if not isinstance(hidden, list):
            continue
        for hide_index, object_id in enumerate(hidden):
            if isinstance(object_id, str) and object_id not in ids:
                issues.append(
                    _error(
                        "reference",
                        f"/targets/{index}/adjustments/hide/{hide_index}",
                        f"target hide id {object_id!r} does not resolve to an object",
                    )
                )
    return issues


def _requested_target_issues(
    targets: list[Any], raw: dict[str, Any], requested_targets: list[str]
) -> list[Issue]:
    """Per-target integrity: applying a requested target's adjustments must
    leave every reference the document touches resolvable."""
    by_name = {
        target.get("name"): target
        for target in targets
        if isinstance(target, dict) and isinstance(target.get("name"), str)
    }
    issues: list[Issue] = []
    for name in requested_targets:
        target = by_name.get(name)
        if target is None:
            continue  # undefined targets are already reported above
        adjustments = target.get("adjustments")
        if not isinstance(adjustments, dict):
            continue
        hidden = {
            object_id
            for object_id in (adjustments.get("hide") or [])
            if isinstance(object_id, str)
        }
        if not hidden:
            continue
        for page_index, page in enumerate(raw.get("pages") or []):
            if not isinstance(page, dict):
                continue
            base = f"/pages/{page_index}"
            for order_index, object_id in enumerate(page.get("reading_order") or []):
                if object_id in hidden:
                    issues.append(
                        _error(
                            "target-adjustment",
                            f"{base}/reading_order/{order_index}",
                            f"target {name!r} hides {object_id!r}, which reading_order references",
                        )
                    )
            for path, obj in _walk_objects(page, base):
                for field in ("from", "to"):
                    ref = _anchor_ref(obj.get(field))
                    if ref is not None and ref in hidden:
                        issues.append(
                            _error(
                                "target-adjustment",
                                f"{path}/{field}",
                                f"target {name!r} hides {ref!r}, which a "
                                f"{obj.get('type')} anchor references",
                            )
                        )
    return issues


def _anchor_ref(value: Any) -> str | None:
    """The object id an ``Anchor`` references, if any (point anchors return None)."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict) and isinstance(value.get("ref"), str):
        return value["ref"]
    return None


def _walk_objects(root: dict[str, Any], base: str):
    for layer_index, layer in enumerate(root.get("layers") or []):
        if isinstance(layer, dict):
            for object_index, obj in enumerate(layer.get("objects") or []):
                yield from _walk_object(obj, f"{base}/layers/{layer_index}/objects/{object_index}")
    for story_index, flow in enumerate(root.get("story") or []):
        if isinstance(flow, dict) and isinstance(flow.get("object"), dict):
            yield from _walk_object(flow["object"], f"{base}/story/{story_index}/object")


def _walk_object(obj: Any, path: str):
    if not isinstance(obj, dict):
        return
    yield path, obj
    for child_index, child in enumerate(obj.get("children") or []):
        yield from _walk_object(child, f"{path}/children/{child_index}")


def _page_object_ids(page: dict[str, Any]) -> set[str]:
    return {
        obj["id"]
        for _path, obj in _walk_objects(page, "")
        if isinstance(obj.get("id"), str)
    }


def _document_object_ids(raw: dict[str, Any]) -> set[str]:
    ids: set[str] = set()
    for page in raw.get("pages") or []:
        if isinstance(page, dict):
            ids.update(_page_object_ids(page))
    return ids


def _path_is_parseable(value: Any) -> bool:
    if isinstance(value, list):
        return bool(value)
    if not isinstance(value, str):
        return False
    tokens = re.findall(r"[A-Za-z]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", value)
    if not tokens:
        return False
    i = 0
    command = ""
    arity = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
    saw_command = False
    while i < len(tokens):
        token = tokens[i]
        if re.fullmatch(r"[A-Za-z]", token):
            command = token.upper()
            if command not in arity:
                return False
            saw_command = True
            i += 1
            if arity[command] == 0:
                continue
        if not command or command not in arity:
            return False
        needed = arity[command]
        if needed == 0:
            return False
        if i + needed > len(tokens):
            return False
        for part in tokens[i : i + needed]:
            if re.fullmatch(r"[A-Za-z]", part):
                return False
        i += needed
    return saw_command


def _looks_like_asset_ref(value: Any) -> bool:
    if not isinstance(value, str) or _is_remote_or_data(value):
        return False
    return "/" not in value and "\\" not in value and not value.startswith(".") and "." not in value


def _is_remote_or_data(src: str) -> bool:
    return src.strip().lower().startswith(("http://", "https://", "data:", "url("))


def _error(rule_id: str, path: str, message: str) -> Issue:
    return Issue(rule_id=rule_id, severity="error", path=path, message=message)


def _ptr(value: str) -> str:
    return value.replace("~", "~0").replace("/", "~1")


def _json_pointer(loc: tuple[object, ...] | list[object]) -> str:
    if not loc:
        return ""
    return "/" + "/".join(str(part).replace("~", "~0").replace("/", "~1") for part in loc)


def _finding_path_to_pointer(path: str) -> str:
    if not path:
        return ""
    out: list[str] = []
    token = ""
    i = 0
    while i < len(path):
        ch = path[i]
        if ch == ".":
            if token:
                out.append(token)
                token = ""
            i += 1
        elif ch == "[":
            if token:
                out.append(token)
                token = ""
            j = path.find("]", i)
            if j == -1:
                out.append(path[i + 1 :])
                break
            out.append(path[i + 1 : j])
            i = j + 1
        else:
            token += ch
            i += 1
    if token:
        out.append(token)
    return _json_pointer(out)


__all__ = ["EngineUnavailable", "Issue", "StaticValidationError", "ValidationReport",
           "lint_deprecations", "migrate_deprecations",
           "validate_static_rules"]


# --------------------------------------------------------------------------- #
#  Deprecated forms — the contract's lint, surfaced in the SDK's vocabulary    #
# --------------------------------------------------------------------------- #
# The contract package owns the registry and the codemod (`frameforge_api.
# deprecations`); this is the adapter, not a second implementation. An SDK user
# should not have to reach past the SDK to learn that the document they just
# built uses a spelling the contract is retiring, and a second copy of the rules
# would be a drift hazard of exactly the kind the registry exists to remove.
def _deprecation_issue(finding: Any) -> Issue:
    dep = finding.deprecation
    hint = "" if finding.automatic else "  (not auto-fixable — resolve by hand)"
    return Issue(
        rule_id=finding.id,
        severity=finding.severity,
        path=finding.path,
        message=f"{finding.detail} — use `{dep.replacement}`{hint}",
    )


def lint_deprecations(model: Any) -> ValidationReport:
    """Report every deprecated FrameForge form in `model`, without changing it.

    Takes a built model *or* a raw mapping, and deliberately does NOT validate
    first: two of the registry's forms (the pre-P3 `stroke` bundle and the
    pre-P4 `size` object) are rejected by the contract, so a lint that required
    a valid document could never report the two that matter most.

    Severity carries the contract's own three-value vocabulary, which is wider
    than the two `validate_static_rules` uses: ``info`` for a form that is still
    accepted, ``warning`` for the `tokens.text_styles` shadowing hazard, and
    ``error`` for a form the contract rejects. ``ok`` is still decided on
    ``error`` alone, so a document full of accepted-but-discouraged spellings
    lints clean-ish rather than failing a build.

    Kept out of :func:`validate_static_rules` on purpose: deprecation is a
    housekeeping question, not a structural verdict, and folding it in would
    make every existing caller start reporting issues on documents that are
    perfectly correct today.
    """
    from frameforge_api import scan_document

    issues = tuple(_deprecation_issue(f) for f in scan_document(_as_raw(model)))
    return ValidationReport(
        ok=not any(issue.severity == "error" for issue in issues), issues=issues)


def migrate_deprecations(model: Any) -> tuple[dict[str, Any], ValidationReport]:
    """Rewrite every auto-migratable deprecated form; return `(document, report)`.

    The input is never mutated and the operation is idempotent — running it
    twice changes nothing the second time — so it is safe in a build step.

    The report is what was *found*; anything in it with ``automatic`` false was
    left alone deliberately (a shared `stroke_style` token the codemod will not
    edit on your behalf, or a `dash` that contradicts an explicit
    `stroke_dasharray`). ``report.ok`` therefore answers "is the migration
    finished", not "was anything found".
    """
    from frameforge_api import migrate_document

    result = migrate_document(_as_raw(model))
    issues = tuple(_deprecation_issue(f) for f in result.manual)
    return result.document, ValidationReport(ok=not issues, issues=issues)


def _as_raw(model: Any) -> dict[str, Any]:
    """A plain dict, whether we were handed a model or already-raw data."""
    if hasattr(model, "model_dump"):
        return model.model_dump(by_alias=True, exclude_none=True)
    if isinstance(model, dict):
        return model
    raise TypeError(f"expected a FrameForge document or model, got {type(model).__name__}")
