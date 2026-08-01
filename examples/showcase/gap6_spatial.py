"""Gap 6 — the broad phase: a BVH and a quadtree.

FoCG 5e ch. 12 is "Data Structures for Graphics". The SDK had `Graph` and
`Lattice` and nothing else, so every geometric pass was brute force. A broad
phase may return false positives but never false negatives, so nothing it
touches changes its answer — only how much work it does to get there.
"""
from __future__ import annotations

import random

from frameforge_sdk import AABBTree, Quadtree, Vec2

from ._common import ACCENT, INK, MUTED, RULE, caption, dot, finish, panel, start

TITLE = "The broad phase"
SUB = ("Newell's depth sort and hidden-line removal are both quadratic in the face count "
       "without an index. `AABBTree` answers \"which shapes could possibly touch this one?\"; "
       "`Quadtree` answers range and nearest-neighbour queries over points.")


def build():
    b, page = start(TITLE, SUB, "Gap 6 · spatial acceleration")
    rng = random.Random(20260801)

    # --- panel 1: BVH pair pruning ---------------------------------------- #
    p1 = panel(page, box=[48, 132, 420, 400], label="AABBTree.pairs() — candidate pairs only",
               note="Boxes that overlap are joined. Disjoint subtrees are rejected wholesale, "
                    "never enumerated.")
    x, y, w, h = p1
    boxes = []
    for i in range(26):
        bx = x + rng.uniform(4, w - 60)
        by = y + rng.uniform(4, h - 40)
        bw, bh = rng.uniform(18, 46), rng.uniform(14, 34)
        boxes.append((f"b{i}", (bx, by, bx + bw, by + bh)))
    tree = AABBTree()
    for key, box in boxes:
        tree.insert(key, box)
    lookup = dict(boxes)
    pairs = list(tree.pairs())
    touching = {k for pair in pairs for k in pair}
    for key, (x0, y0, x1, y1) in boxes:
        hot = key in touching
        page.rect([x0, y0, x1 - x0, y1 - y0],
                  style={"fill": "#fef3c7" if hot else "#f1f5f9",
                         "stroke": ACCENT if hot else RULE})
    for ka, kb in pairs:
        a, c = lookup[ka], lookup[kb]
        page.add({"type": "polyline", "fill": "none", "stroke": ACCENT, "stroke_style": {"stroke_width": 1},
                  "points": [[(a[0] + a[2]) / 2, (a[1] + a[3]) / 2],
                             [(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]]})

    # --- panel 2: quadtree subdivision ------------------------------------ #
    p2 = panel(page, box=[492, 132, 420, 400], label="Quadtree — subdivision follows density",
               note="Cells split only where points crowd. Nearest-neighbour prunes any cell "
                    "further away than the best found so far.")
    x2, y2, w2, h2 = p2
    qt = Quadtree(bounds=(x2, y2, x2 + w2, y2 + h2), capacity=4)
    pts = []
    for _ in range(140):
        # Two clusters plus scatter, so the subdivision is visibly uneven.
        mode = rng.random()
        if mode < 0.4:
            p = Vec2(x2 + w2 * 0.28 + rng.gauss(0, w2 * 0.05),
                     y2 + h2 * 0.30 + rng.gauss(0, h2 * 0.05))
        elif mode < 0.75:
            p = Vec2(x2 + w2 * 0.68 + rng.gauss(0, w2 * 0.04),
                     y2 + h2 * 0.68 + rng.gauss(0, h2 * 0.04))
        else:
            p = Vec2(x2 + rng.uniform(2, w2 - 2), y2 + rng.uniform(2, h2 - 2))
        p = Vec2(min(max(p.x, x2), x2 + w2), min(max(p.y, y2), y2 + h2))
        qt.insert(p)
        pts.append(p)

    def draw_cells(node):
        bx0, by0, bx1, by1 = node.bounds
        page.rect([bx0, by0, bx1 - bx0, by1 - by0],
                  style={"fill": "none", "stroke": "#e2e8f0"})
        for child in node._children:
            draw_cells(child)

    draw_cells(qt)
    for p in pts:
        dot(page, p.x, p.y, 1.6, MUTED)
    probe = Vec2(x2 + w2 * 0.5, y2 + h2 * 0.5)
    near = qt.nearest(probe)
    dot(page, probe.x, probe.y, 4.0, INK)
    if near is not None:
        dot(page, near.x, near.y, 4.0, ACCENT)
        page.add({"type": "polyline", "fill": "none", "stroke": ACCENT, "stroke_style": {"stroke_width": 1.5},
                  "points": [[probe.x, probe.y], [near.x, near.y]]})

    brute = len(boxes) * (len(boxes) - 1) // 2
    caption(page, box=[48, 548, 864, 40],
            text=(f"Left: {len(boxes)} boxes. Brute force would test {brute} pairs; the tree "
                  f"reports {len(pairs)} candidates. Right: {len(pts)} points, tree depth "
                  f"{qt.depth()}. The broad phase is also wired into `planar.fill_regions`, "
                  "which now skips any subset containing two provably disjoint shapes — "
                  "an identical result, reached with less work."))
    return b


def main() -> int:
    print(finish(build(), "gap6_spatial"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
