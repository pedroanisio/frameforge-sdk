"""F4 — conceptual contours: `Box` speaks one vocabulary, and is closed in it.

Evans, ch. 10: "The emergence of CONCEPTUAL CONTOURS stabilizes parts of the
model and also makes the units more intuitive to use and combine." The SDK
returns 134 distinct types across 569 public callables, and the seam where that
hurt most was `Box` — the one value object an author holds all day:

    Box.inset(pad) -> Box          # closed
    Box.grid(...)  -> [Box, ...]   # closed
    Box.center     -> list[float]  # escapes the vocabulary

A geometric query that answers in a raw list forces the author back down to
primitives at exactly the moment they were reasoning in shapes. `Vec2` is the
SDK's point type; `Box` now answers in it, and carries the rest of the closed
box algebra (`move`, `scaled`, `union`, `intersection`, `split_x/y`) so a
layout can be composed without ever unpacking to four floats.

`Box` remains a `Sequence[float]`, so every `[x, y, w, h]` call site is
untouched.
"""
from __future__ import annotations

import pytest

from frameforge_sdk.geometry import Vec2
from frameforge_sdk.layout import Box

B = Box(10, 20, 100, 50)


# --------------------------------------------------------------------------- #
#  The contour: queries answer in the vocabulary, not in primitives            #
# --------------------------------------------------------------------------- #
def test_center_answers_in_the_point_type():
    assert B.center == Vec2(60.0, 45.0)
    assert type(B.center) is Vec2


def test_corners_answer_in_the_point_type_clockwise_from_the_origin():
    assert B.corners() == (Vec2(10, 20), Vec2(110, 20), Vec2(110, 70), Vec2(10, 70))


def test_the_scalar_edges_stay_scalars():
    """Not everything should be promoted — an edge IS a number."""
    assert (B.left, B.top, B.right, B.bottom) == (10, 20, 110, 70)


# --------------------------------------------------------------------------- #
#  Closure of operations under Box                                             #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("op", [
    lambda b: b.inset(4),
    lambda b: b.move(3, 4),
    lambda b: b.scaled(2),
    lambda b: b.scaled(2, 3),
    lambda b: b.resize(1, 1),
    lambda b: b.union(Box(0, 0, 5, 5)),
])
def test_every_box_operation_is_closed_under_box(op):
    assert type(op(B)) is Box


def test_split_is_closed_under_box_on_both_sides():
    left, right = B.split_x(0.25)
    assert type(left) is Box and type(right) is Box
    top, bottom = B.split_y(0.5)
    assert type(top) is Box and type(bottom) is Box


def test_grid_and_row_style_helpers_stay_closed():
    cells = B.grid(cols=2, rows=2)
    assert cells and all(type(c) is Box for c in cells)


# --------------------------------------------------------------------------- #
#  What the operations mean                                                    #
# --------------------------------------------------------------------------- #
def test_move_translates_and_keeps_the_size():
    assert B.move(5, -5) == Box(15, 15, 100, 50)


def test_scaled_scales_the_size_about_the_origin_corner():
    assert B.scaled(2) == Box(10, 20, 200, 100)
    assert B.scaled(2, 0.5) == Box(10, 20, 200, 25)


def test_resize_replaces_the_extent_and_holds_the_origin():
    assert B.resize(7, 8) == Box(10, 20, 7, 8)


def test_union_is_the_smallest_box_containing_both():
    assert B.union(Box(0, 0, 5, 5)) == Box(0, 0, 110, 70)


def test_union_with_self_is_identity():
    assert B.union(B) == B


def test_intersection_returns_the_overlap():
    assert B.intersection(Box(0, 0, 20, 30)) == Box(10, 20, 10, 10)


def test_intersection_of_disjoint_boxes_is_none_not_a_negative_box():
    assert B.intersection(Box(1000, 1000, 1, 1)) is None


def test_intersection_of_edge_touching_boxes_is_none():
    """Sharing an edge is not overlapping; a zero-area box is not a region."""
    assert B.intersection(Box(110, 20, 10, 50)) is None


def test_split_x_divides_at_a_fraction_of_the_width():
    left, right = B.split_x(0.25)
    assert left == Box(10, 20, 25, 50)
    assert right == Box(35, 20, 75, 50)


