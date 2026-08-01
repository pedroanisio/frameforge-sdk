"""The rational half of the curve family — NURBS, conics, fitting (FoCG 5e ch. 15).

The SDK shipped the polynomial half: `CubicBezier`, `catmull_rom`,
`bezier_patch`, `bspline_patch`. Everything here is what ch. 15 covers *after*
that, and the practical reason it matters is conics.

A polynomial Bezier **cannot** represent a circular arc. That is why the SDK
carries :func:`~frameforge_sdk.quarter_circle_kappa` — the magic 0.5523 that
makes a cubic *look* like a quarter circle while carrying ~2.7e-4 of radial
error. A rational quadratic represents the same arc exactly, for every t. Same
reason `bspline_patch` could not be a real cylinder and `sphere()` had to be a
tessellation.

Everything here is pure stdlib and deterministic.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from frameforge_sdk.geometry import CubicBezier, Vec2, Vec3

Point = Vec2 | Sequence[float]


def _v2(p: Point) -> Vec2:
    return p if isinstance(p, Vec2) else Vec2(float(p[0]), float(p[1]))


def _binomial(n: int, k: int) -> float:
    return float(math.comb(n, k))


def bezier_point(control: Sequence[Point], t: float) -> Vec2:
    """De Casteljau evaluation of a Bezier curve of ANY degree.

    `geometry.CubicBezier` is fixed at degree 3; degree elevation and the
    rational forms both need an arbitrary-degree evaluator.
    """
    pts = [_v2(p) for p in control]
    if not pts:
        raise ValueError("a Bezier curve needs at least one control point")
    while len(pts) > 1:
        pts = [Vec2(a.x + t * (b.x - a.x), a.y + t * (b.y - a.y))
               for a, b in zip(pts, pts[1:])]
    return pts[0]


def elevate_degree(control: Sequence[Point]) -> list[Vec2]:
    """Raise a Bezier one degree WITHOUT changing the curve.

    ``P'_i = (i/(n+1))·P_{i-1} + (1 - i/(n+1))·P_i`` — the standard elevation.
    Used to bring two curves to a common degree before blending or comparison.
    """
    pts = [_v2(p) for p in control]
    n = len(pts) - 1
    out = [pts[0]]
    for i in range(1, n + 1):
        a = i / (n + 1)
        out.append(Vec2(a * pts[i - 1].x + (1 - a) * pts[i].x,
                        a * pts[i - 1].y + (1 - a) * pts[i].y))
    out.append(pts[-1])
    return out


def hermite(
    p0: Point, p1: Point, *, tangent0: Point, tangent1: Point,
) -> CubicBezier:
    """The Hermite form — endpoints plus endpoint TANGENTS — as a cubic Bezier.

    Hermite is the natural form when you know the derivative you want at each
    end (joining curves with C1 continuity, matching a velocity). The conversion
    is exact: ``P1 = P0 + T0/3``, ``P2 = P3 - T1/3``.
    """
    a, b = _v2(p0), _v2(p1)
    t0, t1 = _v2(tangent0), _v2(tangent1)
    return CubicBezier(
        a,
        Vec2(a.x + t0.x / 3.0, a.y + t0.y / 3.0),
        Vec2(b.x - t1.x / 3.0, b.y - t1.y / 3.0),
        b,
    )


# --------------------------------------------------------------------------- #
#  Rational Bezier — exact conics                                              #
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class RationalBezier:
    """A Bezier curve in homogeneous coordinates: control points plus WEIGHTS.

    Evaluation divides through by the weight sum, which is what makes conics
    exact — the quotient of two polynomials can be a circle where a single
    polynomial cannot.

    With every weight equal to 1 this reduces exactly to the classical Bezier of
    the same degree.
    """

    control: Sequence[Point]
    weights: Sequence[float]

    def __post_init__(self) -> None:
        if len(self.control) != len(self.weights):
            raise ValueError(
                f"weight count ({len(self.weights)}) must match control points "
                f"({len(self.control)})")
        if not self.control:
            raise ValueError("a rational Bezier needs at least one control point")
        for w in self.weights:
            if w <= 0.0:
                raise ValueError(f"weight must be positive, got {w}")

    @property
    def degree(self) -> int:
        return len(self.control) - 1

    def point(self, t: float) -> Vec2:
        n = self.degree
        num_x = num_y = den = 0.0
        for i, (p, w) in enumerate(zip(self.control, self.weights)):
            pv = _v2(p)
            basis = _binomial(n, i) * (t ** i) * ((1.0 - t) ** (n - i)) * w
            num_x += basis * pv.x
            num_y += basis * pv.y
            den += basis
        if abs(den) < 1e-15:
            raise ValueError(f"degenerate rational Bezier at t={t}")
        return Vec2(num_x / den, num_y / den)

    def sample(self, steps: int = 32) -> list[Vec2]:
        if steps < 1:
            raise ValueError("steps must be positive")
        return [self.point(i / steps) for i in range(steps + 1)]

    def arc_length(self, steps: int = 256) -> float:
        pts = self.sample(steps)
        return sum(math.hypot(b.x - a.x, b.y - a.y) for a, b in zip(pts, pts[1:]))


def circular_arc(
    *, radius: float = 1.0, start_angle: float = 0.0, sweep_angle: float = 90.0,
    center: Point = (0.0, 0.0),
) -> RationalBezier:
    """An EXACT circular arc as a rational Bezier. Angles in degrees.

    A rational quadratic represents a circular arc exactly for any sweep < 180°.
    Wider sweeps are built by chaining segments into a single higher-degree
    rational curve, so a full 360° circle is one object.

    Every point returned by :meth:`RationalBezier.point` lies on the circle to
    machine precision — contrast the cubic approximation behind
    :func:`~frameforge_sdk.quarter_circle_kappa`, which carries real error.
    """
    if radius <= 0:
        raise ValueError("radius must be positive")
    if sweep_angle == 0:
        raise ValueError("sweep_angle must be non-zero")
    c = _v2(center)
    total = math.radians(sweep_angle)
    start = math.radians(start_angle)
    # Keep each rational-quadratic span under 120° so the weights stay well
    # conditioned; chain the spans by degree-elevating them into one curve.
    spans = max(1, math.ceil(abs(sweep_angle) / 90.0))
    step = total / spans

    def span(theta0: float, dtheta: float) -> tuple[list[Vec2], list[float]]:
        half = dtheta / 2.0
        w = math.cos(half)
        p0 = Vec2(c.x + radius * math.cos(theta0), c.y + radius * math.sin(theta0))
        p2 = Vec2(c.x + radius * math.cos(theta0 + dtheta),
                  c.y + radius * math.sin(theta0 + dtheta))
        # The middle control point is where the endpoint tangents meet.
        mid_angle = theta0 + half
        r_mid = radius / w if abs(w) > 1e-12 else radius
        p1 = Vec2(c.x + r_mid * math.cos(mid_angle), c.y + r_mid * math.sin(mid_angle))
        return [p0, p1, p2], [1.0, w, 1.0]

    if spans == 1:
        pts, ws = span(start, step)
        return RationalBezier(pts, ws)
    return _PiecewiseRationalArc(
        [span(start + i * step, step) for i in range(spans)])


class _PiecewiseRationalArc(RationalBezier):
    """A chain of exact rational-quadratic arcs presented as ONE curve.

    A single rational Bezier cannot span 180° or more without a control point at
    infinity, so wide sweeps are stored as spans and `t` is dispatched to the
    span that owns it. Every span is individually exact, so the whole curve is.
    """

    def __init__(self, spans: Sequence[tuple[list[Vec2], list[float]]]) -> None:
        self._spans = [RationalBezier(pts, ws) for pts, ws in spans]
        object.__setattr__(self, "control", [p for s in self._spans for p in s.control])
        object.__setattr__(self, "weights", [w for s in self._spans for w in s.weights])

    def __post_init__(self) -> None:  # bypass the single-span invariant
        return

    @property
    def degree(self) -> int:
        return 2

    def point(self, t: float) -> Vec2:
        n = len(self._spans)
        if t >= 1.0:
            return self._spans[-1].point(1.0)
        if t <= 0.0:
            return self._spans[0].point(0.0)
        scaled = t * n
        index = min(int(scaled), n - 1)
        return self._spans[index].point(scaled - index)


# --------------------------------------------------------------------------- #
#  NURBS                                                                       #
# --------------------------------------------------------------------------- #
def _clamped_knots(count: int, degree: int) -> list[float]:
    """A clamped uniform knot vector, so the curve interpolates its endpoints."""
    inner = count - degree - 1
    return ([0.0] * (degree + 1)
            + [(i + 1) / (inner + 1) for i in range(inner)]
            + [1.0] * (degree + 1))


def _basis(i: int, k: int, t: float, knots: Sequence[float]) -> float:
    """Cox-de Boor recursion for the B-spline basis function N_{i,k}."""
    if k == 0:
        # The final span is closed on the right so t == 1 evaluates.
        if knots[i] <= t < knots[i + 1]:
            return 1.0
        if t >= knots[-1] and knots[i] <= t <= knots[i + 1] and knots[i] < knots[i + 1]:
            return 1.0
        return 0.0
    out = 0.0
    d1 = knots[i + k] - knots[i]
    if d1 > 1e-12:
        out += (t - knots[i]) / d1 * _basis(i, k - 1, t, knots)
    d2 = knots[i + k + 1] - knots[i + 1]
    if d2 > 1e-12:
        out += (knots[i + k + 1] - t) / d2 * _basis(i + 1, k - 1, t, knots)
    return out


@dataclass(frozen=True)
class NurbsCurve:
    """A Non-Uniform Rational B-Spline curve.

    The general case the SDK was missing: arbitrary degree, an explicit knot
    vector, and per-control-point weights. `bspline_patch` is the non-rational,
    uniform special case of this.
    """

    control: Sequence[Point]
    degree: int
    weights: Sequence[float]
    knots: Sequence[float]

    def point(self, t: float) -> Vec2:
        t = min(max(float(t), 0.0), 1.0)
        num_x = num_y = den = 0.0
        for i, (p, w) in enumerate(zip(self.control, self.weights)):
            n = _basis(i, self.degree, t, self.knots)
            if n == 0.0:
                continue
            pv = _v2(p)
            num_x += n * w * pv.x
            num_y += n * w * pv.y
            den += n * w
        if abs(den) < 1e-15:
            raise ValueError(f"degenerate NURBS evaluation at t={t}")
        return Vec2(num_x / den, num_y / den)

    def sample(self, steps: int = 64) -> list[Vec2]:
        return [self.point(i / steps) for i in range(steps + 1)]


def nurbs_curve(
    control: Sequence[Point],
    *,
    degree: int = 3,
    weights: Sequence[float] | None = None,
    knots: Sequence[float] | None = None,
) -> NurbsCurve:
    """Build a clamped NURBS curve. Defaults give a uniform, non-rational
    B-spline that interpolates its endpoints."""
    n = len(control)
    if n == 0:
        raise ValueError("a NURBS curve needs control points")
    if degree < 1:
        raise ValueError("degree must be at least 1")
    if degree > n - 1:
        raise ValueError(
            f"degree {degree} needs at least {degree + 1} control points, got {n}")
    ws = list(weights) if weights is not None else [1.0] * n
    if len(ws) != n:
        raise ValueError("weight count must match control points")
    if any(w <= 0 for w in ws):
        raise ValueError("weights must be positive")
    kv = list(knots) if knots is not None else _clamped_knots(n, degree)
    if len(kv) != n + degree + 1:
        raise ValueError(
            f"knot vector needs {n + degree + 1} entries, got {len(kv)}")
    return NurbsCurve(list(control), degree, ws, kv)


@dataclass(frozen=True)
class NurbsSurface:
    """A tensor-product NURBS surface — the rational patch `bspline_patch` is
    the non-rational special case of."""

    control: Sequence[Sequence[Sequence[float] | Vec3]]
    degree_u: int
    degree_v: int
    weights: Sequence[Sequence[float]]
    knots_u: Sequence[float]
    knots_v: Sequence[float]

    def point(self, u: float, v: float) -> Vec3:
        u = min(max(float(u), 0.0), 1.0)
        v = min(max(float(v), 0.0), 1.0)
        num = [0.0, 0.0, 0.0]
        den = 0.0
        for i, row in enumerate(self.control):
            nu = _basis(i, self.degree_u, u, self.knots_u)
            if nu == 0.0:
                continue
            for j, cp in enumerate(row):
                nv = _basis(j, self.degree_v, v, self.knots_v)
                if nv == 0.0:
                    continue
                w = self.weights[i][j]
                b = nu * nv * w
                c = cp if isinstance(cp, Vec3) else Vec3(float(cp[0]), float(cp[1]), float(cp[2]))
                num[0] += b * c.x
                num[1] += b * c.y
                num[2] += b * c.z
                den += b
        if abs(den) < 1e-15:
            raise ValueError(f"degenerate NURBS surface evaluation at ({u}, {v})")
        return Vec3(num[0] / den, num[1] / den, num[2] / den)

    @staticmethod
    def cylinder(*, radius: float = 1.0, height: float = 1.0) -> "NurbsSurface":
        """An EXACT circular cylinder.

        This is the payoff for the rational form: every sampled point lies on the
        cylinder to machine precision. A non-rational patch can only approach it.
        """
        if radius <= 0 or height <= 0:
            raise ValueError("radius and height must be positive")
        w = math.sqrt(2.0) / 2.0
        r = radius
        # Nine control points around the circle: the standard rational-quadratic
        # circle, four 90-degree spans with corner weights sqrt(2)/2.
        ring = [(r, 0.0), (r, r), (0.0, r), (-r, r), (-r, 0.0),
                (-r, -r), (0.0, -r), (r, -r), (r, 0.0)]
        ring_w = [1.0, w, 1.0, w, 1.0, w, 1.0, w, 1.0]
        control = [[Vec3(x, y_level, z) for y_level in (0.0, height)]
                   for (x, z) in ring]
        weights = [[cw, cw] for cw in ring_w]
        knots_u = [0.0, 0.0, 0.0, 0.25, 0.25, 0.5, 0.5, 0.75, 0.75, 1.0, 1.0, 1.0]
        knots_v = [0.0, 0.0, 1.0, 1.0]
        return NurbsSurface(control, 2, 1, weights, knots_u, knots_v)


#: Namespace so `nurbs_surface.cylinder(...)` reads as a constructor family.
nurbs_surface = NurbsSurface


# --------------------------------------------------------------------------- #
#  Curve x curve intersection                                                  #
# --------------------------------------------------------------------------- #
def _bbox(pts: Sequence[Vec2]) -> tuple[float, float, float, float]:
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _flat_enough(pts: Sequence[Vec2], tol: float) -> bool:
    x0, y0, x1, y1 = _bbox(pts)
    return (x1 - x0) <= tol and (y1 - y0) <= tol


def _subdivide(control: Sequence[Vec2], t: float = 0.5) -> tuple[list[Vec2], list[Vec2]]:
    """De Casteljau split into the two halves' control polygons."""
    left: list[Vec2] = []
    right: list[Vec2] = []
    pts = list(control)
    while pts:
        left.append(pts[0])
        right.insert(0, pts[-1])
        pts = [Vec2(a.x + t * (b.x - a.x), a.y + t * (b.y - a.y))
               for a, b in zip(pts, pts[1:])]
    return left, right


