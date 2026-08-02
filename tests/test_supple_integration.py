"""Regression + integration for the supple-surface work (F1, F2, F3, F4).

Step 3 of the sequence: the closed operations are proven in their own modules;
this proves they survive every path a document actually takes — builder, stack,
expand, validate, serialize, recolor, provenance — and that the two changes to
EXISTING behaviour (`Box.center`, `layout` now importing `geometry`) broke
nothing that was working.

The original failure this guards is the one that motivated the work: an object
authored through the fluent builder could not be held, so composition had to
drop to raw dicts. Every test below holds an object and keeps working on it.
"""
from __future__ import annotations

import json

import pytest
import yaml

import frameforge_sdk as sdk
from frameforge_sdk import DocumentBuilder, expand, serialize, validate_document
from frameforge_sdk.geometry import Vec2
from frameforge_sdk.layout import Box
from frameforge_sdk.objects import Obj, as_obj, objects


def _doc(*objs):
    b = DocumentBuilder(title="integration", profile="diagram")
    page = b.page("p1", canvas={"size": [200, 200], "units": "px"})
    for obj in objs:
        page.add(obj)
    return b


# --------------------------------------------------------------------------- #
#  F1 — every path an authored object takes                                    #
# --------------------------------------------------------------------------- #
def test_obj_round_trips_through_yaml_serialization():
    """`yaml.safe_dump` refuses dict SUBCLASSES it does not know. The builder
    normalises an Obj to a plain dict on the way in, and this is the test that
    says so — a leak here would be a runtime failure in `write()`, not a type
    error."""
    text = serialize(_doc(Obj.rect(box=[0, 0, 10, 10], id="r")).build(), format="yaml")
    assert yaml.safe_load(text)["pages"][0]["layers"][0]["objects"][0]["id"] == "r"


def test_obj_round_trips_through_json_serialization():
    text = serialize(_doc(Obj.rect(box=[0, 0, 10, 10], id="r")).build(), format="json")
    assert json.loads(text)["pages"][0]["layers"][0]["objects"][0]["type"] == "rect"


def test_build_dict_contains_no_obj_instances():
    """`build_dict` is handed to engines, MCP servers and YAML writers that know
    dicts and nothing else."""
    raw = _doc(Obj.group(Obj.rect(box=[0, 0, 1, 1]), Obj.text(box=[0, 0, 1, 1], text="x"),
                         box=[0, 0, 10, 10])).build_dict()

    def walk(node):
        if isinstance(node, dict):
            assert type(node) is not Obj, "an Obj leaked into the serialized tree"
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(raw)


def test_obj_survives_the_stack_builder():
    b = DocumentBuilder(title="stack", profile="diagram")
    page = b.page("p1", canvas={"size": [200, 200], "units": "px"})
    with page.stack([0, 0, 200, 200], kind="row", gap=8) as stack:
        stack.add(Obj.rect(box=[0, 0, 40, 40], id="a"))
        stack.extend([Obj.rect(box=[0, 0, 40, 40], id="b")])
    doc = b.build()
    group = doc.pages[0].layers[0].objects[0]
    assert [child.id for child in group.children] == ["a", "b"]


def test_obj_survives_page_extend():
    doc = _doc().build_dict()  # sanity: empty page builds
    assert doc["pages"]

    b = DocumentBuilder(title="extend", profile="diagram")
    page = b.page("p1", canvas={"size": [200, 200], "units": "px"})
    page.extend([Obj.rect(box=[0, 0, 1, 1], id="a"), Obj.rect(box=[0, 0, 1, 1], id="b")])
    built = b.build()
    assert [o.id for o in built.pages[0].layers[0].objects] == ["a", "b"]


def test_obj_survives_expand():
    expanded = expand(_doc(Obj.rect(box=[0, 0, 10, 10], id="r")).build())
    assert expanded is not None


def test_obj_survives_validate_document():
    validate_document(_doc(Obj.rect(box=[0, 0, 10, 10], id="r")).build())


def test_obj_survives_recolor():
    doc = _doc(Obj.rect(box=[0, 0, 10, 10], id="r").styled(fill="#ff0000")).build_dict()
    out = sdk.recolor(doc, {"#ff0000": "#00ff00"})
    assert "#00ff00" in json.dumps(out)


def test_obj_survives_provenance_capture():
    """Provenance wraps authored nodes in `AuthoredDict`, itself a dict subclass.
    Two dict subclasses meeting is exactly where a naive isinstance chain breaks."""
    b = DocumentBuilder(title="prov", profile="diagram", capture_provenance=True)
    page = b.page("p1", canvas={"size": [200, 200], "units": "px"})
    page.add(Obj.rect(box=[0, 0, 10, 10], id="r"))
    assert b.build().pages[0].layers[0].objects[0].id == "r"


def test_a_bad_key_on_an_obj_is_still_rejected_by_the_contract():
    """`Obj` adds names; it does not add permission. The closed contract still
    decides, and `explain` still names the authoring site."""
    with pytest.raises(Exception) as excinfo:
        _doc(Obj.rect(box=[0, 0, 10, 10], strok_opacity=0.5)).build()
    assert "strok_opacity" in str(excinfo.value)


def test_widget_and_chart_output_coerces_into_the_closed_vocabulary():
    """The 111 helpers that return raw mappings become composable through
    `as_obj`/`objects` without any of them changing."""
    panel = sdk.card(Box(0, 0, 120, 80), title="Revenue")
    coerced = as_obj(dict(panel.object) if hasattr(panel, "object") else dict(panel))
    assert type(coerced) is Obj
    assert type(coerced.named("kpi")) is Obj


