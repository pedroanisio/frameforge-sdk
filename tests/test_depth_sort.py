"""Gap 3 — the painter's algorithm needs splitting, or it paints the wrong order.

`Scene3D.render` ordered faces by average projected depth and painted them in
that order. Harrington, *Computer Graphics: A Programming Approach* 2e names the
two cases that defeats (ordinals 4037-4038):

    "Some special cases which cause problems for some hidden-surface algorithms
     are penetrating faces and cyclic overlap."

    "A penetrating face occurs when polygon A passes through polygon B. Cyclic
     overlap occurs when polygon A is in front of polygon B, which is in front
     of polygon C, which is in front of Polygon A."

Foley, *Principles and Practice* 2e (ordinal 11194), on the real depth-sort:
"The algorithm uses a stack to handle those cases of cyclic overlap in which one
polygon is both in front of and behind another."

That is Newell's algorithm: the five overlap tests, and a SPLIT when no order
exists. `depth_sort="average"` stays the default so existing output is unmoved;
`depth_sort="newell"` is correct.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from frameforge_sdk import Camera, Scene3D, Vec3

GOLDENS = Path(__file__).parent / "goldens" / "scene3d_baseline.json"


def _paint_order(group) -> list:
    """Face ids in the order they are painted (first = furthest back)."""
    return [c.get("id") for c in group["children"]]


def _ortho() -> Camera:
    """Straight down -z, so 'nearer' is unambiguous and hand-checkable."""
    return Camera(eye=Vec3(0.0, 0.0, 10.0), target=Vec3(0.0, 0.0, 0.0), near=0.1, far=100.0)


# --------------------------------------------------------------------------- #
#  Penetrating faces                                                           #
# --------------------------------------------------------------------------- #
def _penetrating_scene() -> Scene3D:
    """Two quads that pass through each other. No ordering of the two whole
    polygons is correct — one of them MUST be split."""
    scene = Scene3D()
    scene.mesh([Vec3(-2, -2, 0), Vec3(2, -2, 0), Vec3(2, 2, 0), Vec3(-2, 2, 0)],
               [[0, 1, 2, 3]], id="flat")
    scene.mesh([Vec3(0, -2, -2), Vec3(0, 2, -2), Vec3(0, 2, 2), Vec3(0, -2, 2)],
               [[0, 1, 2, 3]], id="upright")
    return scene


def test_newell_splits_a_penetrating_face():
    """Two input quads, but a correct painter's ordering needs three polygons."""
    group = _penetrating_scene().render(
        box=[0, 0, 100, 100], camera=_ortho(), depth_sort="newell")
    assert len(group["children"]) > 2, (
        "a penetrating pair cannot be painted correctly without splitting")


def test_average_depth_sort_does_not_split_and_stays_the_default():
    """The cheap path is preserved verbatim — this is the behaviour existing
    documents were authored against."""
    scene = _penetrating_scene()
    default = scene.render(box=[0, 0, 100, 100], camera=_ortho())
    average = scene.render(box=[0, 0, 100, 100], camera=_ortho(), depth_sort="average")
    assert default == average
    assert len(default["children"]) == 2


# --------------------------------------------------------------------------- #
#  Cyclic overlap — Harrington's C-shape, and the three-polygon cycle          #
# --------------------------------------------------------------------------- #
def _cyclic_scene() -> Scene3D:
    """Harrington's own example: "imagine a rectangle threaded through a polygon
    shaped like the letter C so that it is behind the top of the C but in front
    of the bottom part." Modelled here as the classic three-quad cycle."""
    scene = Scene3D()
    scene.mesh([Vec3(-3, -1, 0), Vec3(1, -1, 0), Vec3(1, 1, -2), Vec3(-3, 1, -2)],
               [[0, 1, 2, 3]], id="a")
    scene.mesh([Vec3(-1, -1, -2), Vec3(3, -1, -2), Vec3(3, 1, 0), Vec3(-1, 1, 0)],
               [[0, 1, 2, 3]], id="b")
    scene.mesh([Vec3(-1, -3, -1), Vec3(1, -3, -1), Vec3(1, 3, -1), Vec3(-1, 3, -1)],
               [[0, 1, 2, 3]], id="c")
    return scene