def test_split_y_divides_at_a_fraction_of_the_height():
    top, bottom = B.split_y(0.5)
    assert top == Box(10, 20, 100, 25)
    assert bottom == Box(10, 45, 100, 25)


@pytest.mark.parametrize("t", [-0.1, 1.1])
def test_split_rejects_a_fraction_outside_the_box(t):
    with pytest.raises(ValueError, match=r"0\.\.1"):
        B.split_x(t)


def test_operations_accept_any_box_like_sequence():
    """An author holding a plain `[x, y, w, h]` should not have to convert."""
    assert B.union([0, 0, 5, 5]) == Box(0, 0, 110, 70)
    assert B.intersection((0, 0, 20, 30)) == Box(10, 20, 10, 10)


# --------------------------------------------------------------------------- #
#  Regression: none of this may break the sequence identity                    #
# --------------------------------------------------------------------------- #
def test_box_is_still_a_four_item_sequence_everywhere_a_list_was_accepted():
    assert list(B) == [10, 20, 100, 50]
    assert len(B) == 4
    assert B[2] == 100
    x, y, w, h = B
    assert (x, y, w, h) == (10, 20, 100, 50)
    assert B.list() == [10, 20, 100, 50]


def test_box_is_immutable_and_hashable():
    with pytest.raises(AttributeError):
        B.x = 1  # type: ignore[misc]
    assert {B: "ok"}[Box(10, 20, 100, 50)] == "ok"


def test_no_operation_mutates_the_receiver():
    before = list(B)
    B.move(1, 1), B.scaled(2), B.union(Box(0, 0, 1, 1)), B.inset(2)
    assert list(B) == before


# --------------------------------------------------------------------------- #
#  A point IS a 2-sequence — so `Box.center` changing type breaks nobody        #
#                                                                              #
#  Four sibling distributions pin `frameforge-sdk>=1.0,<2`. Returning `Vec2`    #
#  from `Box.center` would have been a major bump on its own, for a property    #
#  with no in-tree callers. But the SDK already treats a point as a sequence    #
#  everywhere it accepts one (`_v3(p)`, `Vec2.tuple()`), so giving `Vec2`/      #
#  `Vec3` the protocol they conceptually already had makes the change ADDITIVE  #
#  rather than breaking — and is the same contour argument that motivated it.   #
# --------------------------------------------------------------------------- #
def test_a_point_unpacks_like_the_list_it_replaced():
    cx, cy = Box(0, 0, 100, 50).center
    assert (cx, cy) == (50.0, 25.0)


def test_a_point_indexes_like_the_list_it_replaced():
    centre = Box(0, 0, 100, 50).center
    assert centre[0] == 50.0 and centre[1] == 25.0
    assert centre[-1] == 25.0


def test_a_point_has_a_length_and_iterates():
    centre = Box(0, 0, 100, 50).center
    assert len(centre) == 2
    assert list(centre) == [50.0, 25.0]
    assert tuple(centre) == (50.0, 25.0)


def test_a_point_still_reads_as_a_point():
    """The sequence protocol is added, not swapped in: the named access that
    motivated the change is the one an author should reach for."""
    centre = Box(0, 0, 100, 50).center
    assert (centre.x, centre.y) == (50.0, 25.0)
    assert centre.tuple() == (50.0, 25.0)
    assert centre == Vec2(50.0, 25.0)
    assert {centre: "hashable"}[Vec2(50.0, 25.0)] == "hashable"


def test_a_point_indexed_out_of_range_says_so():
    with pytest.raises(IndexError):
        Box(0, 0, 1, 1).center[2]


def test_vec3_is_a_three_sequence_for_the_same_reason():
    from frameforge_sdk.geometry import Vec3

    point = Vec3(1, 2, 3)
    x, y, z = point
    assert (x, y, z) == (1, 2, 3)
    assert len(point) == 3 and point[2] == 3
    assert list(point) == [1, 2, 3]


def test_a_point_is_accepted_wherever_a_box_or_a_point_sequence_was():
    """The payoff: `Box.corners()` output feeds straight into the geometry
    kernel's sequence-taking functions, with no `.tuple()` in between."""
    from frameforge_sdk.geometry import polygon_area

    assert polygon_area(Box(0, 0, 10, 10).corners()) == 100.0
