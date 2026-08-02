#!/usr/bin/env python3
"""extract_sdk.py — re-derive `frameforge_sdk` from the monorepo, reproducibly.

WHY A SCRIPT AND NOT A ONE-TIME COPY
------------------------------------
The monorepo is worked continuously (often by several sessions at once), so a
hand-copied package would be stale within days and every re-sync would be a
merge. Instead the extraction is a *function of upstream*: this script is the
only thing that writes `src/frameforge_sdk/`, `tests/test_extraction_fidelity.py`
asserts the result still matches upstream, and re-syncing is one command.

Same discipline `frameforge-api` uses for its vendored `model.py`.

WHAT MOVES
----------
Every module under `src/frameforge/sdk/` EXCEPT `conform.py`, which is the
render/verification surface (`render_pages_with_stats`, `render_html`,
`assert_golden`, the `*_report` diagnostics) and is the SDK's only eager
dependency on the engine. It stays in the monorepo, with the engine that can
answer it. The SDK authors documents; it does not render them.

Measured on the monorepo at extraction time: 60 modules, of which exactly one
(`conform`) reaches the engine eagerly, plus two single-line rewires
(`model`, `uml/_v2`) and one port (`metrics`). Everything else is pure
`pydantic` + `pyyaml` + stdlib.

THE REWIRES
-----------
1. `frameforge.sdk`  -> `frameforge_sdk`            (package identity, all files)
2. `model.py`        -> the contract comes from `frameforge_api`, not from a
                        sibling module inside a monorepo
3. `uml/_v2.py`      -> same, via the SDK's own `model` accessor so the model
                        keeps ONE identity in `sys.modules`
4. `metrics.py`      -> real glyph advances come from the optional
                        `frameforge-fonts` extra through `_metrics_port`, which
                        degrades to the `avg` estimate when it is absent —
                        byte-identical to upstream without fontTools installed
5. `__init__.py`     -> the 14 names `conform` re-exported are dropped from the
                        imports and from `__all__`; the SDK-owned modules are
                        imported and exported in their place
6. `author.py`       -> `build`/`build_dict` are wrapped so a contract rejection
                        carries its authoring site (`explain.explained`), and
                        `define_target` gains the `output=`/`**fields`
                        passthrough every other builder already had

WHAT THIS REPOSITORY OWNS
-------------------------
`SDK_OWNED` (below) lists modules authored HERE rather than extracted. They are
a deliberate divergence from the monorepo; the constant documents the cost.

Usage:
    python tooling/extract_sdk.py [--repo PATH] [--check]

`--check` writes nothing and exits non-zero if the committed tree differs from
what a fresh extraction would produce; that is the gate the fidelity test and
`make extract-check` run.
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DEST = HERE / "src" / "frameforge_sdk"
DEFAULT_REPO = Path(
    os.environ.get("FRAMEFORGE_REPO", HERE.parent / "frameforge"))

#: The one module that stays behind: the engine-facing verification surface.
EXCLUDE = {"conform.py"}

#: Emitted by this script (not copied from upstream), so the fidelity test knows
#: not to compare them against a monorepo original.
GENERATED = {"_metrics_port.py"}

#: Modules this REPOSITORY owns: authored here, kept as ordinary source files
#: under `src/frameforge_sdk/`, and carried through extraction untouched.
#:
#: They are not in `GENERATED` (whose content is a string constant in this
#: script) because they are large enough that a string constant would put real
#: code beyond the reach of ruff, mypy and a diff. `build()` reads them back
#: from the package, so for these files `--check` asserts presence rather than
#: content — the honest guarantee, since there is no upstream to compare to.
#:
#: WHY THIS MATTERS EVEN THOUGH THIS SCRIPT IS STALE. The monorepo has deleted
#: its `src/frameforge/sdk/`, so this repository is now the source of truth and
#: `make extract` has nothing to read (see README, "Provenance"). But `main()`
#: still does `shutil.rmtree(DEST)` before writing, so if a checkout is ever
#: restored, anything not in `tree` is destroyed rather than merely reported.
#: Listing a repository-owned module here is what makes it survive that.
#:
#: Modules authored here that are NOT listed will be deleted by a future
#: `make extract`. If you add one, add it here in the same commit.
SDK_OWNED = {
    # Added by the CG-canon work (docs/backlog.md H-1): authored here, and
    # unlisted they would be destroyed by the rmtree rather than reported.
    "curves.py",
    "spatial.py",
    "explain.py",
    "fieldsets.py",
    "objects.py",
    "tiers.py",
    # Written by `tooling/gen_field_types.py` from the contract, not by hand and
    # not by upstream. It is listed here rather than in `GENERATED` because
    # `GENERATED` means "the content is a string constant in this script", and
    # 3000 lines of TypedDicts belong in a file ruff and a diff can reach. For
    # SDK_OWNED entries `--check` asserts presence, which is the honest
    # guarantee here too: the generator + its drift gate own the content.
    "_fieldtypes.py",
}

# --------------------------------------------------------------------------- #
#  The port: real font metrics, optional, degrading exactly as upstream does   #
# --------------------------------------------------------------------------- #
METRICS_PORT = '''"""Real glyph-advance metrics — the optional `frameforge-fonts` seam.