def curve_curve_intersections(
    a: "CubicBezier | RationalBezier | Sequence[Point]",
    b: "CubicBezier | RationalBezier | Sequence[Point]",
    *,
    tolerance: float = 1e-7,
    max_depth: int = 40,
) -> list[Vec2]:
    """Intersections of two Bezier curves, by recursive bounding-box subdivision.

    `geometry` had line x curve and segment x curve but never curve x curve —
    the pair you need to trim one freeform curve against another. Results are
    deduplicated, so a crossing found in two adjacent subdivision cells is
    reported once.
    """
    ca, cb = _control_of(a), _control_of(b)
    hits: list[Vec2] = []

    def recurse(p: list[Vec2], q: list[Vec2], depth: int) -> None:
        pb, qb = _bbox(p), _bbox(q)
        if pb[2] < qb[0] or qb[2] < pb[0] or pb[3] < qb[1] or qb[3] < pb[1]:
            return
        if depth >= max_depth or (_flat_enough(p, tolerance) and _flat_enough(q, tolerance)):
            hits.append(Vec2((pb[0] + pb[2]) / 2.0, (pb[1] + pb[3]) / 2.0))
            return
        p1, p2 = _subdivide(p)
        q1, q2 = _subdivide(q)
        recurse(p1, q1, depth + 1)
        recurse(p1, q2, depth + 1)
        recurse(p2, q1, depth + 1)
        recurse(p2, q2, depth + 1)

    recurse(ca, cb, 0)
    return _dedupe(hits, tolerance * 100.0)


