"""Gap 2 — Gouraud shading that actually interpolates.

Three renders of one solid: `flat` (one Lambert value per face), `smooth` (the
old `gouraud`, averaged vertex normals but still one value per face), and the
new `gouraud`, which emits a per-face linear gradient fitted to the per-vertex
intensities.
"""
from __future__ import annotations

from frameforge_sdk import Camera, Scene3D, Vec3

from ._common import caption, finish, panel, start

TITLE = "Gouraud shading that interpolates"
SUB = ("\"Gouraud shading computes a different value of c for each pixel\" (Computer Graphics "
       "Lecture Notes); \"shading changes linearly along edges and between edges\" (Harrington "
       "2e). The SDK's `gouraud` averaged its per-vertex intensities back to ONE value per face "
       "and flat-filled it. That algorithm is still here — under the name `smooth`.")

MODES = [
    ("flat", "One Lambert intensity per face.", "Faceted by construction."),
    ("smooth", "Averaged vertex normals, still one value per face.", "The pre-v1.1 `gouraud`."),
    ("gouraud", "Per-face linear gradient over the vertex intensities.", "Exact on a triangle."),
]


def _solid() -> Scene3D:
    return Scene3D().revolve(
        [[0.0, -1.0], [0.55, -0.75], [0.85, -0.2], [0.85, 0.35], [0.5, 0.8], [0.0, 1.0]],
        segments=22)


def build():
    b, page = start(TITLE, SUB, "Gap 2 · shading correctness")
    cam = Camera(eye=Vec3(2.6, 1.9, 3.2))
    for i, (mode, note, tail) in enumerate(MODES):
        x = 48 + i * 292
        inner = panel(page, box=[x, 132, 272, 380], label=f'shading="{mode}"', note=note)
        page.add(_solid().render(box=inner, camera=cam, shading=mode,
                                 fill="#c2410c", stroke="#7c2d12", id=f"solid-{mode}"))
        caption(page, box=[x + 10, 522, 252, 16], text=tail)

    grads = [c for c in _solid().render(box=[0, 0, 100, 100], camera=cam, shading="gouraud")
             ["children"] if isinstance(c.get("fill"), dict)]
    caption(page, box=[48, 556, 864, 34],
            text=(f"The gouraud panel emits {len(grads)} gradient fills, each with an explicit "
                  "`line` running from the face's darkest vertex to its brightest. A face whose "
                  "vertices share one intensity still gets a flat fill — there is nothing to "
                  "interpolate. `phong` remains per-face and now says so in its docstring."))
    return b


def main() -> int:
    print(finish(build(), "gap2_shading"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
