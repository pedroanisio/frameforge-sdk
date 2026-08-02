"""F1 — closure of operations at the object layer.

Evans, *Domain-Driven Design* ch. 10 (Supple Design): "Where it fits, define an
operation whose return type is the same as the type of its argument(s). […] A
closed operation provides a high-level interface without introducing any
dependency on other concepts", and closure makes it "easy to think about
chaining together or combining closed operations."

The SDK already had that in its geometry layer — `planar.union(Sequence[Ring],
Sequence[Ring]) -> list[Ring]` is closed under rings, `Box.inset(pad) -> Box` is
closed under boxes. It did NOT have it where documents are actually authored:

    page.rect(box, **fields) -> PageBuilder      # the rect is unreachable

so the only way to hold an object and keep working on it was to hand-write a
raw `{"type": "rect", ...}` dict — which is Evans's other warning: "Eliminating
dependencies should not mean dumbing down the model by arbitrarily reducing
everything to primitives."

`Obj` is that missing value type. These tests are its acceptance criteria:
every operation is closed, every operation is side-effect-free, and the result
is still a `dict` — so it flows through every existing builder, validator and
serializer untouched.
"""
from __future__ import annotations

import pytest

from frameforge_sdk import DocumentBuilder
from frameforge_sdk.layout import Box
from frameforge_sdk.objects import Obj

RECT = Obj.of("rect", box=[0, 0, 10, 20], style={"fill": "#fff"})
TEXT = Obj.of("text", box=[0, 0, 10, 20], text="hi")


# --------------------------------------------------------------------------- #
#  Closure — every operation returns the type it took                          #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("op", [
    lambda o: o.with_(opacity=0.5),
    lambda o: o.without("style"),
    lambda o: o.at([1, 2, 3, 4]),
    lambda o: o.at(Box(1, 2, 3, 4)),
    lambda o: o.move(5, 5),
    lambda o: o.styled(fill="#000"),
    lambda o: o.named("hero"),
    lambda o: o.grouped_with(TEXT),
    lambda o: o + TEXT,
    lambda o: Obj.group(o, TEXT),
])
def test_every_operation_is_closed_under_obj(op):
    """The defining property: Obj in, Obj out. No operation escapes the set."""
    assert type(op(RECT)) is Obj


def test_operations_compose_without_leaving_the_type():
    """The payoff of closure — a chain reads as one expression."""
    out = (RECT.at([0, 0, 100, 40])
           .move(8, 8)
           .styled(fill="#123456", stroke="#000")
           .named("banner")
           .with_(opacity=0.9))
    assert type(out) is Obj
    assert out.box == Box(8, 8, 100, 40)
    assert out["style"] == {"fill": "#123456", "stroke": "#000"}
    assert out.id == "banner"
    assert out["opacity"] == 0.9


# --------------------------------------------------------------------------- #
#  Side-effect-free — "operations that return results with no observable       #
#  side effects" (Evans, ch. 10)                                               #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("op", [
    lambda o: o.with_(opacity=0.5),
    lambda o: o.without("style"),
    lambda o: o.at([9, 9, 9, 9]),
    lambda o: o.move(5, 5),
    lambda o: o.styled(fill="#000"),
    lambda o: o.named("hero"),
    lambda o: o.grouped_with(TEXT),
])
def test_no_operation_mutates_its_receiver(op):
    before = dict(RECT)
    op(RECT)
    assert dict(RECT) == before


def test_styled_copies_the_nested_style_rather_than_aliasing_it():
    """A shallow copy would leave two Objs sharing one mutable style dict."""
    base = Obj.of("rect", box=[0, 0, 1, 1], style={"fill": "#fff"})
    derived = base.styled(stroke="#000")
    assert base["style"] == {"fill": "#fff"}
    assert derived["style"] == {"fill": "#fff", "stroke": "#000"}
    assert derived["style"] is not base["style"]


def test_obj_is_immutable():
    """Closure is only safe if the value cannot be changed under you."""
    for mutate in (
        lambda o: o.__setitem__("type", "text"),
        lambda o: o.__delitem__("type"),
        lambda o: o.update({"type": "text"}),
        lambda o: o.pop("type"),
        lambda o: o.popitem(),
        lambda o: o.clear(),
        lambda o: o.setdefault("z", 1),
    ):
        with pytest.raises(TypeError, match="immutable"):
            mutate(RECT)


# --------------------------------------------------------------------------- #
#  Still a dict — the whole point of not inventing a parallel object model     #
# --------------------------------------------------------------------------- #
def test_obj_is_a_dict_so_every_existing_call_site_keeps_working():
    assert isinstance(RECT, dict)
    assert RECT == {"type": "rect", "box": [0, 0, 10, 20], "style": {"fill": "#fff"}}
    assert {**RECT}["type"] == "rect"
    assert dict(RECT) == RECT


