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
    declared = {"model.py", "metrics.py", "io.py", "__init__.py", "uml/_v2.py",
                # build/build_dict wrapped for authoring-site errors, and
                # define_target given the output=/**fields passthrough.
                "author.py"}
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


def test_an_optional_backend_that_is_broken_degrades_like_an_absent_one():
    """`_metrics_port` probes optional accelerators at IMPORT time. It used to
    catch only ImportError, so an installed-but-BROKEN backend — a half-finished
    edit in an editable sibling checkout, a bad C extension — raised straight
    through and took the whole SDK's import down with it.

    The contract of an optional accelerator is "use it if it works". Anything
    that stops it working must degrade to the per-character estimate, exactly as
    absence does.
    """
    import ast

    source = (SRC / "_metrics_port.py").read_text(encoding="utf-8")
    load = next(node for node in ast.walk(ast.parse(source))
                if isinstance(node, ast.FunctionDef) and node.name == "_load")
    handlers = [h for node in ast.walk(load) if isinstance(node, ast.Try)
                for h in node.handlers]
    assert handlers, "the backend probe must be guarded"
    for handler in handlers:
        assert isinstance(handler.type, ast.Name) and handler.type.id == "Exception", (
            "probing an optional backend must not let a broken one escape")


# --------------------------------------------------------------------------- #
#  The SDK-owned rewires, pinned WITHOUT needing a monorepo checkout           #
# --------------------------------------------------------------------------- #
# Everything above needs the sibling monorepo and skips without it. These do
# not: they check the rewrite rules against the committed tree itself, so the
# rules stay honest on a machine that only has this repository — which is the
# machine they were written on.
def test_sdk_owned_modules_are_present_and_declared():
    ex = _extractor()
    assert ex.SDK_OWNED, "SDK_OWNED should not be empty while the modules exist"
    for rel in ex.SDK_OWNED:
        assert (SRC / rel).is_file(), f"{rel} is declared SDK-owned but missing"


def test_the_author_rewrite_reproduces_the_committed_builder():
    """Reconstruct the pre-rewrite form, re-apply the rules, expect what is
    committed. This is what `--check` would assert if upstream were here."""
    ex = _extractor()
    committed = (SRC / "author.py").read_text(encoding="utf-8")

    upstream = committed.replace("    @explained\n", "")
    upstream = upstream.replace("from frameforge_sdk.explain import explained\n", "")
    upstream = upstream.replace(*reversed(ex._TARGET_OUTPUT_SIGNATURE))
    upstream = upstream.replace(*reversed(ex._TARGET_OUTPUT_BODY))
    assert upstream != committed, "the reversal did nothing — the rules moved"

    rewritten, notes = ex.rewrite("author.py", upstream)
    assert rewritten == committed
    assert any("explained" in note for note in notes)


def test_the_author_rewrite_fails_loudly_if_upstream_moves():
    """A silently skipped rewrite would ship an SDK missing the wiring."""
    ex = _extractor()
    with pytest.raises(SystemExit):
        ex.rewrite("author.py", "def build(self):\n    pass\n")


def test_every_sdk_owned_export_reaches_the_package_root():
    ex = _extractor()
    committed = (SRC / "__init__.py").read_text(encoding="utf-8")
    for name in ex.SDK_OWNED_EXPORTS:
        assert f'"{name}",' in committed, f"{name} missing from __all__"
        import frameforge_sdk

        assert getattr(frameforge_sdk, name, None) is not None


def test_the_export_rewrite_is_idempotent():
    """It is applied to an already-rewritten file by the test above; a second
    pass must not duplicate the import block or the `__all__` entries."""
    ex = _extractor()
    committed = (SRC / "__init__.py").read_text(encoding="utf-8")
    assert ex.add_sdk_owned_exports(committed) == committed