Upstream, `sdk/metrics.py` imports `rendering.infrastructure.font_metrics`: an
fc-match + fontTools reader that answers "how wide will the rasterizer actually
draw this?", and returns ``None`` whenever fontTools, ``fc-match`` or the font
file is unavailable — in which case every caller falls back to the per-character
``avg`` estimate.

That optionality is the whole design (the core renderer stays dependency-free),
so the extracted SDK preserves it rather than promoting fontTools to a hard
dependency. With `frameforge-sdk[metrics]` installed the real measurement is
used; without it this module answers exactly as upstream answers on a machine
with no fontTools, so results are unchanged rather than degraded silently.

NOTE (extraction gap): `frameforge_fonts` currently exposes a font STORE and
harfbuzz shaping — provisioning and `shape_text` — not the fc-match/advance
reader this port needs. Until a `frameforge_fonts.metrics` module lands (a port
of the monorepo's `font_metrics.py`), the extra resolves to the estimate path.
`tests/test_metrics_port.py` pins both branches so the day it lands is a
one-line change here, not a behavioural surprise.
"""
from __future__ import annotations

try:  # frameforge-sdk[metrics]
    from frameforge_fonts import metrics as _impl  # type: ignore[attr-defined]
except Exception:  # pragma: no cover - absent OR broken optional backend
    _impl = None

__all__ = ["available", "real_metrics_enabled", "measure_text", "resolve_font_file"]


def available() -> bool:
    """True when real glyph-advance measurement is installed and usable."""
    return _impl is not None


def real_metrics_enabled(value: bool | None) -> bool:
    """Whether to consult real metrics: explicit flag, else the shared env opt-in.

    Without the extra this is always False, which routes every caller to the
    ``avg`` estimate — upstream's fontTools-absent behaviour.
    """
    if _impl is None:
        return False
    return bool(_impl.real_metrics_enabled(value))


def measure_text(text: str, font_family: str, font_size: float,
                 bold: bool) -> float | None:
    """Real rendered width, or None when unavailable (caller estimates)."""
    if _impl is None:
        return None
    return _impl.measure_text(text, font_family, font_size, bold)


def resolve_font_file(font_family: str, bold: bool) -> str | None:
    """The font file fontconfig would resolve, or None when unavailable."""
    if _impl is None:
        return None
    return _impl.resolve_font_file(font_family, bold)
'''

# --------------------------------------------------------------------------- #
#  Rewrites                                                                    #
# --------------------------------------------------------------------------- #
#: Names `conform` re-exported through the package root; they leave with it.
CONFORM_EXPORTS = [
    "LegibilityPolicy", "LegibilitySignal", "OverflowSignal", "PaintSignal",
    "assert_golden", "collision_report", "legibility_report", "overflow_report",
    "paint_report", "page_hashes", "render_html", "render_page_svgs",
    "render_pages_with_stats", "write_golden",
]

_MODEL_ACCESS = ('_MODEL = import_module("frameforge.model")',
                 '_MODEL = import_module("frameforge_api.model")')

_METRICS_IMPORT = (
    "from frameforge.rendering.infrastructure import font_metrics as _fm",
    "from frameforge_sdk import _metrics_port as _fm",
)

_UML_MODEL_IMPORT = (
    "from frameforge.model import",
    "from frameforge_api.model import",
)

#: `svg_to_objects` ingests an existing SVG through the monorepo's vision
#: package. That import is already lazy upstream, so it costs the extracted SDK
#: nothing at import time — but left alone it greets an SDK user with a raw
#: `ModuleNotFoundError: frameforge.vision.infrastructure.svg_import`, naming a
#: package they have never heard of. The seam is real; the error should say so.
_SVG_INGEST = (
    "    from frameforge.vision.infrastructure.svg_import import svg_to_objects as _ingest\n",
    "    try:\n"
    "        from frameforge.vision.infrastructure.svg_import import (\n"
    "            svg_to_objects as _ingest)\n"
    "    except ImportError as exc:  # the vector-import stage lives with the engine\n"
    "        raise ImportError(\n"
    "            \"svg_to_objects() needs the FrameForge vector-import stage, which \"\n"
    "            \"ships with the engine distribution rather than the authoring SDK: \"\n"
    "            \"pip install frameforge. Everything else in frameforge-sdk works \"\n"
    "            \"without it.\") from exc\n",
)


#: `build`/`build_dict`/`write` are the places holding BOTH the document and its
#: provenance map at the moment something rejects it, so they are where an
#: authoring site can still be attached to the error. Decorating is a one-line
#: insertion per method; rewriting any body would make this script a fork.
#:
#: `write` joined them for the design diagnostics (F5): it is where an author
#: meets `validate_static_rules`, and a `StaticValidationError` reports in the
#: document's coordinates exactly as a contract rejection does. One decorator
#: handles both, so this stays a list of signatures rather than a dispatch table.
_EXPLAINED_IMPORT = (
    "from frameforge_sdk.expand import ExpandOptions, expand\n",
    "from frameforge_sdk.expand import ExpandOptions, expand\n"
    "from frameforge_sdk.explain import explained\n",
)

_EXPLAINED_METHODS = (
    "    def build_dict(self, *, expand_reuse: bool = True) -> dict[str, Any]:\n",
    "    def build(self, *, expand_reuse: bool = True):\n",
    "    def write(\n",
)

#: `RenderOutput` sits at `targets[].output`, and `define_target` had neither an
#: `output=` parameter nor the `**fields` escape every other builder ends in —
#: so the whole prepress surface (crop marks, bleed, ICC profile, dpi) could not
#: be authored through the builder at all. This adds the passthrough, in the
#: shape `page`/`master`/`flow`/`section` already use.
_TARGET_OUTPUT_SIGNATURE = (
    "        padding_delta: float | None = None,\n    ) -> Handle:\n",
    "        padding_delta: float | None = None,\n"
    "        output: dict[str, Any] | None = None,\n"
    "        **fields: Any,\n    ) -> Handle:\n",
)

_TARGET_OUTPUT_BODY = (
    '        if adj:\n            target["adjustments"] = adj\n'
    '        self._doc.setdefault("targets", []).append(target)\n',
    '        if adj:\n            target["adjustments"] = adj\n'
    '        if output is not None:\n'
    '            target["output"] = _coerce_handles(output)\n'
    '        target.update(_coerce_handles(fields))\n'
    '        self._doc.setdefault("targets", []).append(target)\n',
)

#: What `SDK_OWNED` must add to the package root, since upstream's `__init__`
#: has never heard of these modules.
SDK_OWNED_IMPORTS = (
    "from frameforge_sdk.explain import (\n"
    "    DesignProblem,\n"
    "    ExplainedError,\n"
    "    ExplainedReport,\n"
    "    FieldProblem,\n"
    "    explain_validation_error,\n"
    "    explain_validation_report,\n"
    ")\n",
    "from frameforge_sdk.fieldsets import (\n"
    "    flow_fields,\n"
    "    named_keys,\n"
    "    object_fields,\n"
    "    render_output,\n"
    "    rendering_contract,\n"
    ")\n",
    "from frameforge_sdk.objects import Obj, as_obj, objects\n",
    # `tiers` is imported as a MODULE, not as names: it maps 358 exports into
    # layers, so re-exporting its contents into the flat namespace it exists to
    # make navigable would be self-defeating.
    "from frameforge_sdk import tiers\n",
)

SDK_OWNED_EXPORTS = [
    "DesignProblem", "ExplainedError", "ExplainedReport", "FieldProblem",
    "Obj", "as_obj", "explain_validation_error", "explain_validation_report",
    "flow_fields", "named_keys", "object_fields", "objects", "render_output",
    "rendering_contract", "tiers",
]


def add_sdk_owned_exports(text: str) -> str:
    """Import the SDK-owned modules from the package root and export them.

    Names go into `__all__` at their ASCII position among the same case class,
    which is the order the list is already kept in; appending instead would
    leave a ragged tail that the next hand edit has to step around.
    """
    for block in SDK_OWNED_IMPORTS:
        anchor = "from frameforge_sdk.figure import (\n"
        # Idempotent on purpose: `tests/test_extraction_fidelity.py` applies this
        # to the already-rewritten committed file to prove the rule is stable,
        # and a second pass must not duplicate the import block.
        if block not in text and anchor in text:
            text = text.replace(anchor, block + anchor, 1)

    lines = text.splitlines(keepends=True)
    try:
        start = next(i for i, line in enumerate(lines) if line.startswith("__all__ = ["))
        end = next(i for i in range(start, len(lines)) if lines[i].rstrip() == "]")
    except StopIteration:
        return text

    names = [line.strip().strip('",') for line in lines[start + 1:end]]
    for name in SDK_OWNED_EXPORTS:
        if name in names:
            continue
        for i, existing in enumerate(names):
            if existing.islower() == name.islower() and existing > name:
                names.insert(i, name)
                break
        else:
            names.append(name)

    rebuilt = [f'    "{n}",\n' for n in names]
    return "".join(lines[:start + 1] + rebuilt + lines[end:])


def rewrite(rel: str, text: str) -> tuple[str, list[str]]:
    """Apply the extraction rewrites to one module; return (text, notes)."""
    notes: list[str] = []

    if rel == "model.py":
        if _MODEL_ACCESS[0] not in text:
            raise SystemExit(
                f"model.py no longer contains {_MODEL_ACCESS[0]!r} — the contract "
                f"accessor moved upstream; update extract_sdk.py deliberately")
        text = text.replace(*_MODEL_ACCESS)
        notes.append("contract -> frameforge_api.model")

    if rel == "metrics.py":
        if _METRICS_IMPORT[0] not in text:
            raise SystemExit(
                "metrics.py no longer imports font_metrics as expected — the "
                "measurement seam moved upstream; update extract_sdk.py")
        text = text.replace(*_METRICS_IMPORT)
        # `_fm._resolve_font_file` is private upstream; the port exposes it
        # under a public name, since a cross-package private call is a lie.
        text = text.replace("_fm._resolve_font_file", "_fm.resolve_font_file")
        notes.append("font metrics -> _metrics_port (optional [metrics] extra)")

    if rel.replace(os.sep, "/") == "uml/_v2.py" and _UML_MODEL_IMPORT[0] in text:
        text = text.replace(*_UML_MODEL_IMPORT)
        notes.append("contract -> frameforge_api.model")

    if rel == "io.py":
        if _SVG_INGEST[0] not in text:
            raise SystemExit(
                "io.py no longer has the lazy svg_import line this rewrite "
                "targets — check whether the vector-import seam moved upstream")
        text = text.replace(*_SVG_INGEST)
        notes.append("svg ingest -> actionable ImportError")

    if rel == "author.py":
        for before, after in (_EXPLAINED_IMPORT, _TARGET_OUTPUT_SIGNATURE, _TARGET_OUTPUT_BODY):
            if before not in text:
                raise SystemExit(
                    "author.py no longer matches the text this rewrite targets "
                    f"({before.strip().splitlines()[0]!r}) — the builder moved "
                    "upstream; update extract_sdk.py deliberately")
            text = text.replace(before, after, 1)
        for signature in _EXPLAINED_METHODS:
            if signature not in text:
                raise SystemExit(f"author.py no longer defines {signature.strip()!r}")
            text = text.replace(signature, "    @explained\n" + signature, 1)
        notes.append("build/build_dict -> explained; define_target -> output/**fields")

    if rel == "__init__.py":
        text, dropped = drop_conform(text)
        notes.append(f"dropped {dropped} conform re-export(s)")
        text = add_sdk_owned_exports(text)
        notes.append(f"exported {len(SDK_OWNED_EXPORTS)} SDK-owned name(s)")

    # Package identity, last, so the rules above can match upstream spellings.
    before = text
    text = re.sub(r"\bframeforge\.sdk\b", "frameforge_sdk", text)
    if text != before and rel not in ("model.py", "metrics.py"):
        notes.append("frameforge.sdk -> frameforge_sdk")

    return text, notes


def drop_conform(text: str) -> tuple[str, int]:
    """Remove the `conform` import block and its names from `__all__`."""
    dropped = 0
    # the import block: `from frameforge.sdk.conform import (\n ... \n)`
    block = re.compile(
        r"from frameforge\.sdk\.conform import \([^)]*\)\n", re.S)
    if block.search(text):
        text = block.sub("", text)
    else:
        text = re.sub(r"from frameforge\.sdk\.conform import .*\n", "", text)
    for name in CONFORM_EXPORTS:
        new = re.sub(rf'^\s*"{re.escape(name)}",\n', "", text, flags=re.M)
        if new != text:
            dropped += 1
            text = new
    return text, dropped


# --------------------------------------------------------------------------- #
#  Drive                                                                       #
# --------------------------------------------------------------------------- #
def sources(repo: Path) -> list[Path]:
    src = repo / "src" / "frameforge" / "sdk"
    if not src.is_dir():
        raise SystemExit(f"no SDK at {src} — pass --repo or set FRAMEFORGE_REPO")
    return sorted(p for p in src.rglob("*.py")
                  if p.name not in EXCLUDE and "__pycache__" not in p.parts)


def build(repo: Path) -> dict[str, str]:
    """The extracted tree as {relative path: content}, in memory."""
    src = repo / "src" / "frameforge" / "sdk"
    out: dict[str, str] = {}
    for path in sources(repo):
        rel = str(path.relative_to(src))
        text, _notes = rewrite(rel, path.read_text(encoding="utf-8"))
        out[rel] = text
    out["_metrics_port.py"] = METRICS_PORT
    for rel in sorted(SDK_OWNED):
        owned = DEST / rel
        if not owned.is_file():
            raise SystemExit(
                f"{rel} is declared in SDK_OWNED but missing from {DEST} — it is "
                f"authored in this repository, so nothing can regenerate it; "
                f"restore it from git rather than re-running the extractor")
        out[rel] = owned.read_text(encoding="utf-8")
    py_typed = src / "py.typed"
    out["py.typed"] = py_typed.read_text(encoding="utf-8") if py_typed.is_file() else ""
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO,
                    help="the frameforge monorepo checkout to extract from")
    ap.add_argument("--check", action="store_true",
                    help="write nothing; fail if the committed tree has drifted")
    args = ap.parse_args()

    tree = build(args.repo)

    if args.check:
        drift: list[str] = []
        for rel, want in tree.items():
            have_path = DEST / rel
            have = have_path.read_text(encoding="utf-8") if have_path.is_file() else ""
            if have != want:
                drift.append(rel)
                if have:
                    diff = list(difflib.unified_diff(
                        have.splitlines(), want.splitlines(),
                        f"committed/{rel}", f"extracted/{rel}", lineterm="", n=1))
                    print("\n".join(diff[:14]))
        extra = [str(p.relative_to(DEST)) for p in DEST.rglob("*.py")
                 if str(p.relative_to(DEST)) not in tree]
        if drift or extra:
            print(f"\nDRIFT: {len(drift)} file(s) differ, {len(extra)} unexpected: "
                  f"{(drift + extra)[:6]}")
            print("re-run `python tooling/extract_sdk.py` and review the diff")
            return 1
        print(f"in sync with {args.repo} — {len(tree)} files")
        return 0

    if DEST.exists():
        shutil.rmtree(DEST)
    for rel, text in tree.items():
        target = DEST / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    print(f"extracted {len(tree)} files from {args.repo}")
    print(f"  left behind: {', '.join(sorted(EXCLUDE))} (the engine-facing surface)")
    print(f"  generated:   {', '.join(sorted(GENERATED))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
