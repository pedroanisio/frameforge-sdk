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

THE FOUR REWIRES
----------------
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
                        imports and from `__all__`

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
except ImportError:  # pragma: no cover - exercised by the absent-extra branch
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

    if rel == "__init__.py":
        text, dropped = drop_conform(text)
        notes.append(f"dropped {dropped} conform re-export(s)")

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
