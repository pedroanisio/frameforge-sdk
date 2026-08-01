"""Gap 1 — `ViewingPipeline` is the SDK's single viewing pipeline.

Before this suite the SDK carried two: the exported `geometry.ViewingPipeline`,
whose `project()` *dropped* vertices at/behind the near plane (silently rewriting
a polyline's topology into a wrong straight chord between the survivors), and a
second, correct one hand-rolled inside `draw.Scene3D.render` (Sutherland-Hodgman
near clip, back-face culling, painter depth key). The exported one had zero
callers and zero tests.

The domain's own framing (Foley, *Principles and Practice*; Harrington ch. 6/8)
is that clipping is a *stage of one pipeline*, not a per-call-site choice. These
tests assert exactly that: one implementation, composed by `Scene3D`.
"""
from __future__ import annotations

import math

import pytest

from frameforge_sdk import Camera, Scene3D, Vec2, Vec3, ViewingPipeline
from frameforge_sdk import geometry as g


def _straddling_camera() -> Camera:
    """A camera whose near plane cuts through the geometry under test."""
    return Camera(eye=Vec3(0.0, 0.0, 0.0), target=Vec3(0.0, 0.0, -1.0), near=1.0, far=50.0)


# --------------------------------------------------------------------------- #
#  The defect: dropping a vertex instead of clipping the segment               #
# --------------------------------------------------------------------------- #
def test_polyline_crossing_the_near_plane_is_clipped_not_dropped():
    """A segment that crosses the near plane must be CUT at the plane.

    The legacy behaviour dropped the behind-plane vertex, leaving a chord
    straight from the previous surviving vertex to the next one — geometry the
    author never authored.
    """
    vp = ViewingPipeline(camera=_straddling_camera(), box=[0, 0, 100, 100])
    # z=-5 is in front of the near plane (1.0), z=+5 is behind the eye.
    pts = vp.project([Vec3(0.0, 0.0, -5.0), Vec3(0.0, 1.0, 5.0)])
    # Legacy: 1 point (the behind one silently vanishes). Correct: 2 — the
    # in-front vertex plus the intersection with the near plane.
    assert len(pts) == 2, "the crossing segment must yield a clipped endpoint"
    assert all(isinstance(p, Vec2) for p in pts)


def test_clip_polyline_near_inserts_the_plane_intersection():
    """The inserted vertex lies ON the near plane, in world space."""
    cam = _straddling_camera()
    vp = ViewingPipeline(camera=cam, box=[0, 0, 100, 100])
    kept = vp.clip_polyline([Vec3(0.0, 0.0, -5.0), Vec3(0.0, 0.0, 5.0)])
    assert len(kept) == 2
    # Looking down -z from the origin with near=1.0, the near plane is z == -1.
    assert kept[-1].z == pytest.approx(-1.0, abs=1e-9)


def test_points_mode_preserves_the_legacy_drop_semantics():
    """An unordered point CLOUD has no segments to clip, so dropping is right —
    but it must be asked for explicitly rather than being the silent default."""
    vp = ViewingPipeline(camera=_straddling_camera(), box=[0, 0, 100, 100])
    pts = vp.project([Vec3(0.0, 0.0, -5.0), Vec3(0.0, 1.0, 5.0)], mode="points")
    assert len(pts) == 1


def test_fully_visible_geometry_is_untouched_by_the_clip_stage():
    vp = ViewingPipeline(camera=_straddling_camera(), box=[0, 0, 100, 100])
    face = [Vec3(-1.0, -1.0, -5.0), Vec3(1.0, -1.0, -5.0), Vec3(0.0, 1.0, -5.0)]
    assert vp.clip_polygon(face) == list(face)


def test_a_polygon_entirely_behind_the_near_plane_clips_to_nothing():
    vp = ViewingPipeline(camera=_straddling_camera(), box=[0, 0, 100, 100])
    behind = [Vec3(0.0, 0.0, 5.0), Vec3(1.0, 0.0, 5.0), Vec3(0.0, 1.0, 5.0)]
    assert vp.clip_polygon(behind) == []


# --------------------------------------------------------------------------- #
#  The pipeline exposes every stage the docstring names                        #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "stage", ["clip_polyline", "clip_polygon", "project_polygon", "depth_key", "is_back_face"]
)
def test_every_named_stage_is_a_real_method(stage):
    """The old docstring deferred clipping/culling/ordering to 'B2's job'. B2
    shipped — into `Scene3D`. These are the stages, on the pipeline."""
    assert callable(getattr(ViewingPipeline, stage, None)), f"missing stage: {stage}"


def test_is_back_face_agrees_with_winding():
    vp = ViewingPipeline(camera=_straddling_camera(), box=[0, 0, 100, 100])
    ccw = [Vec2(0.0, 0.0), Vec2(1.0, 0.0), Vec2(1.0, 1.0)]
    cw = list(reversed(ccw))
    assert vp.is_back_face(ccw) != vp.is_back_face(cw)


