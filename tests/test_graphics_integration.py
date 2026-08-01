"""Cross-gap integration + regression guards for the v1.1 graphics work.

The per-gap suites prove each capability in isolation. This one covers what they
cannot: the paths where two of them meet, the invariants that must hold for ALL
of them, and the original defects, pinned so they cannot come back.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from frameforge_sdk import (
    AABBTree,
    Camera,
    DocumentBuilder,
    Quadtree,
    Scene3D,
    Vec2,
    Vec3,
    ViewingPipeline,
    circular_arc,
    curve_curve_intersections,
    fit_cubic,
    multiview,
    nurbs_curve,
    serialize,
    validate_document,
)
from frameforge_sdk.geometry import CubicBezier

GOLDENS = Path(__file__).parent / "goldens" / "scene3d_baseline.json"


def _cube(depth: float = 1.0) -> Scene3D:
    return Scene3D().extrude([[0, 0], [1, 0], [1, 1], [0, 1]], depth)


def _cam() -> Camera:
    return Camera(eye=Vec3(3.0, 2.5, 4.0))


# --------------------------------------------------------------------------- #
#  The original defects, pinned                                                #
# --------------------------------------------------------------------------- #
def test_regression_viewing_pipeline_no_longer_silently_drops_a_vertex():
    """Gap 1's defect: a 3-point chain crossing the near plane came back as a
    2-point chain joined by a chord nobody authored."""
    vp = ViewingPipeline(
        camera=Camera(eye=Vec3(0, 0, 0), target=Vec3(0, 0, -1), near=1.0),
        box=[0, 0, 100, 100])
    chain = [Vec3(0, 0, -5), Vec3(0, 1, 5), Vec3(0, 2, -5)]
    assert len(vp.project(chain, mode="points")) == 2      # the old, lossy answer
    assert len(vp.project(chain)) == 4                     # both crossings restored


def test_regression_gouraud_is_no_longer_a_flat_fill():
    """Gap 2's defect: the mode named for interpolation did not interpolate."""
    group = (Scene3D().revolve([[0.0, -1.0], [0.7, 0.0], [0.0, 1.0]], segments=8)
             .render(box=[0, 0, 120, 120], camera=_cam(), shading="gouraud"))
    assert any(isinstance(c.get("fill"), dict) for c in group["children"])


def test_regression_penetrating_faces_are_split_not_misordered():
    """Gap 3's defect: average depth cannot order two quads that pass through
    each other, and silently painted one wholly over the other."""
    scene = Scene3D()
    scene.mesh([Vec3(-2, -2, 0), Vec3(2, -2, 0), Vec3(2, 2, 0), Vec3(-2, 2, 0)], [[0, 1, 2, 3]])
    scene.mesh([Vec3(0, -2, -2), Vec3(0, 2, -2), Vec3(0, 2, 2), Vec3(0, -2, 2)], [[0, 1, 2, 3]])
    cam = Camera(eye=Vec3(0, 0, 10), target=Vec3(0, 0, 0))
    assert len(scene.render(box=[0, 0, 100, 100], camera=cam)["children"]) == 2
    assert len(scene.render(box=[0, 0, 100, 100], camera=cam,
                            depth_sort="newell")["children"]) > 2


def test_regression_a_conic_is_now_exact():
    """Gap 5's defect: every circle was a cubic approximation."""
    arc = circular_arc(radius=3.0, sweep_angle=90.0)
    assert all(math.hypot(arc.point(i / 32).x, arc.point(i / 32).y)
               == pytest.approx(3.0, abs=1e-12) for i in range(33))


# --------------------------------------------------------------------------- #
#  Invariants that must hold across every new path                             #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("shading", ["none", "flat", "smooth", "gouraud", "phong"])
@pytest.mark.parametrize("depth_sort", ["average", "newell", "none"])
def test_every_shading_and_depth_combination_validates(shading, depth_sort):
    group = _cube().render(box=[0, 0, 120, 120], camera=_cam(),
                           shading=shading, depth_sort=depth_sort, id="s")
    b = DocumentBuilder(title="combo", profile="diagram")
    b.page("p1", canvas={"size": [200, 200], "units": "px"}).add(group)
    validate_document(b.build())


@pytest.mark.parametrize("hidden", ["omit", "dash", "show"])
def test_every_hidden_line_mode_validates(hidden):
    group = _cube().wireframe(box=[0, 0, 120, 120], camera=_cam(), hidden=hidden, id="w")
    b = DocumentBuilder(title="wire", profile="diagram")
    b.page("p1", canvas={"size": [200, 200], "units": "px"}).add(group)
    validate_document(b.build())


