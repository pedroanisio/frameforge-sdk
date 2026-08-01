"""Gap 4 — hidden-line removal, which is what an engineering view actually is.

`multiview`, `section_loops` and `section_object` are drafting primitives, but
the only occlusion available was painting opaque faces. A wireframe had no way
to drop or dash its occluded edges.
"""
from __future__ import annotations

from frameforge_sdk import Camera, Scene3D, Vec3, multiview

from ._common import caption, finish, panel, start

TITLE = "Hidden-line removal"
SUB = ("Harrington indexes \"Hidden lines\" separately from the hidden-SURFACE check because it "
       "is a different algorithm: clip each edge, in screen space, against the faces that cover "
       "it, and keep the sub-segments that survive. A partially occluded edge becomes two "
       "visible pieces — not one kept or dropped whole.")


def _part() -> Scene3D:
    """An L-bracket: self-occluding from every interesting angle."""
    profile = [[0, 0], [3, 0], [3, 1], [1, 1], [1, 3], [0, 3]]
    return Scene3D().extrude(profile, 1.2)


def build():
    b, page = start(TITLE, SUB, "Gap 4 · technical illustration")
    cam = Camera(eye=Vec3(5.5, 4.5, 6.0), target=Vec3(1.4, 1.4, 0.6))

    for i, (mode, label, note) in enumerate([
        ("show", 'hidden="show"', "Plain wireframe — every edge, no occlusion test."),
        ("omit", 'hidden="omit"', "Occluded edges dropped: a clean line drawing."),
        ("dash", 'hidden="dash"', "Occluded edges dashed: the drafting convention."),
    ]):
        x = 48 + i * 292
        inner = panel(page, box=[x, 132, 272, 250], label=label, note=note)
        page.add(_part().wireframe(box=inner, camera=cam, hidden=mode, id=f"wf-{mode}"))

    grid = panel(page, box=[48, 396, 864, 168],
                 label="multiview(..., wireframe=True, hidden=\"dash\")",
                 note="The orthographic panel grid, as a hidden-line drawing.")
    page.add(multiview(_part(), box=grid, views=("front", "top", "side", "iso"),
                       cols=4, wireframe=True, hidden="dash", labels=True))

    shown = len(_part().wireframe(box=[0, 0, 100, 100], camera=cam, hidden="show")["children"])
    kept = len(_part().wireframe(box=[0, 0, 100, 100], camera=cam, hidden="omit")["children"])
    caption(page, box=[48, 574, 864, 20],
            text=(f"{shown} edge segments before occlusion testing, {kept} visible after. "
                  "Faces are indexed in an AABBTree first, so the edge-versus-face test is "
                  "broad-phased rather than exhaustive."))
    return b


def main() -> int:
    print(finish(build(), "gap4_hidden_line"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