# --------------------------------------------------------------------------- #
#  Unification — Scene3D composes the pipeline rather than re-deriving it      #
# --------------------------------------------------------------------------- #
def test_scene3d_projects_a_face_identically_to_the_pipeline():
    """The behavioural proof of one implementation: the same face, same camera,
    same box, projected by each path, lands on the same page coordinates."""
    cam = Camera(eye=Vec3(2.0, 1.5, 3.0))
    box = [0.0, 0.0, 120.0, 120.0]
    face = [Vec3(-1.0, -1.0, 0.0), Vec3(1.0, -1.0, 0.0), Vec3(1.0, 1.0, 0.0), Vec3(-1.0, 1.0, 0.0)]

    group = Scene3D().mesh(face, [[0, 1, 2, 3]]).render(box=box, camera=cam)
    from_scene = group["children"][0]["points"]

    vp = ViewingPipeline(camera=cam, box=box)
    from_pipeline = [[p.x, p.y] for p in vp.fit([vp.project_polygon(face)[0]])[0]]

    flat_scene = [v for pt in from_scene for v in pt]
    flat_pipeline = [v for pt in from_pipeline for v in pt]
    assert flat_scene == pytest.approx(flat_pipeline, abs=1e-9)


def test_draw_no_longer_hand_rolls_its_own_clip_and_cull():
    """Structural guard against the two-pipelines defect returning: the helpers
    `Scene3D.render` uses must BE the geometry ones, not private copies."""
    from frameforge_sdk import draw

    assert draw._clip_near_polygon is g.clip_polygon_near
    assert draw._is_back_face is g.is_back_face


def test_scene3d_accepts_a_prebuilt_pipeline():
    """Composition, not duplication — a caller can hand `Scene3D` the pipeline."""
    cam = Camera(eye=Vec3(2.0, 1.5, 3.0))
    box = [0.0, 0.0, 120.0, 120.0]
    scene = Scene3D().extrude([[0, 0], [1, 0], [1, 1]], 0.5)
    via_camera = scene.render(box=box, camera=cam)
    via_pipeline = scene.render(box=box, pipeline=ViewingPipeline(camera=cam, box=box))
    assert via_camera == via_pipeline


def test_pipeline_and_camera_are_mutually_exclusive():
    cam = Camera(eye=Vec3(2.0, 1.5, 3.0))
    scene = Scene3D().extrude([[0, 0], [1, 0], [1, 1]], 0.5)
    with pytest.raises(ValueError, match="pipeline"):
        scene.render(box=[0, 0, 10, 10], camera=cam,
                     pipeline=ViewingPipeline(camera=cam, box=[0, 0, 10, 10]))


def test_near_plane_distance_is_taken_from_the_camera():
    """near=2 must clip strictly more than near=0.5 — the stage reads the camera
    rather than a hard-coded epsilon."""
    seg = [Vec3(0.0, 0.0, -3.0), Vec3(0.0, 0.0, -0.25)]
    shallow = ViewingPipeline(
        camera=Camera(eye=Vec3(0, 0, 0), target=Vec3(0, 0, -1), near=0.5), box=[0, 0, 10, 10])
    deep = ViewingPipeline(
        camera=Camera(eye=Vec3(0, 0, 0), target=Vec3(0, 0, -1), near=2.0), box=[0, 0, 10, 10])
    assert shallow.clip_polyline(seg)[-1].z == pytest.approx(-0.5, abs=1e-9)
    assert deep.clip_polyline(seg)[-1].z == pytest.approx(-2.0, abs=1e-9)


def test_degenerate_camera_does_not_raise():
    """A pipeline over geometry that is entirely clipped away returns empty, not
    an exception — the render path depends on it."""
    vp = ViewingPipeline(camera=_straddling_camera(), box=[0, 0, 100, 100])
    assert vp.project([Vec3(0.0, 0.0, 10.0), Vec3(1.0, 0.0, 10.0)]) == []


def test_orthographic_isometric_path_needs_no_near_clipping():
    """`Mat4.isometric()` has w == 1 everywhere; the clip stage must be a no-op
    there rather than dropping the scene."""
    vp = ViewingPipeline(camera=g.Mat4.isometric(), box=[0, 0, 100, 100])
    face = [Vec3(0.0, 0.0, 0.0), Vec3(1.0, 0.0, 0.0), Vec3(1.0, 1.0, 0.0)]
    assert len(vp.clip_polygon(face)) == 3
    assert len(vp.project(face)) == 3


def test_pipeline_accepts_a_raw_matrix_as_well_as_a_camera():
    vp = ViewingPipeline(camera=g.Mat4.isometric(), box=[0, 0, 100, 100])
    assert isinstance(vp.matrix(), g.Mat4)
    assert math.isfinite(vp.depth_key([Vec3(0, 0, 0), Vec3(1, 0, 0), Vec3(0, 1, 0)]))