def test_objects_helper_coerces_a_sequence():
    coerced = objects([{"type": "rect", "box": [0, 0, 1, 1]}, Obj.text(text="x")])
    assert len(coerced) == 2 and all(type(o) is Obj for o in coerced)


def test_deeply_nested_groups_stay_objs_all_the_way_down():
    leaf = Obj.rect(box=[0, 0, 1, 1], id="leaf")
    nested = Obj.group(Obj.group(Obj.group(leaf).named("c")).named("b")).named("a")
    assert nested.children[0].children[0].children[0].id == "leaf"
    assert type(nested.children[0].children[0].children[0]) is Obj


def test_an_obj_holding_a_box_value_still_validates():
    """`Box` is a `Sequence[float]`; `_coerce_handles` lowers it to a list. An
    author should not have to call `.list()` themselves."""
    doc = _doc(Obj.rect(box=Box(0, 0, 10, 10), id="r")).build()
    assert list(doc.pages[0].layers[0].objects[0].box) == [0, 0, 10, 10]


def test_the_alias_field_name_the_generated_types_use_actually_validates():
    """`_fieldtypes` names `Line.from_`, not `from`, and its docstring claims the
    contract accepts it. If that claim were wrong the types would be a trap."""
    doc = _doc(Obj.line(from_=[0, 0], to=[10, 10], id="l")).build()
    assert doc.pages[0].layers[0].objects[0].id == "l"


# --------------------------------------------------------------------------- #
#  F4 — the two changes to existing behaviour                                  #
# --------------------------------------------------------------------------- #
def test_box_still_works_as_a_box_everywhere_it_did_before():
    """`Box.center` changed type and `layout` gained an import; neither may
    disturb Box's identity as an `[x, y, w, h]` sequence."""
    box = Box(10, 10, 100, 50)
    b = DocumentBuilder(title="box", profile="diagram")
    page = b.page("p1", canvas={"size": [200, 200], "units": "px"})
    page.rect(box, id="r")
    page.text(box.inset(4), "hi", id="t")
    built = b.build()
    assert list(built.pages[0].layers[0].objects[0].box) == [10, 10, 100, 50]


def test_center_is_usable_directly_as_a_point_in_the_geometry_kernel():
    """The reason for the change: the answer composes instead of being re-wrapped."""
    box = Box(0, 0, 100, 50)
    assert box.center + Vec2(1, 1) == Vec2(51.0, 26.0)


def test_center_is_still_reachable_as_two_numbers_for_old_call_sites():
    assert list(Box(0, 0, 100, 50).center.tuple()) == [50.0, 25.0]


@pytest.mark.parametrize("first", [
    "frameforge_sdk.layout",     # the module that gained the import
    "frameforge_sdk.geometry",   # the module it now imports
    "frameforge_sdk.objects",    # the module that imports layout
])
def test_no_import_cycle_whichever_module_is_imported_first(first):
    """A cycle only shows up when the *other* module is imported first, so each
    entry point gets its own clean interpreter. (Reloading in-process would
    rebind `Vec2`/`Camera` and break `isinstance` for every later test — which is
    exactly what the first draft of this test did.)"""
    import subprocess
    import sys

    out = subprocess.run(
        [sys.executable, "-c", f"import {first}; import frameforge_sdk"],
        capture_output=True, text=True)
    assert out.returncode == 0, out.stderr


# --------------------------------------------------------------------------- #
#  F2/F3 — the new modules cost nothing and describe themselves                #
# --------------------------------------------------------------------------- #
def test_the_new_modules_add_no_third_party_import():
    """`Unpack` is a typing-time construct. Reaching for `typing_extensions` —
    the usual idiom — would add an undeclared dependency to a package whose whole
    required surface is pydantic + pyyaml + stdlib, and
    `test_extraction_fidelity.py::test_third_party_dependencies_are_all_declared`
    is the gate that says so. This is the same assertion, aimed at the three
    modules this work added, so a future edit fails HERE with the reason."""
    import ast
    import sys
    from pathlib import Path

    allowed = set(sys.stdlib_module_names) | {"frameforge_sdk", "__future__"}
    for module in ("objects", "tiers", "_fieldtypes"):
        path = Path(sdk.__file__).with_name(f"{module}.py")
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = {node.module.split(".")[0]}
            elif isinstance(node, ast.Import):
                names = {a.name.split(".")[0] for a in node.names}
            else:
                continue
            assert names <= allowed, (
                f"{module}.py imports {sorted(names - allowed)}; use `typing.Unpack` "
                "(3.11+, TYPE_CHECKING-only) or declare the dependency in pyproject.toml")


def test_the_tier_map_and_the_generated_types_agree_about_the_new_modules():
    from frameforge_sdk import tiers

    assert "objects" in tiers.MODULES
    # `Obj` reached the package root, so the shortest import that works is the
    # root one and `tier_of` must say so — core wins over the module it lives in.
    assert tiers.tier_of("Obj") == "core"
    assert tiers.tier_of("as_obj") == "module:objects"


def test_describe_is_stable_across_calls():
    from frameforge_sdk import tiers

    assert tiers.describe() == tiers.describe()


# --------------------------------------------------------------------------- #
#  The worked example builds                                                   #
# --------------------------------------------------------------------------- #
def test_the_supple_surface_example_builds_and_validates():
    from examples.supple_surface import build

    doc = build().build()
    validate_document(doc)
    assert doc.pages and doc.pages[0].layers[0].objects
