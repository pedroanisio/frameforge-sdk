"""The showcase documents render to SVG — with the real engine, when present.

Rendering is deliberately NOT the SDK's job, so this suite is separate from
`test_showcase.py` (which proves the documents build and validate, and always
runs). Here the engine is a dev-only dependency: present in a full
`uv sync --all-groups`, skipped otherwise, so the package still tests standalone.
"""
from __future__ import annotations

import importlib
import re

import pytest

from examples.showcase import BUILDERS

engine = pytest.importorskip(
    "frameforge_render.application.renderer",
    reason="the render engine is a dev-only extra; `uv sync --all-groups` installs it")


def _svgs(name: str) -> list[str]:
    from examples.showcase._common import render_svg

    module = importlib.import_module(f"examples.showcase.{name}")
    return render_svg(module.build().build())


@pytest.mark.parametrize("name,_blurb", BUILDERS, ids=[n for n, _ in BUILDERS])
def test_every_showcase_renders_to_svg(name, _blurb):
    pages = _svgs(name)
    assert len(pages) == 1, "each showcase is a single page"
    svg = pages[0]
    assert svg.lstrip().startswith("<svg")
    assert svg.rstrip().endswith("</svg>")
    assert 'viewBox="0 0 960 620"' in svg, "the page box must survive rendering"


@pytest.mark.parametrize("name,_blurb", BUILDERS, ids=[n for n, _ in BUILDERS])
def test_no_showcase_renders_an_empty_page(name, _blurb):
    """A page that validates but draws nothing would pass every other test here."""
    svg = _svgs(name)[0]
    geometry = len(re.findall(r"<(polygon|polyline|path|ellipse|circle)\b", svg))
    text = len(re.findall(r"<text\b", svg))
    assert geometry >= 5, f"{name} drew only {geometry} geometry marks — it demonstrates nothing"
    assert text >= 4, f"{name} has {text} labels — the panels must be legible"


def test_the_gouraud_showcase_emits_real_svg_gradients():
    """Gap 2's whole claim, checked at the far end of the pipeline: the document
    said `linear`, and the renderer produced `<linearGradient>` with two stops."""
    svg = _svgs("gap2_shading")[0]
    gradients = re.findall(r"<linearGradient\b[^>]*>", svg)
    assert len(gradients) > 20, "the gouraud panel must carry many gradients"
    for g in gradients:
        assert 'gradientUnits="userSpaceOnUse"' in g, (
            "the gradient axis is page geometry, not a bounding-box fraction")
    assert len(re.findall(r"<stop\b", svg)) >= 2 * len(gradients)


def test_the_hidden_line_showcase_emits_dashed_strokes():
    svg = _svgs("gap4_hidden_line")[0]
    assert "stroke-dasharray" in svg, "hidden edges must reach the SVG as dashes"


def test_rendering_is_reproducible():
    assert _svgs("gap3_depth_sort") == _svgs("gap3_depth_sort")