@pytest.mark.parametrize("depth_sort", ["average", "newell", "none"])
def test_rendering_is_deterministic(depth_sort):
    """Same input, same output — twice. Newell mutates a work queue, so this is
    a real risk there, not a formality."""
    a = _cube().render(box=[0, 0, 120, 120], camera=_cam(), depth_sort=depth_sort)
    b = _cube().render(box=[0, 0, 120, 120], camera=_cam(), depth_sort=depth_sort)
    assert a == b


def test_wireframe_is_deterministic():
    cam = _cam()
    assert (_cube().wireframe(box=[0, 0, 120, 120], camera=cam, hidden="omit")
            == _cube().wireframe(box=[0, 0, 120, 120], camera=cam, hidden="omit"))


def test_newell_never_loses_the_whole_scene():
    """Splitting must not be able to empty a scene that renders under `average`."""
    scene = Scene3D().revolve([[0.0, -1.0], [0.6, -0.2], [0.6, 0.2], [0.0, 1.0]], segments=10)
    cam = _cam()
    average = scene.render(box=[0, 0, 120, 120], camera=cam, depth_sort="average")
    newell = scene.render(box=[0, 0, 120, 120], camera=cam, depth_sort="newell")
    assert len(newell["children"]) >= len(average["children"])


def test_a_scene_clipped_entirely_away_renders_an_empty_group():
    """The cube spans z in [0, 1]; this camera sits at the origin looking down
    -z, so the whole solid is behind the eye and nothing survives the clip."""
    behind = Camera(eye=Vec3(0, 0, 0), target=Vec3(0, 0, -1), near=1.0)
    group = _cube().render(box=[0, 0, 100, 100], camera=behind, near_clip=True)
    assert group["children"] == []
    assert group["box"] == [0, 0, 100, 100]


def test_an_empty_scene_renders_and_wireframes_cleanly():
    assert Scene3D().render(box=[0, 0, 10, 10])["children"] == []
    assert Scene3D().wireframe(box=[0, 0, 10, 10])["children"] == []


# --------------------------------------------------------------------------- #
#  Gaps meeting each other                                                     #
# --------------------------------------------------------------------------- #
def test_newell_and_hidden_line_agree_about_what_is_in_front():
    """Two views of one occlusion fact: the face Newell paints LAST is the face
    whose edges hidden-line removal keeps."""
    scene = Scene3D()
    scene.mesh([Vec3(-1, -1, -6), Vec3(1, -1, -6), Vec3(1, 1, -6), Vec3(-1, 1, -6)],
               [[0, 1, 2, 3]], id="back")
    scene.mesh([Vec3(-1, -1, 0), Vec3(1, -1, 0), Vec3(1, 1, 0), Vec3(-1, 1, 0)],
               [[0, 1, 2, 3]], id="front")
    cam = Camera(eye=Vec3(0, 0, 10), target=Vec3(0, 0, 0))
    painted = scene.render(box=[0, 0, 100, 100], camera=cam, depth_sort="newell")
    assert painted["children"][-1]["id"] == "front"

    wire = scene.wireframe(box=[0, 0, 100, 100], camera=cam, hidden="omit")
    kept = {s["id"].rsplit("-", 1)[0] for s in wire["children"] if "id" in s}
    assert "front" in kept


def test_multiview_wireframe_composes_pipeline_and_hidden_line():
    """Gap 1 + Gap 4 + the drawing primitive they exist for."""
    group = multiview(_cube(), box=[0, 0, 400, 400], wireframe=True, hidden="dash")
    b = DocumentBuilder(title="mv", profile="diagram")
    b.page("p1", canvas={"size": [420, 420], "units": "px"}).add(group)
    validate_document(b.build())


def test_curves_and_the_spatial_index_compose():
    """Gap 5 + Gap 6: index sampled curves, then intersect only the candidates."""
    a = CubicBezier(Vec2(0, 0), Vec2(1, 3), Vec2(3, 3), Vec2(4, 0))
    b = CubicBezier(Vec2(2, -2), Vec2(2, 1), Vec2(2, 3), Vec2(2, 4))
    far = CubicBezier(Vec2(50, 50), Vec2(51, 51), Vec2(52, 51), Vec2(53, 50))

    from frameforge_sdk import bounds_of

    tree = AABBTree()
    for name, curve in (("a", a), ("b", b), ("far", far)):
        tree.insert(name, bounds_of([curve.p0, curve.p1, curve.p2, curve.p3]))
    candidates = {frozenset(p) for p in tree.pairs()}
    assert frozenset({"a", "b"}) in candidates
    assert not any("far" in p for p in candidates)
    assert len(curve_curve_intersections(a, b)) == 1


