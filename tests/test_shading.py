"""Gap 2 — `shading="gouraud"` must actually be Gouraud shading.

The corpus is unambiguous about what the name means. *Computer Graphics Lecture
Notes*: "Gouraud shading computes a different value of c for each pixel."
Harrington, *Computer Graphics: A Programming Approach* 2e: "shading changes
linearly along edges and between edges, yielding a smoother, more natural
appearance."

What the SDK shipped accumulated per-vertex normals and then *averaged the
per-vertex intensities back down to one scalar per face*, which flat-filled the
polygon. That is flat shading with a smoothed normal — a strictly different
algorithm wearing Gouraud's name.

The fix keeps the old behaviour (it is useful, and cheap) under the honest name
`"smooth"`, and makes `"gouraud"` interpolate: a per-face linear gradient fitted
to the per-vertex intensities. For a triangle that fit is EXACT — three samples
determine the plane — which is precisely Gouraud's linear interpolation.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from frameforge_sdk import Camera, DocumentBuilder, Scene3D, Vec2, Vec3, validate_document

GOLDENS = Path(__file__).parent / "goldens" / "scene3d_baseline.json"


def _revolve() -> Scene3D:
    return Scene3D().revolve([[0.0, -1.0], [0.7, -0.3], [0.7, 0.3], [0.0, 1.0]], segments=8)


def _cam() -> Camera:
    return Camera(eye=Vec3(2.5, 2.0, 3.0))


def _fills(group) -> list:
    return [c.get("fill") for c in group["children"]]


# --------------------------------------------------------------------------- #
#  Gouraud interpolates                                                        #
# --------------------------------------------------------------------------- #
def test_gouraud_emits_an_interpolating_gradient_not_a_flat_fill():
    group = _revolve().render(box=[0, 0, 160, 160], camera=_cam(), shading="gouraud")
    grads = [f for f in _fills(group) if isinstance(f, dict)]
    assert grads, "Gouraud must interpolate across the face, not flat-fill it"
    for gradient in grads:
        assert gradient["kind"] == "linear"
        assert len(gradient["stops"]) >= 2


def test_the_gouraud_gradient_carries_an_explicit_geometry_line():
    """The gradient must be placed by geometry (the intensity gradient
    direction), not left to a default angle."""
    group = _revolve().render(box=[0, 0, 160, 160], camera=_cam(), shading="gouraud")
    for gradient in [f for f in _fills(group) if isinstance(f, dict)]:
        assert "line" in gradient, "the gradient line is the interpolation axis"
        (x0, y0), (x1, y1) = gradient["line"]
        assert (x0, y0) != (x1, y1), "a degenerate gradient line interpolates nothing"


def test_gouraud_stops_are_exact_on_a_triangle():
    """Three samples determine the intensity plane, so on a TRIANGLE the emitted
    stops are precisely the shaded colours at the minimum and maximum vertex
    intensity — no fitting error to hide behind."""
    from frameforge_sdk.draw import _shade_color, face_vertex_intensities

    # A lone triangle is useless here: its three vertices belong to no other
    # face, so they all inherit the same face normal and the face is uniformly
    # lit. A pyramid gives the apex a normal averaged over four faces and each
    # base corner a normal averaged over two, so intensity really does vary
    # across every triangle.
    apex = Vec3(0.0, 0.0, 1.2)
    base = [Vec3(-1, -1, 0), Vec3(1, -1, 0), Vec3(1, 1, 0), Vec3(-1, 1, 0)]
    scene = Scene3D().mesh([apex, *base],
                           [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]])
    group = scene.render(box=[0, 0, 160, 160], shading="gouraud", depth_sort="none")
    per_face = face_vertex_intensities(scene.faces)
    index = next(i for i, ints in enumerate(per_face) if max(ints) - min(ints) > 1e-6)
    intensities = per_face[index]

    fill = group["children"][index]["fill"]
    assert isinstance(fill, dict), "a triangle with varying vertex normals interpolates"
    colours = {s["color"] for s in fill["stops"]}
    assert _shade_color("#ddd", min(intensities)) in colours
    assert _shade_color("#ddd", max(intensities)) in colours


def test_the_gradient_axis_spans_the_whole_face():
    """SVG PADS a linear gradient beyond its line, so an axis that merely joins
    the darkest vertex to the brightest leaves everything past those two points
    clamped to a single colour — the face reads as flat again.

    The axis must therefore cover the face's full extent along the intensity
    gradient: every vertex must project INSIDE the line, not beyond it.
    """
    from frameforge_sdk.draw import face_vertex_intensities, gouraud_gradient

    scene = _revolve()
    group = scene.render(box=[0, 0, 160, 160], camera=_cam(), shading="gouraud",
                         depth_sort="none")
    per_face = face_vertex_intensities(
        scene.faces, light=Vec3(-0.35, -0.65, 0.8), ambient=0.38, diffuse=0.62)

    checked = 0
    for child, intensities in zip(group["children"], per_face, strict=True):
        if not isinstance(child.get("fill"), dict):
            continue
        pts = [Vec2(x, y) for x, y in child["points"]]
        axis = gouraud_gradient(pts, intensities)
        assert axis is not None
        (p0, p1), _lo, _hi = axis
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length2 = dx * dx + dy * dy
        assert length2 > 1e-12
        for p in pts:
            t = ((p.x - p0[0]) * dx + (p.y - p0[1]) * dy) / length2
            assert -1e-6 <= t <= 1 + 1e-6, "a vertex fell outside the gradient axis"
        checked += 1
    assert checked, "the revolve must produce interpolated faces"


def test_a_uniformly_lit_face_stays_a_flat_fill():
    """No gradient where there is nothing to interpolate — a flat quad facing the
    light has one intensity at every vertex."""
    flat_quad = [Vec3(-1, -1, 0), Vec3(1, -1, 0), Vec3(1, 1, 0), Vec3(-1, 1, 0)]
    group = (Scene3D().mesh(flat_quad, [[0, 1, 2, 3]])
             .render(box=[0, 0, 100, 100], shading="gouraud"))
    assert isinstance(group["children"][0]["fill"], str)


def test_gouraud_on_a_triangle_is_exact():
    """Three samples determine a plane, so the linear fit has zero residual —
    the defining property of Gouraud interpolation on a triangle."""
    from frameforge_sdk.draw import gouraud_fit_residual

    tri = [Vec3(0, 0, 0), Vec3(2, 0, 0.6), Vec3(1, 2, -0.4)]
    assert gouraud_fit_residual(tri, light=Vec3(-0.35, -0.65, 0.8),
                                ambient=0.38, diffuse=0.62) == pytest.approx(0.0, abs=1e-9)


# --------------------------------------------------------------------------- #
#  Honest names for what was already there                                     #
# --------------------------------------------------------------------------- #
def test_smooth_reproduces_the_legacy_gouraud_output_exactly():
    """The old behaviour is preserved, under the name that describes it."""
    legacy = json.loads(GOLDENS.read_text())["persp_revolve_gouraud_LEGACY"]
    got = _revolve().render(box=[0, 0, 160, 160], camera=_cam(), shading="smooth")
    assert got == legacy


def test_flat_is_the_canonical_name_for_lambert():
    scene, cam, box = _revolve(), _cam(), [0, 0, 160, 160]
    assert (scene.render(box=box, camera=cam, shading="flat")
            == scene.render(box=box, camera=cam, shading="lambert"))


def test_phong_remains_per_face_and_says_so():
    """Blinn-Phong evaluated once per face is still flat shading. Keeping it is
    fine; misdescribing it is not."""
    group = _revolve().render(box=[0, 0, 160, 160], camera=_cam(), shading="phong")
    assert all(isinstance(f, str) for f in _fills(group))
    assert "per-face" in Scene3D.render.__doc__


def test_unknown_shading_mode_still_raises():
    with pytest.raises(ValueError, match="shading"):
        _revolve().render(box=[0, 0, 10, 10], shading="ray-traced")


@pytest.mark.parametrize("mode", ["none", "flat", "lambert", "smooth", "gouraud", "phong"])
def test_every_mode_produces_a_document_that_validates(mode):
    """A gradient Paint on a polyline fill must satisfy the contract.

    (`validate_static_rules` is the engine's; `validate_document` is the
    contract's and is what this package can assert standalone.)
    """
    group = _revolve().render(box=[0, 0, 160, 160], camera=_cam(), shading=mode, id="scene")
    b = DocumentBuilder(title="shading", profile="diagram")
    page = b.page("p1", canvas={"size": [200, 200], "units": "px"})
    page.add(group)
    validate_document(b.build())  # raises if the contract rejects it
