"""Gap 5 — the curve family stopped short of the rational/NURBS half.

FoCG 5e ch. 15 ("Curves") covers Bezier, B-spline, *rational* forms, NURBS,
Hermite, degree elevation and fitting. The SDK shipped the polynomial half:
`CubicBezier`, `catmull_rom`, `bezier_patch`, `bspline_patch`, `arc_length`,
`surface_curvature`.

The practical consequence of stopping there is that NO conic is exact. The SDK
has a `quarter_circle_kappa()` constant precisely because circles were being
approximated by cubics, and `bspline_patch` being non-rational is why `sphere()`
must be a tessellation. A rational quadratic represents a circular arc EXACTLY;
that is the whole reason the rational form exists.
"""
from __future__ import annotations

import math

import pytest

from frameforge_sdk import (
    RationalBezier,
    circular_arc,
    curve_curve_intersections,
    elevate_degree,
    fit_cubic,
    hermite,
    nurbs_curve,
    nurbs_surface,
)
from frameforge_sdk.geometry import CubicBezier, Vec2


# --------------------------------------------------------------------------- #
#  Rational Bezier — exact conics                                              #
# --------------------------------------------------------------------------- #
def test_a_rational_quadratic_represents_a_circular_arc_exactly():
    """The defining property. Every sampled point is ON the unit circle, to
    machine precision — not to the ~1e-4 a cubic approximation manages."""
    arc = circular_arc(radius=1.0, start_angle=0.0, sweep_angle=90.0)
    assert isinstance(arc, RationalBezier)
    for i in range(21):
        p = arc.point(i / 20)
        assert math.hypot(p.x, p.y) == pytest.approx(1.0, abs=1e-12)


def test_the_cubic_approximation_it_replaces_is_measurably_worse():
    """Evidence that the rational form is not ceremony: the kappa-cubic quarter
    circle the SDK used deviates from the true circle, the rational one does
    not."""
    from frameforge_sdk import quarter_circle_kappa

    k = quarter_circle_kappa()
    approx = CubicBezier(Vec2(1, 0), Vec2(1, k), Vec2(k, 1), Vec2(0, 1))
    worst = max(abs(math.hypot(*_xy(approx.point(i / 40))) - 1.0) for i in range(41))
    assert worst > 1e-6, "the polynomial approximation should carry real error"

    exact = circular_arc(radius=1.0, start_angle=0.0, sweep_angle=90.0)
    worst_exact = max(abs(math.hypot(*_xy(exact.point(i / 40))) - 1.0) for i in range(41))
    assert worst_exact < 1e-12


def _xy(p):
    return (p.x, p.y)


def test_a_full_circle_is_representable():
    circle = circular_arc(radius=2.0, start_angle=0.0, sweep_angle=360.0)
    for i in range(37):
        p = circle.point(i / 36)
        assert math.hypot(p.x, p.y) == pytest.approx(2.0, abs=1e-10)


def test_unit_weights_reduce_a_rational_bezier_to_a_polynomial_one():
    """w == 1 everywhere is the classical Bezier — the generalisation must
    contain the thing it generalises."""
    pts = [Vec2(0, 0), Vec2(1, 2), Vec2(3, 2), Vec2(4, 0)]
    rational = RationalBezier(pts, [1.0, 1.0, 1.0, 1.0])
    classical = CubicBezier(*pts)
    for i in range(11):
        t = i / 10
        assert rational.point(t).x == pytest.approx(classical.point(t).x, abs=1e-12)
        assert rational.point(t).y == pytest.approx(classical.point(t).y, abs=1e-12)


def test_negative_weight_is_rejected():
    with pytest.raises(ValueError, match="weight"):
        RationalBezier([Vec2(0, 0), Vec2(1, 1)], [1.0, -1.0])


def test_weight_count_must_match_control_points():
    with pytest.raises(ValueError, match="weight"):
        RationalBezier([Vec2(0, 0), Vec2(1, 1)], [1.0])


# --------------------------------------------------------------------------- #
#  NURBS                                                                       #
# --------------------------------------------------------------------------- #
def test_nurbs_curve_interpolates_its_clamped_endpoints():
    pts = [Vec2(0, 0), Vec2(1, 3), Vec2(3, 3), Vec2(4, 0)]
    curve = nurbs_curve(pts, degree=3)
    assert curve.point(0.0).x == pytest.approx(0.0)
    assert curve.point(0.0).y == pytest.approx(0.0)
    assert curve.point(1.0).x == pytest.approx(4.0)
    assert curve.point(1.0).y == pytest.approx(0.0)