def test_a_fitted_curve_round_trips_into_a_document():
    pts = [Vec2(x, math.sin(x) * 20 + 40) for x in [i * 2.0 for i in range(40)]]
    curves = fit_cubic(pts, tolerance=1.0)
    b = DocumentBuilder(title="fit", profile="diagram")
    page = b.page("p1", canvas={"size": [200, 120], "units": "px"})
    for c in curves:
        page.add({"type": "polyline", "fill": "none", "stroke": "#333",
                  "points": [[c.point(i / 12).x, c.point(i / 12).y] for i in range(13)]})
    doc = b.build()
    validate_document(doc)
    assert serialize(doc, format="yaml")


def test_nurbs_output_is_authorable():
    curve = nurbs_curve([Vec2(0, 0), Vec2(30, 80), Vec2(90, 80), Vec2(120, 0)], degree=3)
    b = DocumentBuilder(title="nurbs", profile="diagram")
    b.page("p1", canvas={"size": [200, 120], "units": "px"}).add(
        {"type": "polyline", "fill": "none", "stroke": "#333",
         "points": [[p.x, p.y] for p in curve.sample(24)]})
    validate_document(b.build())


# --------------------------------------------------------------------------- #
#  The broad phase changes cost, never results                                 #
# --------------------------------------------------------------------------- #
def test_the_broad_phase_agrees_with_brute_force():
    import random

    rng = random.Random(20260801)
    boxes = []
    for i in range(120):
        x, y = rng.uniform(0, 200), rng.uniform(0, 200)
        boxes.append((f"b{i}", (x, y, x + rng.uniform(1, 12), y + rng.uniform(1, 12))))
    tree = AABBTree()
    for key, box in boxes:
        tree.insert(key, box)

    def overlaps(a, b):
        return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])

    brute = {frozenset({ka, kb})
             for i, (ka, ba) in enumerate(boxes)
             for kb, bb in boxes[i + 1:] if overlaps(ba, bb)}
    assert {frozenset(p) for p in tree.pairs()} == brute


def test_quadtree_range_query_agrees_with_brute_force():
    import random

    rng = random.Random(7)
    pts = [Vec2(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(300)]
    qt = Quadtree(bounds=(0.0, 0.0, 100.0, 100.0), capacity=4)
    for p in pts:
        qt.insert(p)
    region = (20.0, 30.0, 60.0, 70.0)
    expected = {(p.x, p.y) for p in pts
                if region[0] <= p.x <= region[2] and region[1] <= p.y <= region[3]}
    assert {(p.x, p.y) for p in qt.query(region)} == expected


# --------------------------------------------------------------------------- #
#  The goldens, again, from the integration side                               #
# --------------------------------------------------------------------------- #
def test_all_pre_change_goldens_still_hold():
    """Every default-path golden captured before this work, in one assertion."""
    goldens = json.loads(GOLDENS.read_text())
    iso = Scene3D().extrude([[0, 0], [1, 0], [1, 1], [0, 1]], 0.8)
    rev = Scene3D().revolve([[0.0, -1.0], [0.7, -0.3], [0.7, 0.3], [0.0, 1.0]], segments=8)
    cam = Camera(eye=Vec3(2.5, 2.0, 3.0))
    assert iso.render(box=[0, 0, 200, 200]) == goldens["iso_cube_default"]
    assert rev.render(box=[0, 0, 160, 160], camera=cam,
                      shading="lambert") == goldens["persp_revolve_lambert"]
    assert iso.render(box=[0, 0, 200, 200], cull_backfaces=True,
                      near_clip=True) == goldens["iso_cube_cull_nearclip"]
    assert rev.render(box=[0, 0, 160, 160], camera=cam,
                      shading="phong") == goldens["persp_revolve_phong"]
    # The ONE deliberate behaviour change: legacy `gouraud` now lives as `smooth`.
    assert rev.render(box=[0, 0, 160, 160], camera=cam,
                      shading="smooth") == goldens["persp_revolve_gouraud_LEGACY"]
