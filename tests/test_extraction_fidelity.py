#!/usr/bin/env python3
"""test_extraction_fidelity.py — the extracted SDK is still the monorepo's SDK.

An extracted package is only trustworthy if it is a *function of upstream*
rather than a fork that happened to start there. These tests assert exactly
that: re-running the extractor over the sibling monorepo reproduces the
committed tree byte for byte, and the declared rewires are the only differences
from the originals.

They are skipped — not failed — when the sibling checkout is absent, because the
package must build and test standalone (that is the point of the split). When it
IS present, this is the strongest evidence available that the extraction is
faithful and that upstream has not drifted underneath it.

The seam tests below need no monorepo and always run: they are what stops the
engine from creeping back in.
"""
from __future__ import annotations

import ast
import importlib.util
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "frameforge_sdk"
MONOREPO = Path(os.environ.get("FRAMEFORGE_REPO", ROOT.parent / "frameforge"))
UPSTREAM = MONOREPO / "src" / "frameforge" / "sdk"

needs_monorepo = pytest.mark.skipif(
    not UPSTREAM.is_dir(),
    reason=f"sibling FrameForge checkout not found at {MONOREPO} "
           f"(set FRAMEFORGE_REPO to point at one)")


def _extractor():
    spec = importlib.util.spec_from_file_location(
        "extract_sdk", ROOT / "tooling" / "extract_sdk.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------------- #
#  Fidelity — the committed tree is what the extractor produces                #
# --------------------------------------------------------------------------- #
@needs_monorepo
def test_committed_tree_matches_a_fresh_extraction():
    """`make extract` is idempotent against what is committed."""
    tree = _extractor().build(MONOREPO)
    stale = []
    for rel, want in tree.items():
        have = SRC / rel
        if not have.is_file() or have.read_text(encoding="utf-8") != want:
            stale.append(rel)
    assert not stale, (
        f"{len(stale)} file(s) drifted from upstream: {stale[:8]} — "
        "run `make extract` and review the diff")


@needs_monorepo
def test_no_orphans_left_behind():
    """A module deleted upstream must not linger here."""
    tree = _extractor().build(MONOREPO)
    orphans = [str(p.relative_to(SRC)) for p in SRC.rglob("*.py")
               if str(p.relative_to(SRC)) not in tree]
    assert not orphans, f"modules with no upstream original: {orphans}"


@needs_monorepo
def test_only_conform_was_left_behind():
    """The exclusion list is a decision, not an accident — pin its size."""
    upstream = {p.name for p in UPSTREAM.rglob("*.py")
                if "__pycache__" not in p.parts}
    here = {p.name for p in SRC.rglob("*.py")}
    missing = upstream - here
    assert missing == {"conform.py"}, (
        f"expected exactly conform.py to stay in the monorepo, missing: {missing}")


@needs_monorepo
def test_rewires_are_the_only_engine_differences():
    """Every module that differs from its upstream original does so for a
    declared reason. A silent hand-edit fails here."""
    ex = _extractor()
    declared = {"model.py", "metrics.py", "io.py", "__init__.py", "uml/_v2.py"}
    changed = set()
    for path in UPSTREAM.rglob("*.py"):
        if path.name in ex.EXCLUDE or "__pycache__" in path.parts:
            continue
        rel = str(path.relative_to(UPSTREAM))
        original = path.read_text(encoding="utf-8")
        extracted = (SRC / rel).read_text(encoding="utf-8")
        if extracted != original.replace("frameforge.sdk", "frameforge_sdk"):
            changed.add(rel.replace(os.sep, "/"))
    assert changed <= declared, (
        f"undeclared divergence from upstream in {sorted(changed - declared)}")


# --------------------------------------------------------------------------- #
#  The seam — these run standalone and are the real guard                      #
# --------------------------------------------------------------------------- #
def test_no_module_imports_the_engine_at_module_level():
    """The whole point of the split: importing `frameforge_sdk` must never
    require the `frameforge` engine distribution."""
    offenders: list[str] = []
    for path in SRC.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            # only MODULE-level imports matter; `io.svg_to_objects` imports the
            # vector-import stage inside the function body on purpose.
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            if node.col_offset != 0:
                continue
            names = ([node.module or ""] if isinstance(node, ast.ImportFrom)
                     else [a.name for a in node.names])
            for name in names:
                if name == "frameforge" or name.startswith("frameforge."):
                    offenders.append(f"{path.relative_to(SRC)}: {name}")
    assert not offenders, "engine imported at module level: " + "; ".join(offenders)


def test_the_render_surface_is_absent():
    """conform's exports must not reappear through some other door."""
    import frameforge_sdk as sdk

    for name in ("render_pages_with_stats", "render_page_svgs", "render_html",
                 "assert_golden", "write_golden", "page_hashes",
                 "overflow_report", "collision_report", "legibility_report",
                 "paint_report"):
        assert not hasattr(sdk, name), (
            f"{name} leaked into the authoring SDK — it needs the engine")
        assert name not in sdk.__all__


def test_the_contract_comes_from_frameforge_api():
    import frameforge_api

    import frameforge_sdk

    assert frameforge_sdk.model_module() is frameforge_api.model, (
        "the SDK must use the contract package's model, so the document type "
        "has ONE identity in sys.modules")
    assert frameforge_sdk.HEAD_VERSION == frameforge_api.HEAD_VERSION


def test_third_party_dependencies_are_all_declared():
    """`pydantic` + `yaml` is the whole REQUIRED runtime surface; `fontTools`
    and the sibling packages are reachable only through declared extras. A new
    name here is a packaging decision, and it belongs in pyproject.toml rather
    than in an import line nobody costed."""
    allowed = {
        "pydantic", "yaml",                       # required
        "frameforge_api",                         # required: the contract
        "frameforge_sdk",                         # self
        "frameforge_fonts", "fontTools",          # [metrics] extra
        "frameforge", "frameforge_render",        # engine/conform, optional/lazy
        "frameforge_vision",                      # [svg] extra
    }
    stdlib = set(sys.stdlib_module_names)
    found: set[str] = set()
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                found.add(node.module.split(".")[0])
            elif isinstance(node, ast.Import):
                found.update(a.name.split(".")[0] for a in node.names)
    unexpected = found - stdlib - allowed - {"__future__"}
    assert not unexpected, f"undeclared third-party dependency: {sorted(unexpected)}"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
