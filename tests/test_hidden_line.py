"""Gap 4 — hidden-line removal, the technical-illustration case.

`solids.py` ships `multiview`, `section_loops` and `section_object`: engineering
drawing primitives. But the only occlusion the SDK could do was painting opaque
faces in depth order, so a *wireframe* view — the thing an engineering drawing
actually is — had no way to hide or dash its occluded edges.

Harrington indexes "Hidden lines, 68-69" separately from HIDDEN-SURFACE-CHECK
precisely because it is a different algorithm: you clip each edge against the
faces that cover it, in screen space, keeping the sub-segments that survive.

`hidden="omit"` drops them (a clean line drawing), `hidden="dash"` keeps them
dashed (the drafting convention), `hidden="show"` is a plain wireframe.
"""
from __future__ import annotations

from itertools import pairwise

import pytest

from frameforge_sdk import Camera, DocumentBuilder, Scene3D, Vec3, validate_document


def _cube() -> Scene3D:
    return Scene3D().extrude([[0, 0], [1, 0], [1, 1], [0, 1]], 1.0)


def _front_camera() -> Camera:
    return Camera(eye=Vec3(0.5, 0.5, 6.0), target=Vec3(0.5, 0.5, 0.5), near=0.1, far=50.0)


def _segments(group) -> list:
    return [c for c in group["children"] if c.get("type") == "polyline"]


def _total_length(group) -> float:
    total = 0.0
    for seg in _segments(group):
        pts = seg["points"]
        for a, b in pairwise(pts):
            total += ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
    return total


# --------------------------------------------------------------------------- #
#  The capability exists at all                                                #
# --------------------------------------------------------------------------- #
def test_scene3d_has_a_wireframe_renderer():
    assert callable(getattr(Scene3D, "wireframe", None))


def test_wireframe_emits_open_polylines_not_filled_faces():
    group = _cube().wireframe(box=[0, 0, 100, 100], camera=_front_camera())
    assert _segments(group), "a wireframe is made of edges"
    for seg in _segments(group):
        assert seg.get("closed") is not True
        assert seg.get("fill") in (None, "none")


# --------------------------------------------------------------------------- #
#  Occlusion actually happens                                                  #
# --------------------------------------------------------------------------- #
def test_omitting_hidden_edges_draws_strictly_less_than_showing_them():
    """A solid cube seen face-on hides its three back edges and the far face."""
    cam, box = _front_camera(), [0, 0, 100, 100]
    shown = _cube().wireframe(box=box, camera=cam, hidden="show")
    omitted = _cube().wireframe(box=box, camera=cam, hidden="omit")
    assert _total_length(omitted) < _total_length(shown)


def test_an_edge_fully_behind_a_face_disappears_entirely():
    """A small quad parked directly behind a large one contributes no visible
    edge at all under `omit`."""
    scene = Scene3D()
    scene.mesh([Vec3(-3, -3, 0), Vec3(3, -3, 0), Vec3(3, 3, 0), Vec3(-3, 3, 0)],
               [[0, 1, 2, 3]], id="blocker")
    scene.mesh([Vec3(-1, -1, -4), Vec3(1, -1, -4), Vec3(1, 1, -4), Vec3(-1, 1, -4)],
               [[0, 1, 2, 3]], id="hidden")
    cam = Camera(eye=Vec3(0, 0, 12), target=Vec3(0, 0, 0), near=0.1, far=100.0)
    group = scene.wireframe(box=[0, 0, 100, 100], camera=cam, hidden="omit")
    assert all(seg.get("id") != "hidden" for seg in _segments(group))