def test_obj_survives_the_builder_and_validates_at_head():
    """The integration path: authored as a value, placed with the builder that
    already exists, accepted by the closed contract."""
    b = DocumentBuilder(title="objs", profile="diagram")
    page = b.page("p1", canvas={"size": [100, 100], "units": "px"})
    page.layer("main").add(RECT.named("bg").at([0, 0, 100, 100]))
    page.add(TEXT.named("t").at([10, 10, 80, 20]))
    doc = b.build()
    ids = [o.id for layer in doc.pages[0].layers for o in layer.objects]
    assert ids == ["bg", "t"]


def test_a_group_of_objs_validates_as_a_group():
    b = DocumentBuilder(title="objs", profile="diagram")
    page = b.page("p1", canvas={"size": [100, 100], "units": "px"})
    page.add(Obj.group(RECT, TEXT, box=[0, 0, 100, 100]).named("g"))
    doc = b.build()
    obj = doc.pages[0].layers[0].objects[0]
    assert obj.type == "group" and len(obj.children) == 2


# --------------------------------------------------------------------------- #
#  Queries — intention-revealing, and speaking the small closed vocabulary     #
# --------------------------------------------------------------------------- #
def test_queries_read_the_object_in_domain_terms():
    assert RECT.type == "rect"
    assert RECT.id is None
    assert RECT.named("x").id == "x"
    assert RECT.box == Box(0, 0, 10, 20)
    assert type(RECT.box) is Box, "box speaks the Box vocabulary, not a raw list"


def test_box_query_is_none_when_the_object_has_no_box():
    assert Obj.of("line", **{"from": [0, 0], "to": [1, 1]}).box is None


def test_children_returns_objs_not_raw_dicts():
    group = Obj.group(RECT, TEXT)
    assert group.children == (RECT, TEXT)
    assert all(type(c) is Obj for c in group.children)


def test_children_is_empty_for_a_leaf():
    assert RECT.children == ()


# --------------------------------------------------------------------------- #
#  Grouping — the combination rule, stated and pinned                          #
# --------------------------------------------------------------------------- #
def test_adding_two_leaves_makes_a_two_child_group():
    group = RECT + TEXT
    assert group.type == "group"
    assert group.children == (RECT, TEXT)


def test_adding_to_an_anonymous_group_flattens_rather_than_nesting():
    """`a + b + c` is the shape an author means; nesting it would be a surprise."""
    group = RECT + TEXT + RECT.named("third")
    assert len(group.children) == 3
    assert [c.id for c in group.children] == [None, None, "third"]


def test_adding_to_a_NAMED_group_nests_because_the_group_is_addressable():
    """An id makes the group a thing in the document; absorbing into it would
    silently change what that id refers to."""
    named = Obj.group(RECT, TEXT).named("panel")
    group = named + RECT
    assert len(group.children) == 2
    assert group.children[0].id == "panel"


def test_group_carries_fields_and_a_box():
    group = Obj.group(RECT, TEXT, box=[0, 0, 50, 50], opacity=0.5)
    assert group.box == Box(0, 0, 50, 50)
    assert group["opacity"] == 0.5


def test_grouping_requires_at_least_one_object():
    with pytest.raises(ValueError, match="at least one"):
        Obj.group()


# --------------------------------------------------------------------------- #
#  Constructors + coercion                                                     #
# --------------------------------------------------------------------------- #
def test_of_requires_a_type():
    with pytest.raises(ValueError, match="type"):
        Obj.of("")


def test_obj_accepts_a_plain_mapping_and_coerces_nested_children():
    raw = {"type": "group", "children": [{"type": "rect", "box": [0, 0, 1, 1]}]}
    obj = Obj(raw)
    assert type(obj.children[0]) is Obj


def test_at_accepts_a_box_or_a_sequence_and_always_stores_a_plain_list():
    """The document is JSON; a Box must not leak into the serialized tree."""
    for value in ([1, 2, 3, 4], (1, 2, 3, 4), Box(1, 2, 3, 4)):
        assert Obj.of("rect").at(value)["box"] == [1, 2, 3, 4]
        assert type(Obj.of("rect").at(value)["box"]) is list


def test_move_needs_a_box():
    with pytest.raises(ValueError, match="box"):
        Obj.of("rect").move(1, 1)


def test_repr_is_useful_at_a_debugger_prompt():
    assert repr(RECT.named("hero")).startswith("Obj(")
    assert "hero" in repr(RECT.named("hero"))
