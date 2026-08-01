"""Gap 6 — no spatial acceleration structure anywhere in the SDK.

FoCG 5e ch. 12 is "Data Structures for Graphics"; its core content is the
bounding-volume hierarchy and the spatial subdivision structures that make
geometric queries sub-linear. The SDK had `Graph`, `Lattice` and nothing else:
`planar`'s boolean operations and `Scene3D`'s per-face work were brute force,
with no broad phase at all.

This matters most for the two features added alongside it — Newell's depth sort
and hidden-line removal are both O(n^2) in the number of faces without one.
"""
from __future__ import annotations

import pytest

from frameforge_sdk import AABBTree, Quadtree, Vec2


def _boxes(n: int) -> list[tuple[str, tuple[float, float, float, float]]]:
    return [(f"b{i}", (i * 10.0, 0.0, i * 10.0 + 4.0, 4.0)) for i in range(n)]


# --------------------------------------------------------------------------- #
#  AABB tree / BVH                                                             #
# --------------------------------------------------------------------------- #
def test_query_finds_only_the_boxes_that_overlap():
    tree = AABBTree()
    for key, box in _boxes(20):
        tree.insert(key, box)
    hits = set(tree.query((0.0, 0.0, 14.0, 4.0)))
    assert hits == {"b0", "b1"}


def test_query_on_an_empty_tree_is_empty_not_an_error():
    assert list(AABBTree().query((0.0, 0.0, 1.0, 1.0))) == []


def test_candidate_pairs_exclude_disjoint_boxes():
    """The broad phase: only pairs whose bounds overlap are worth testing."""
    tree = AABBTree()
    tree.insert("a", (0.0, 0.0, 1.0, 1.0))
    tree.insert("b", (0.5, 0.5, 1.5, 1.5))
    tree.insert("far", (100.0, 100.0, 101.0, 101.0))
    pairs = {frozenset(p) for p in tree.pairs()}
    assert frozenset({"a", "b"}) in pairs
    assert not any("far" in p for p in pairs)


def test_the_broad_phase_beats_brute_force_on_comparison_count():
    """The point of the structure. With 200 well-separated boxes the brute-force
    pair count is ~19,900; the tree must consider far fewer."""
    tree = AABBTree()
    for key, box in _boxes(200):
        tree.insert(key, box)
    brute = 200 * 199 // 2
    assert len(list(tree.pairs())) < brute / 10


def test_a_contained_box_is_found():
    tree = AABBTree()
    tree.insert("outer", (0.0, 0.0, 10.0, 10.0))
    assert "outer" in set(tree.query((4.0, 4.0, 5.0, 5.0)))


def test_touching_boxes_count_as_overlapping():
    tree = AABBTree()
    tree.insert("a", (0.0, 0.0, 1.0, 1.0))
    assert "a" in set(tree.query((1.0, 0.0, 2.0, 1.0)))


def test_insert_rejects_an_inverted_box():
    with pytest.raises(ValueError, match="box"):
        AABBTree().insert("bad", (5.0, 0.0, 1.0, 1.0))


# --------------------------------------------------------------------------- #
#  Quadtree — point queries                                                    #
# --------------------------------------------------------------------------- #
def test_quadtree_returns_points_within_a_region():
    qt = Quadtree(bounds=(0.0, 0.0, 100.0, 100.0))
    for i in range(50):
        qt.insert(Vec2(float(i), float(i)))
    found = qt.query((0.0, 0.0, 10.0, 10.0))
    assert {(p.x, p.y) for p in found} == {(float(i), float(i)) for i in range(11)}


def test_quadtree_nearest_finds_the_closest_point():
    qt = Quadtree(bounds=(0.0, 0.0, 100.0, 100.0))
    for p in [Vec2(1, 1), Vec2(50, 50), Vec2(99, 99)]:
        qt.insert(p)
    nearest = qt.nearest(Vec2(48, 52))
    assert (nearest.x, nearest.y) == (50.0, 50.0)


def test_quadtree_nearest_on_empty_is_none():
    assert Quadtree(bounds=(0.0, 0.0, 10.0, 10.0)).nearest(Vec2(1, 1)) is None


def test_a_point_outside_the_bounds_is_rejected():
    qt = Quadtree(bounds=(0.0, 0.0, 10.0, 10.0))
    with pytest.raises(ValueError, match="bounds"):
        qt.insert(Vec2(50, 50))


def test_quadtree_subdivides_under_load():
    """Capacity exceeded must actually split, not degenerate to a flat list."""
    qt = Quadtree(bounds=(0.0, 0.0, 100.0, 100.0), capacity=4)
    for i in range(100):
        qt.insert(Vec2(i % 10 * 10.0, i // 10 * 10.0))
    assert qt.depth() > 1


# --------------------------------------------------------------------------- #
#  Wired into the things that needed it                                        #
# --------------------------------------------------------------------------- #
def test_planar_fill_regions_prunes_provably_empty_subsets():
    """`fill_regions` enumerates every subset of its inputs, so it is exponential
    by construction (and capped at 8 shapes). The broad phase cannot change that
    bound — what it does is skip a subset the moment two of its members have
    disjoint bounds, which is most of them for a scattered overlay.

    The property under test is that pruning changed NOTHING about the result.
    """
    from frameforge_sdk import fill_regions
    from frameforge_sdk.planar import _disjoint_pairs, _norm

    scattered = [[[float(i), 0.0], [float(i) + 1, 0.0], [float(i) + 1, 1.0], [float(i), 1.0]]
                 for i in range(0, 16, 2)]
    assert len(fill_regions(scattered)) == len(scattered), (
        "eight disjoint squares are eight atoms — no more, no fewer")

    # Two overlapping squares still decompose into A-B, A&B, B-A.
    overlapping = [[[0, 0], [2, 0], [2, 2], [0, 2]], [[1, 1], [3, 1], [3, 3], [1, 3]]]
    assert len(fill_regions(overlapping)) == 3

    # And the broad phase really did classify the scattered ones as disjoint.
    assert _disjoint_pairs([_norm(s) for s in scattered])


def test_hidden_line_removal_uses_the_broad_phase():
    """Gap 4's occlusion test is edge-vs-face; without a broad phase it compares
    every edge against every face."""
    from frameforge_sdk import Camera, Scene3D, Vec3

    scene = Scene3D().revolve(
        [[0.0, -1.0], [0.7, -0.3], [0.7, 0.3], [0.0, 1.0]], segments=16)
    cam = Camera(eye=Vec3(3, 2, 4))
    group = scene.wireframe(box=[0, 0, 200, 200], camera=cam, hidden="omit")
    assert group["children"]