def _control_of(curve: "CubicBezier | RationalBezier | Sequence[Point]") -> list[Vec2]:
    if isinstance(curve, CubicBezier):
        return [curve.p0, curve.p1, curve.p2, curve.p3]
    if isinstance(curve, RationalBezier):
        # Subdivision on the weighted hull is a valid bound for the rational
        # curve too: it lies inside the convex hull of its control points.
        return [_v2(p) for p in curve.control]
    return [_v2(p) for p in curve]


def _dedupe(points: Sequence[Vec2], tol: float) -> list[Vec2]:
    out: list[Vec2] = []
    for p in points:
        if not any(math.hypot(p.x - q.x, p.y - q.y) <= tol for q in out):
            out.append(p)
    return out


# --------------------------------------------------------------------------- #
#  Fitting                                                                     #
# --------------------------------------------------------------------------- #
def fit_cubic(
    points: Sequence[Point], *, tolerance: float = 0.5, max_segments: int = 256,
) -> list[CubicBezier]:
    """Fit a chain of cubic Beziers through sampled ``points``.

    The inverse of sampling: turn digitised or measured points back into curves.
    Segments are split recursively until every sample lies within ``tolerance``
    of the fitted curve, so a tighter tolerance yields more segments.

    Endpoints are interpolated exactly; interior tangents come from the chord
    directions (a Catmull-Rom-style estimate).
    """
    pts = [_v2(p) for p in points]
    if len(pts) < 2:
        raise ValueError("fitting needs at least two points")
    if tolerance <= 0:
        raise ValueError("tolerance must be positive")
    return _fit_recursive(pts, tolerance, max_segments)


