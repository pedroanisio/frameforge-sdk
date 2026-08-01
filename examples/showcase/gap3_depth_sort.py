"""Gap 3 — Newell's depth sort, with the split that makes it correct.

Two quads that pass through each other. No ordering of the two WHOLE polygons
is right, so average-depth sorting must paint one wrongly over the other;
Newell's algorithm splits one by the other's plane and orders the pieces.
"""
from __future__ import annotations

from frameforge_sdk import Camera, Scene3D, Vec3

from ._common import caption, finish, panel, start

TITLE = "Newell's depth sort"
SUB = ("Harrington 2e: \"Some special cases which cause problems for some hidden-surface "
       "algorithms are penetrating faces and cyclic overlap.\" Foley 2e: the real depth sort "
       "\"uses a stack to handle those cases of cyclic overlap in which one polygon is both in "
       "front of and behind another.\" Average depth can do neither.")


def _penetrating() -> Scene3D:
    scene = Scene3D()
    scene.mesh([Vec3(-2, -2, 0), Vec3(2, -2, 0), Vec3(2, 2, 0), Vec3(-2, 2, 0)],
               [[0, 1, 2, 3]], id="flat", material=None, fill="#0369a1")
    scene.mesh([Vec3(0, -2, -2), Vec3(0, 2, -2), Vec3(0, 2, 2), Vec3(0, -2, 2)],
               [[0, 1, 2, 3]], id="upright", fill="#b45309")
    return scene


def build():
    b, page = start(TITLE, SUB, "Gap 3 · painter's algorithm")
    cam = Camera(eye=Vec3(3.2, 2.4, 4.0), target=Vec3(0, 0, 0))

    a = panel(page, box=[48, 132, 420, 400], label='depth_sort="average" (default)',
              note="Two input quads, painted whole. One is drawn entirely over the other, "
                   "so the intersection reads as a hard edge in the wrong place.")
    page.add(_penetrating().render(box=a, camera=cam, depth_sort="average",
                                   stroke="#0f172a", id="average"))

    c = panel(page, box=[492, 132, 420, 400], label='depth_sort="newell"',
              note="The penetrating quad is split by the other's plane and the pieces are "
                   "ordered independently, so the crossing renders correctly.")
    page.add(_penetrating().render(box=c, camera=cam, depth_sort="newell",
                                   stroke="#0f172a", id="newell"))

    n_avg = len(_penetrating().render(box=a, camera=cam, depth_sort="average")["children"])
    n_new = len(_penetrating().render(box=c, camera=cam, depth_sort="newell")["children"])
    caption(page, box=[48, 548, 864, 40],
            text=(f"{n_avg} polygons in, {n_new} painted after Newell — the extra ones are the "
                  "split halves. `average` stays the default so existing documents render "
                  "byte-for-byte as before; `none` paints in authoring order. Cyclic overlap "
                  "(A over B over C over A) terminates rather than reshuffling forever."))
    return b


def main() -> int:
    print(finish(build(), "gap3_depth_sort"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