def test_a_partially_occluded_edge_is_split_into_its_visible_parts():
    """The blocker covers the middle of a long edge, so one edge becomes two
    visible sub-segments — the defining behaviour of hidden-line removal."""
    scene = Scene3D()
    scene.mesh([Vec3(-1, -1, 0), Vec3(1, -1, 0), Vec3(1, 1, 0), Vec3(-1, 1, 0)],
               [[0, 1, 2, 3]], id="blocker")
    scene.mesh([Vec3(-4, 0, -3), Vec3(4, 0, -3), Vec3(4, 0.05, -3), Vec3(-4, 0.05, -3)],
               [[0, 1, 2, 3]], id="bar")
    cam = Camera(eye=Vec3(0, 0, 12), target=Vec3(0, 0, 0), near=0.1, far=100.0)
    group = scene.wireframe(box=[0, 0, 200, 200], camera=cam, hidden="omit")
    bar_parts = [s for s in _segments(group) if s.get("id", "").startswith("bar")]
    assert len(bar_parts) >= 2, "the occluded middle must break the edge in two"


def test_dashed_mode_keeps_the_hidden_length_but_marks_it():
    """Drafting convention: hidden detail stays on the drawing, dashed."""
    cam, box = _front_camera(), [0, 0, 100, 100]
    shown = _cube().wireframe(box=box, camera=cam, hidden="show")
    dashed = _cube().wireframe(box=box, camera=cam, hidden="dash")
    assert _total_length(dashed) == pytest.approx(_total_length(shown), rel=1e-6)
    def dashed_flag(seg):
        return seg.get("stroke_style", {}).get("stroke_dasharray")

    assert any(dashed_flag(seg) for seg in _segments(dashed)), (
        "hidden sub-segments must be dashed")
    assert any(not dashed_flag(seg) for seg in _segments(dashed)), (
        "visible sub-segments must stay solid")


def test_hidden_show_is_the_plain_wireframe():
    group = _cube().wireframe(box=[0, 0, 100, 100], camera=_front_camera(), hidden="show")
    assert not any(seg.get("stroke_style", {}).get("stroke_dasharray")
                   for seg in _segments(group))


def test_unknown_hidden_mode_raises():
    with pytest.raises(ValueError, match="hidden"):
        _cube().wireframe(box=[0, 0, 10, 10], hidden="invisible")


# --------------------------------------------------------------------------- #
#  Integration with the drawing primitives it exists for                       #
# --------------------------------------------------------------------------- #
def test_multiview_can_render_hidden_line_panels():
    from frameforge_sdk import multiview

    group = multiview(_cube(), box=[0, 0, 400, 400], wireframe=True, hidden="dash")
    assert group["children"], "multiview must still produce panels"
    polylines = [c for panel in group["children"] if panel.get("type") == "group"
                 for c in panel.get("children", []) if c.get("type") == "polyline"]
    assert polylines, "each panel is a line drawing now"


def test_wireframe_output_validates_against_the_contract():
    group = _cube().wireframe(box=[0, 0, 100, 100], camera=_front_camera(),
                              hidden="dash", id="wf")
    b = DocumentBuilder(title="wireframe", profile="diagram")
    page = b.page("p1", canvas={"size": [200, 200], "units": "px"})
    page.add(group)
    validate_document(b.build())


def test_wireframe_composes_the_same_viewing_pipeline():
    """Gap 1's unification must cover this path too — no third pipeline."""
    from frameforge_sdk import ViewingPipeline

    cam, box = _front_camera(), [0.0, 0.0, 100.0, 100.0]
    scene = _cube()
    assert (scene.wireframe(box=box, camera=cam)
            == scene.wireframe(box=box, pipeline=ViewingPipeline(camera=cam, box=box)))


def test_stroke_width_travels_in_the_contract_s_stroke_style_bundle():
    """Regression: `stroke_width` is not a top-level polyline field — the model
    rejects it there. It belongs in the inline `stroke_style` bundle, alongside
    the dash pattern."""
    group = _cube().wireframe(box=[0, 0, 100, 100], camera=_front_camera(),
                              hidden="dash", stroke_width=1.5, id="wf")
    assert any(seg.get("stroke_style", {}).get("stroke_width") == 1.5
               for seg in _segments(group))
    assert not any("stroke_width" in seg for seg in _segments(group))
    b = DocumentBuilder(title="wireframe", profile="diagram")
    b.page("p1", canvas={"size": [200, 200], "units": "px"}).add(group)
    validate_document(b.build())
