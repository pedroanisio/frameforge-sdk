"""Gap 1 — one viewing pipeline, and a near-plane clip that keeps the geometry.

The page draws the SAME world-space chain twice. On the left, the pre-v1.1
behaviour: vertices at or behind the near plane were dropped, so the survivors
were joined by a chord the author never drew. On the right, the segment is cut
AT the plane, which is what Sutherland-Hodgman clipping is for.
"""
from __future__ import annotations

from frameforge_sdk import Camera, Vec3, ViewingPipeline

from ._common import ACCENT, INK, caption, finish, panel, start

TITLE = "One viewing pipeline"
SUB = ("`geometry.ViewingPipeline` was exported, untested, and weaker than the pipeline "
       "hand-rolled inside `Scene3D.render` — it dropped vertices behind the near plane "
       "instead of clipping the segments that crossed it. Now there is one implementation, "
       "with every stage on it, and `Scene3D` composes it.")

# A zig-zag that repeatedly crosses the near plane of a camera at the origin.
CHAIN = [Vec3(-2.0, -1.5, -6.0), Vec3(-1.0, 1.5, 4.0), Vec3(0.0, -1.5, -6.0),
         Vec3(1.0, 1.5, 4.0), Vec3(2.0, -1.5, -6.0)]


def _draw(page, box, points, colour, tag):
    """`ViewingPipeline.fit()` returns box-LOCAL coordinates — the same
    convention `Scene3D.render` uses for a group's children — so the output goes
    inside a group carrying that box, not straight onto the page."""
    if len(points) < 2:
        return
    children = [{"type": "polyline", "fill": "none", "stroke": colour,
                 "stroke_style": {"stroke_width": 2},
                 "points": [[p.x, p.y] for p in points], "id": f"{tag}-chain"}]
    children += [{"type": "ellipse", "center": [p.x, p.y], "rx": 3.0, "ry": 3.0,
                  "fill": colour} for p in points]
    page.add({"type": "group", "box": list(box), "children": children, "id": tag})


def build():
    b, page = start(TITLE, SUB, "Gap 1 · ViewingPipeline unification")
    cam = Camera(eye=Vec3(0, 0, 0), target=Vec3(0, 0, -1), near=1.0, far=60.0)

    left = panel(page, box=[48, 132, 420, 400], label="Before — mode=\"points\"",
                 note="Behind-plane vertices vanish. What is left is joined by a straight "
                      "chord: geometry nobody authored.")
    vp_l = ViewingPipeline(camera=cam, box=left)
    _draw(page, left, vp_l.project(CHAIN, mode="points"), ACCENT, "legacy")

    right = panel(page, box=[492, 132, 420, 400], label="After — mode=\"polyline\" (default)",
                  note="Each crossing segment is cut AT the near plane, so the visible part "
                       "of the chain keeps its true shape.")
    vp_r = ViewingPipeline(camera=cam, box=right)
    _draw(page, right, vp_r.project(CHAIN), INK, "clipped")

    caption(page, box=[48, 548, 864, 40],
            text=(f"Same {len(CHAIN)} world points, same camera (near=1.0). Points mode keeps "
                  f"{len(vp_l.project(CHAIN, mode='points'))}; the clipping pipeline keeps "
                  f"{len(vp_r.project(CHAIN))}, having inserted the plane intersections. "
                  "`Scene3D.render` and `Scene3D.wireframe` both take the same pipeline object."))
    return b


def main() -> int:
    print(finish(build(), "gap1_viewing_pipeline"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