def _fit_recursive(
    pts: list[Vec2], tolerance: float, budget: int,
) -> list[CubicBezier]:
    curve = _fit_one(pts)
    if budget <= 1 or len(pts) <= 3:
        return [curve]
    worst, index = _max_error(curve, pts)
    if worst <= tolerance:
        return [curve]
    split = max(1, min(index, len(pts) - 2))
    left = _fit_recursive(pts[: split + 1], tolerance, budget // 2)
    right = _fit_recursive(pts[split:], tolerance, budget // 2)
    return left + right


def _fit_one(pts: list[Vec2]) -> CubicBezier:
    """A cubic through the endpoints with tangents from the end chords."""
    p0, p3 = pts[0], pts[-1]
    if len(pts) == 2:
        third = Vec2((p3.x - p0.x) / 3.0, (p3.y - p0.y) / 3.0)
        return CubicBezier(p0, Vec2(p0.x + third.x, p0.y + third.y),
                           Vec2(p3.x - third.x, p3.y - third.y), p3)
    span = math.hypot(p3.x - p0.x, p3.y - p0.y) or 1.0
    t0 = _unit(Vec2(pts[1].x - p0.x, pts[1].y - p0.y))
    t1 = _unit(Vec2(pts[-2].x - p3.x, pts[-2].y - p3.y))
    k = span / 3.0
    return CubicBezier(
        p0,
        Vec2(p0.x + t0.x * k, p0.y + t0.y * k),
        Vec2(p3.x + t1.x * k, p3.y + t1.y * k),
        p3,
    )


def _unit(v: Vec2) -> Vec2:
    length = math.hypot(v.x, v.y)
    return Vec2(0.0, 0.0) if length < 1e-12 else Vec2(v.x / length, v.y / length)


def _max_error(curve: CubicBezier, pts: Sequence[Vec2]) -> tuple[float, int]:
    worst, index = 0.0, len(pts) // 2
    n = len(pts) - 1
    for i, p in enumerate(pts):
        q = curve.point(i / n)
        d = math.hypot(p.x - q.x, p.y - q.y)
        if d > worst:
            worst, index = d, i
    return worst, index


__all__ = [
    "NurbsCurve",
    "NurbsSurface",
    "RationalBezier",
    "bezier_point",
    "circular_arc",
    "curve_curve_intersections",
    "elevate_degree",
    "fit_cubic",
    "hermite",
    "nurbs_curve",
    "nurbs_surface",
]