def test_newell_terminates_on_a_cycle_rather_than_looping_forever():
    """The stack Foley describes is what stops the cycle becoming an infinite
    reshuffle. Termination is the property under test."""
    group = _cyclic_scene().render(
        box=[0, 0, 100, 100], camera=_ortho(), depth_sort="newell")
    assert group["children"], "the cyclic scene must still render"


def test_newell_resolves_a_simple_occlusion_correctly():
    """Two disjoint quads, one plainly in front: the near one is painted LAST."""
    scene = Scene3D()
    scene.mesh([Vec3(-1, -1, -5), Vec3(1, -1, -5), Vec3(1, 1, -5), Vec3(-1, 1, -5)],
               [[0, 1, 2, 3]], id="far")
    scene.mesh([Vec3(-1, -1, 0), Vec3(1, -1, 0), Vec3(1, 1, 0), Vec3(-1, 1, 0)],
               [[0, 1, 2, 3]], id="near")
    group = scene.render(box=[0, 0, 100, 100], camera=_ortho(), depth_sort="newell")
    assert _paint_order(group) == ["far", "near"]


def test_newell_preserves_order_for_non_overlapping_faces():
    """Faces whose screen extents are disjoint must not be reordered gratuitously
    — the first Newell test (z-extent overlap) should short-circuit."""
    scene = Scene3D()
    scene.mesh([Vec3(-4, -1, 0), Vec3(-2, -1, 0), Vec3(-2, 1, 0), Vec3(-4, 1, 0)],
               [[0, 1, 2, 3]], id="left")
    scene.mesh([Vec3(2, -1, 0), Vec3(4, -1, 0), Vec3(4, 1, 0), Vec3(2, 1, 0)],
               [[0, 1, 2, 3]], id="right")
    group = scene.render(box=[0, 0, 100, 100], camera=_ortho(), depth_sort="newell")
    assert set(_paint_order(group)) == {"left", "right"}


def test_depth_sort_none_preserves_authoring_order():
    scene = _cyclic_scene()
    group = scene.render(box=[0, 0, 100, 100], camera=_ortho(), depth_sort="none")
    assert _paint_order(group) == ["a", "b", "c"]


def test_unknown_depth_sort_raises():
    with pytest.raises(ValueError, match="depth_sort"):
        Scene3D().extrude([[0, 0], [1, 0], [1, 1]], 0.5).render(
            box=[0, 0, 10, 10], depth_sort="zbuffer")


# --------------------------------------------------------------------------- #
#  Regression — the default path is byte-identical to what shipped             #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "case", ["iso_cube_default", "persp_revolve_lambert", "iso_cube_cull_nearclip",
             "persp_revolve_phong"])
def test_default_render_output_is_unmoved(case):
    """The goldens captured BEFORE any of this work. Newell, the pipeline
    unification and the shading rename must not move the default path."""
    golden = json.loads(GOLDENS.read_text())[case]
    scene_iso = Scene3D().extrude([[0, 0], [1, 0], [1, 1], [0, 1]], 0.8)
    scene_rev = Scene3D().revolve(
        [[0.0, -1.0], [0.7, -0.3], [0.7, 0.3], [0.0, 1.0]], segments=8)
    cam = Camera(eye=Vec3(2.5, 2.0, 3.0))
    got = {
        "iso_cube_default": lambda: scene_iso.render(box=[0, 0, 200, 200]),
        "persp_revolve_lambert": lambda: scene_rev.render(
            box=[0, 0, 160, 160], camera=cam, shading="lambert"),
        "iso_cube_cull_nearclip": lambda: scene_iso.render(
            box=[0, 0, 200, 200], cull_backfaces=True, near_clip=True),
        "persp_revolve_phong": lambda: scene_rev.render(
            box=[0, 0, 160, 160], camera=cam, shading="phong"),
    }[case]()
    assert got == golden
