"""Spatial acceleration structures — the broad phase (FoCG 5e ch. 12).

"Data Structures for Graphics" is a chapter of every graphics text for a reason:
the geometric queries a renderer makes are quadratic without one. Until v1.1 the
SDK had `Graph` and `Lattice` and nothing else, so `planar`'s boolean operations
and every per-face pass in `Scene3D` compared everything against everything.

Two structures, both pure-stdlib and deterministic:

* :class:`AABBTree` — a bounding-volume hierarchy over axis-aligned boxes, for
  *interval* queries: "which shapes could possibly touch this one?" This is what
  hidden-line removal and `fill_regions` use as a broad phase.
* :class:`Quadtree` — recursive subdivision over *points*, for range and
  nearest-neighbour queries.

Neither changes any result. A broad phase is a filter that is allowed to return
false positives and never false negatives, so the narrow phase behind it decides
exactly what it decided before — only fewer times.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Iterator, Sequence

from frameforge_sdk.geometry import Vec2

Box = tuple[float, float, float, float]  #: ``(min_x, min_y, max_x, max_y)``


def _as_box(box: Sequence[float]) -> Box:
    if len(box) != 4:
        raise ValueError(f"box needs 4 values (min_x, min_y, max_x, max_y), got {len(box)}")
    x0, y0, x1, y1 = (float(v) for v in box)
    if x1 < x0 or y1 < y0:
        raise ValueError(
            f"inverted box {(x0, y0, x1, y1)}: max must not be less than min")
    return (x0, y0, x1, y1)


def _overlaps(a: Box, b: Box) -> bool:
    """Closed-interval overlap: boxes that merely touch DO overlap, because a
    broad phase must not miss a contact the narrow phase would find."""
    return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])


def _union(a: Box, b: Box) -> Box:
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _area(b: Box) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def bounds_of(points: Iterable[Sequence[float] | Vec2]) -> Box:
    """Axis-aligned bounds of a point set — the usual way to get a key for
    :meth:`AABBTree.insert`."""
    xs: list[float] = []
    ys: list[float] = []
    for p in points:
        if isinstance(p, Vec2):
            xs.append(p.x)
            ys.append(p.y)
        else:
            xs.append(float(p[0]))
            ys.append(float(p[1]))
    if not xs:
        raise ValueError("cannot take the bounds of an empty point set")
    return (min(xs), min(ys), max(xs), max(ys))


# --------------------------------------------------------------------------- #
#  Bounding-volume hierarchy                                                   #
# --------------------------------------------------------------------------- #
@dataclass
class _Node:
    box: Box
    key: Any = None
    left: "_Node | None" = None
    right: "_Node | None" = None

    @property
    def is_leaf(self) -> bool:
        return self.left is None and self.right is None


@dataclass
class AABBTree:
    """A bounding-volume hierarchy over axis-aligned boxes.

    Insertion descends by *lowest surface-area increase* — the standard BVH
    heuristic — which keeps the tree tight without needing a rebuild pass.

    >>> tree = AABBTree()
    >>> tree.insert("a", (0, 0, 1, 1))
    >>> tree.insert("b", (5, 5, 6, 6))
    >>> sorted(tree.query((0.5, 0.5, 2, 2)))
    ['a']
    """

    _root: _Node | None = field(default=None, repr=False)
    _count: int = 0

    def __len__(self) -> int:
        return self._count

    def insert(self, key: Any, box: Sequence[float]) -> "AABBTree":
        leaf = _Node(box=_as_box(box), key=key)
        self._count += 1
        if self._root is None:
            self._root = leaf
            return self
        self._root = self._insert(self._root, leaf)
        return self

    def _insert(self, node: _Node, leaf: _Node) -> _Node:
        if node.is_leaf:
            return _Node(box=_union(node.box, leaf.box), left=node, right=leaf)
        # Descend into whichever child grows least by taking the new leaf.
        left_cost = _area(_union(node.left.box, leaf.box)) - _area(node.left.box)   # type: ignore[union-attr]
        right_cost = _area(_union(node.right.box, leaf.box)) - _area(node.right.box)  # type: ignore[union-attr]
        if left_cost <= right_cost:
            node.left = self._insert(node.left, leaf)  # type: ignore[arg-type]
        else:
            node.right = self._insert(node.right, leaf)  # type: ignore[arg-type]
        node.box = _union(node.left.box, node.right.box)  # type: ignore[union-attr]
        return node

    def query(self, box: Sequence[float]) -> list[Any]:
        """Every key whose bounds overlap ``box``. Order is unspecified."""
        target = _as_box(box)
        out: list[Any] = []
        if self._root is None:
            return out
        stack = [self._root]
        while stack:
            node = stack.pop()
            if not _overlaps(node.box, target):
                continue
            if node.is_leaf:
                out.append(node.key)
            else:
                stack.append(node.left)   # type: ignore[arg-type]
                stack.append(node.right)  # type: ignore[arg-type]
        return out

    def pairs(self) -> Iterator[tuple[Any, Any]]:
        """Every pair of keys whose bounds overlap — the broad phase proper.

        Disjoint subtrees are rejected wholesale, so a scene of well-separated
        shapes costs far less than the ``n(n-1)/2`` a brute-force sweep pays.
        """
        if self._root is None:
            return
        yield from self._pairs(self._root, self._root, same=True)

    def _pairs(self, a: _Node, b: _Node, *, same: bool) -> Iterator[tuple[Any, Any]]:
        if same:
            if a.is_leaf:
                return
            yield from self._pairs(a.left, a.left, same=True)    # type: ignore[arg-type]
            yield from self._pairs(a.right, a.right, same=True)  # type: ignore[arg-type]
            yield from self._pairs(a.left, a.right, same=False)  # type: ignore[arg-type]
            return
        if not _overlaps(a.box, b.box):
            return
        if a.is_leaf and b.is_leaf:
            yield (a.key, b.key)
            return
        if a.is_leaf:
            yield from self._pairs(a, b.left, same=False)   # type: ignore[arg-type]
            yield from self._pairs(a, b.right, same=False)  # type: ignore[arg-type]
        elif b.is_leaf:
            yield from self._pairs(a.left, b, same=False)   # type: ignore[arg-type]
            yield from self._pairs(a.right, b, same=False)  # type: ignore[arg-type]
        else:
            yield from self._pairs(a.left, b.left, same=False)    # type: ignore[arg-type]
            yield from self._pairs(a.left, b.right, same=False)   # type: ignore[arg-type]
            yield from self._pairs(a.right, b.left, same=False)   # type: ignore[arg-type]
            yield from self._pairs(a.right, b.right, same=False)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- #
#  Quadtree                                                                    #
# --------------------------------------------------------------------------- #
@dataclass
class Quadtree:
    """Recursive four-way subdivision over points.

    ``bounds`` is ``(min_x, min_y, max_x, max_y)`` and is fixed at construction:
    a point outside it is a caller error, not a silent drop.
    """

    bounds: Box
    capacity: int = 8
    _points: list[Vec2] = field(default_factory=list, repr=False)
    _children: "list[Quadtree]" = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        self.bounds = _as_box(self.bounds)
        if self.capacity < 1:
            raise ValueError("capacity must be at least 1")

    def __len__(self) -> int:
        return len(self._points) + sum(len(c) for c in self._children)

    def _contains(self, p: Vec2) -> bool:
        x0, y0, x1, y1 = self.bounds
        return x0 <= p.x <= x1 and y0 <= p.y <= y1

    def insert(self, point: Vec2 | Sequence[float]) -> "Quadtree":
        p = point if isinstance(point, Vec2) else Vec2(float(point[0]), float(point[1]))
        if not self._contains(p):
            raise ValueError(f"point {(p.x, p.y)} lies outside the quadtree bounds {self.bounds}")
        self._insert(p)
        return self

    def _insert(self, p: Vec2) -> None:
        if self._children:
            for child in self._children:
                if child._contains(p):
                    child._insert(p)
                    return
            self._points.append(p)  # exactly on a shared edge — keep it here
            return
        self._points.append(p)
        if len(self._points) > self.capacity:
            self._subdivide()

    def _subdivide(self) -> None:
        x0, y0, x1, y1 = self.bounds
        mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        if mx <= x0 or my <= y0:      # degenerate cell; cannot split further
            return
        self._children = [
            Quadtree((x0, y0, mx, my), self.capacity),
            Quadtree((mx, y0, x1, my), self.capacity),
            Quadtree((x0, my, mx, y1), self.capacity),
            Quadtree((mx, my, x1, y1), self.capacity),
        ]
        staying: list[Vec2] = []
        for p in self._points:
            for child in self._children:
                if child._contains(p):
                    child._insert(p)
                    break
            else:
                staying.append(p)
        self._points = staying

    def depth(self) -> int:
        """1 for a leaf; deeper once it has subdivided."""
        return 1 + max((c.depth() for c in self._children), default=0)

    def query(self, box: Sequence[float]) -> list[Vec2]:
        """Every stored point inside ``box`` (closed interval)."""
        target = _as_box(box)
        if not _overlaps(self.bounds, target):
            return []
        out = [p for p in self._points
               if target[0] <= p.x <= target[2] and target[1] <= p.y <= target[3]]
        for child in self._children:
            out.extend(child.query(target))
        return out

    def nearest(self, point: Vec2 | Sequence[float]) -> Vec2 | None:
        """The closest stored point, or ``None`` when the tree is empty."""
        p = point if isinstance(point, Vec2) else Vec2(float(point[0]), float(point[1]))
        best: Vec2 | None = None
        best_d2 = float("inf")

        def visit(node: "Quadtree") -> None:
            nonlocal best, best_d2
            x0, y0, x1, y1 = node.bounds
            dx = max(x0 - p.x, 0.0, p.x - x1)
            dy = max(y0 - p.y, 0.0, p.y - y1)
            if dx * dx + dy * dy > best_d2:
                return                      # whole cell is further than the best
            for q in node._points:
                d2 = (q.x - p.x) ** 2 + (q.y - p.y) ** 2
                if d2 < best_d2:
                    best, best_d2 = q, d2
            for child in node._children:
                visit(child)

        visit(self)
        return best


__all__ = ["AABBTree", "Quadtree", "bounds_of"]
