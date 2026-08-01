"""The showcase documents build, validate, and demonstrate what they claim.

A showcase that silently stops building is worse than none, so it is a test
rather than a script somebody remembers to run. These assertions are about the
DEMONSTRATION, not the prose: each page must actually contain the geometry that
makes its point.
"""
from __future__ import annotations

import importlib

import pytest

from examples.showcase import BUILDERS
from frameforge_sdk import serialize, validate_document


def _build(name: str):
    """Each showcase module's `build()` returns a DocumentBuilder; the document
    is what the assertions are about."""
    return importlib.import_module(f"examples.showcase.{name}").build().build()


def _objects(doc) -> list:
    raw = doc.model_dump(mode="python", by_alias=True, exclude_none=True)
    out: list = []

    def walk(node):
        if isinstance(node, dict):
            if "type" in node:
                out.append(node)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(raw)
    return out


@pytest.mark.parametrize("name,blurb", BUILDERS, ids=[n for n, _ in BUILDERS])
def test_every_showcase_builds_validates_and_serialises(name, blurb):
    doc = _build(name)
    validate_document(doc)                 # raises if the contract rejects it
    text = serialize(doc, format="yaml")
    assert text and "pages" in text
    assert blurb


def test_gap1_showcase_contrasts_the_two_clip_behaviours():
    """It must draw BOTH chains — the whole point is the difference."""
    ids = {o.get("id") for o in _objects(_build("gap1_viewing_pipeline"))}
    assert {"legacy", "clipped"} <= ids


def test_gap2_showcase_actually_contains_a_gradient_fill():
    fills = [o.get("fill") for o in _objects(_build("gap2_shading"))]
    assert any(isinstance(f, dict) and f.get("kind") == "linear" for f in fills), (
        "the gouraud panel must carry real gradient fills")


def test_gap3_showcase_shows_the_split():
    doc = _build("gap3_depth_sort")
    groups = [o for o in _objects(doc) if o.get("id") in ("average", "newell")]
    by_id = {g["id"]: g for g in groups}
    assert len(by_id["newell"]["children"]) > len(by_id["average"]["children"]), (
        "the Newell panel must contain more polygons — those are the split halves")


def test_gap4_showcase_dashes_hidden_edges():
    objs = _objects(_build("gap4_hidden_line"))
    assert any(o.get("stroke_style", {}).get("stroke_dasharray") for o in objs), (
        "the dashed panel must carry dashed hidden edges")


def test_gap5_showcase_plots_a_real_error_difference():
    """The error plot only makes its point if the two curves differ."""
    objs = {o.get("id"): o for o in _objects(_build("gap5_curves"))}
    cubic = objs["cubic-error"]["points"]
    rational = objs["rational-error"]["points"]
    baseline = rational[0][1]
    assert max(abs(p[1] - baseline) for p in rational) < 1e-6, "rational must be flat"
    assert max(abs(p[1] - baseline) for p in cubic) > 1.0, "the cubic must visibly deviate"


def test_gap6_showcase_draws_subdivision_and_candidate_pairs():
    objs = _objects(_build("gap6_spatial"))
    polylines = [o for o in objs if o.get("type") == "polyline"]
    rects = [o for o in objs if o.get("type") == "rect"]
    assert polylines, "candidate pairs and the nearest-neighbour link are polylines"
    assert len(rects) > 30, "boxes plus quadtree cells"