def test_a_nurbs_surface_can_be_an_exact_cylinder():
    """The rational half is what lets a patch BE a quadric instead of resembling
    one. Every sample sits on the cylinder of radius 1."""
    surf = nurbs_surface.cylinder(radius=1.0, height=2.0)
    for i in range(9):
        for j in range(5):
            p = surf.point(i / 8, j / 4)
            assert math.hypot(p.x, p.z) == pytest.approx(1.0, abs=1e-10)
            assert -1e-9 <= p.y <= 2.0 + 1e-9


def test_nurbs_degree_must_fit_the_control_net():
    with pytest.raises(ValueError, match="degree"):
        nurbs_curve([Vec2(0, 0), Vec2(1, 1)], degree=5)


# --------------------------------------------------------------------------- #
#  Hermite + degree elevation                                                  #
# --------------------------------------------------------------------------- #
def test_hermite_honours_its_endpoint_tangents():
    curve = hermite(Vec2(0, 0), Vec2(4, 0), tangent0=Vec2(0, 6), tangent1=Vec2(0, -6))
    assert isinstance(curve, CubicBezier)
    assert curve.point(0.0).y == pytest.approx(0.0)
    # Leaving p0 straight up means the curve rises before it turns.
    assert curve.point(0.15).y > 0.3


def test_degree_elevation_preserves_the_curve():
    """Elevation changes the representation, never the shape."""
    cubic = CubicBezier(Vec2(0, 0), Vec2(1, 2), Vec2(3, 2), Vec2(4, 0))
    quartic = elevate_degree([cubic.p0, cubic.p1, cubic.p2, cubic.p3])
    assert len(quartic) == 5
    from frameforge_sdk import bezier_point

    for i in range(11):
        t = i / 10
        assert bezier_point(quartic, t).x == pytest.approx(cubic.point(t).x, abs=1e-12)
        assert bezier_point(quartic, t).y == pytest.approx(cubic.point(t).y, abs=1e-12)


# --------------------------------------------------------------------------- #
#  Curve x curve intersection — the missing pair                               #
# --------------------------------------------------------------------------- #
def test_two_crossing_cubics_intersect_once():
    """`geometry` had line x curve and segment x curve, but never curve x curve."""
    a = CubicBezier(Vec2(0, 0), Vec2(1, 3), Vec2(3, 3), Vec2(4, 0))
    b = CubicBezier(Vec2(2, -2), Vec2(2, 1), Vec2(2, 3), Vec2(2, 4))
    hits = curve_curve_intersections(a, b)
    assert len(hits) == 1
    assert hits[0].x == pytest.approx(2.0, abs=1e-6)


def test_disjoint_curves_do_not_intersect():
    a = CubicBezier(Vec2(0, 0), Vec2(1, 1), Vec2(2, 1), Vec2(3, 0))
    b = CubicBezier(Vec2(0, 10), Vec2(1, 11), Vec2(2, 11), Vec2(3, 10))
    assert curve_curve_intersections(a, b) == []


def test_intersections_are_deduplicated():
    """Subdivision must not report the same crossing from two adjacent cells."""
    a = CubicBezier(Vec2(0, 0), Vec2(2, 4), Vec2(4, -4), Vec2(6, 0))
    b = CubicBezier(Vec2(0, 0), Vec2(2, -4), Vec2(4, 4), Vec2(6, 0))
    hits = curve_curve_intersections(a, b)
    for i, p in enumerate(hits):
        for q in hits[i + 1:]:
            assert math.hypot(p.x - q.x, p.y - q.y) > 1e-6


# --------------------------------------------------------------------------- #
#  Fitting                                                                     #
# --------------------------------------------------------------------------- #
def test_fit_cubic_passes_through_the_sampled_points():
    pts = [Vec2(x, math.sin(x)) for x in [i * 0.3 for i in range(12)]]
    curves = fit_cubic(pts, tolerance=0.02)
    assert curves, "fitting must produce at least one segment"
    assert curves[0].p0.x == pytest.approx(pts[0].x, abs=1e-9)
    assert curves[-1].p3.x == pytest.approx(pts[-1].x, abs=1e-9)


def test_a_tighter_tolerance_uses_more_segments():
    pts = [Vec2(x, math.sin(x)) for x in [i * 0.2 for i in range(30)]]
    assert len(fit_cubic(pts, tolerance=0.001)) >= len(fit_cubic(pts, tolerance=0.2))


def test_fit_cubic_needs_at_least_two_points():
    with pytest.raises(ValueError, match="two"):
        fit_cubic([Vec2(0, 0)], tolerance=0.1)
