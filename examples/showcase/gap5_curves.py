"""Gap 5 — exact conics, NURBS, curve x curve intersection, and fitting.

The headline is the error plot: a rational quadratic IS a circular arc, while
the kappa-cubic the SDK used to reach for only resembles one.
"""
from __future__ import annotations

import math

from frameforge_sdk import (
    Vec2,
    circular_arc,
    curve_curve_intersections,
    fit_cubic,
    nurbs_curve,
    quarter_circle_kappa,
)
from frameforge_sdk.geometry import CubicBezier

from ._common import ACCENT, INK, MUTED, caption, dot, finish, panel, start

TITLE = "The rational half of the curve family"
SUB = ("FoCG 5e ch. 15 covers Bezier, B-spline, RATIONAL forms, NURBS, Hermite, degree "
       "elevation and fitting. The SDK shipped the polynomial half — which is why it carries a "
       "`quarter_circle_kappa()` constant: no polynomial Bezier can be a circle. A rational "
       "quadratic can, exactly, for every t.")


def _poly(page, pts, colour, width=1.8, **extra):
    page.add({"type": "polyline", "fill": "none", "stroke": colour,
              "stroke_style": {"stroke_width": width}, "points": [[p[0], p[1]] for p in pts], **extra})


def build():
    b, page = start(TITLE, SUB, "Gap 5 · rational curves & NURBS")

    # --- panel 1: the radial-error plot ---------------------------------- #
    p1 = panel(page, box=[48, 132, 420, 250], label="Radial error against the true circle",
               note="Deviation from radius 1, magnified 150000x. Flat line = exact.")
    x, y, w, h = p1
    k = quarter_circle_kappa()
    approx = CubicBezier(Vec2(1, 0), Vec2(1, k), Vec2(k, 1), Vec2(0, 1))
    exact = circular_arc(radius=1.0, sweep_angle=90.0)
    mid = y + h * 0.62   # room for the cubic to bulge upward
    _poly(page, [(x, mid), (x + w, mid)], "#cbd5e1", 1)
    cubic_err, rational_err = [], []
    for i in range(81):
        t = i / 80
        px = x + w * t
        pa, pe = approx.point(t), exact.point(t)
        cubic_err.append((px, mid - (math.hypot(pa.x, pa.y) - 1.0) * 150000))
        rational_err.append((px, mid - (math.hypot(pe.x, pe.y) - 1.0) * 150000))
    _poly(page, cubic_err, ACCENT, 2, id="cubic-error")
    _poly(page, rational_err, INK, 2, id="rational-error")
    page.text([x, y + h - 26, w, 14], "kappa cubic — peaks at ~2.7e-4",
              style={"font_size": 9, "color": ACCENT})
    page.text([x, y + h - 12, w, 14], "rational quadratic — 0 to machine precision",
              style={"font_size": 9, "color": INK})

    # --- panel 2: a full circle as ONE rational curve --------------------- #
    p2 = panel(page, box=[492, 132, 200, 250], label="circular_arc(sweep=360)",
               note="One object, exact everywhere.")
    cx, cy = p2[0] + p2[2] / 2, p2[1] + p2[3] / 2
    r = min(p2[2], p2[3]) / 2 - 14
    circle = circular_arc(radius=r, sweep_angle=360.0, center=(cx, cy))
    _poly(page, [(p.x, p.y) for p in circle.sample(96)], INK, 2, id="exact-circle")

    # --- panel 3: NURBS --------------------------------------------------- #
    p3 = panel(page, box=[712, 132, 200, 250], label="nurbs_curve(degree=3)",
               note="Clamped: it interpolates its endpoints.")
    ctrl = [Vec2(p3[0] + 12, p3[1] + p3[3] - 20), Vec2(p3[0] + 50, p3[1] + 14),
            Vec2(p3[0] + 150, p3[1] + 14), Vec2(p3[0] + p3[2] - 12, p3[1] + p3[3] - 20)]
    _poly(page, [(p.x, p.y) for p in ctrl], "#cbd5e1", 1, id="control-net")
    _poly(page, [(p.x, p.y) for p in nurbs_curve(ctrl, degree=3).sample(64)], INK, 2, id="nurbs")

    # --- panel 4: curve x curve ------------------------------------------- #
    p4 = panel(page, box=[48, 396, 420, 168], label="curve_curve_intersections",
               note="geometry had line x curve and segment x curve — never curve x curve.")
    x4, y4, w4, h4 = p4
    a = CubicBezier(Vec2(x4 + 8, y4 + h4 - 16), Vec2(x4 + w4 * 0.3, y4 + 6),
                    Vec2(x4 + w4 * 0.7, y4 + h4 - 6), Vec2(x4 + w4 - 8, y4 + 16))
    c = CubicBezier(Vec2(x4 + 8, y4 + 20), Vec2(x4 + w4 * 0.35, y4 + h4 - 8),
                    Vec2(x4 + w4 * 0.65, y4 + 8), Vec2(x4 + w4 - 8, y4 + h4 - 20))
    _poly(page, [(a.point(i / 60).x, a.point(i / 60).y) for i in range(61)], INK, 2)
    _poly(page, [(c.point(i / 60).x, c.point(i / 60).y) for i in range(61)], "#0369a1", 2)
    hits = curve_curve_intersections(a, c)
    for hit in hits:
        dot(page, hit.x, hit.y, 4.0, ACCENT)

    # --- panel 5: fitting -------------------------------------------------- #
    p5 = panel(page, box=[492, 396, 420, 168], label="fit_cubic",
               note="Sampled points back into curves; a tighter tolerance uses more segments.")
    x5, y5, w5, h5 = p5
    samples = [Vec2(x5 + w5 * i / 60, y5 + h5 / 2 - math.sin(i / 60 * math.pi * 2) * (h5 / 3))
               for i in range(61)]
    for s in samples[::4]:
        dot(page, s.x, s.y, 2.0, MUTED)
    for seg in fit_cubic(samples, tolerance=1.5):
        _poly(page, [(seg.point(i / 20).x, seg.point(i / 20).y) for i in range(21)], INK, 2)

    caption(page, box=[48, 574, 864, 20],
            text=(f"{len(hits)} intersection(s) found; the fit used "
                  f"{len(fit_cubic(samples, tolerance=1.5))} segments at tolerance 1.5 and "
                  f"{len(fit_cubic(samples, tolerance=0.2))} at 0.2. Also new: `hermite`, "
                  "`elevate_degree`, `bezier_point`, `RationalBezier`, `nurbs_surface.cylinder`."))
    return b


def main() -> int:
    print(finish(build(), "gap5_curves"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
