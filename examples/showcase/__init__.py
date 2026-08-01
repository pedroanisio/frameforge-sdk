"""Showcase documents — one FrameForge document per graphics gap closed in v1.1.

Each module builds a real, contract-valid `Document` that *demonstrates* the
capability rather than describing it: wherever a before/after exists, both are
drawn on the same page so the difference is visible rather than asserted.

Run them all::

    python -m examples.showcase            # writes out/showcase/*.fg.yaml

or one at a time::

    python -m examples.showcase.gap1_viewing_pipeline
"""
from __future__ import annotations

BUILDERS = [
    ("gap1_viewing_pipeline", "One viewing pipeline, with a real near-plane clip"),
    ("gap2_shading", "Gouraud that actually interpolates"),
    ("gap3_depth_sort", "Newell's depth sort, with splitting"),
    ("gap4_hidden_line", "Hidden-line removal for engineering views"),
    ("gap5_curves", "Exact conics, NURBS, and curve fitting"),
    ("gap6_spatial", "The broad phase: BVH and quadtree"),
]

__all__ = ["BUILDERS"]
