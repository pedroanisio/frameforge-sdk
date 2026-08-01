"""Named, checked fragments for the contract keys the builders never spell.

`tooling/audit_api_coverage.py` measures how much of the contract the SDK names
in its own source. The gap it found was not spread across the surface: four
`ObjBase` keys (`grid_span`, `matte`, `outer_ring`, `stroke_opacity`) accounted
for 140 of 277 unnamed keys on their own, because every one of the 35 object
types inherits them and no builder mentions any of them once.

These helpers name those keys — and the rest of their classes — as real keyword
parameters, so an editor completes them and a typo is caught where it is typed
rather than at `build()`. The drift gates below are the point: a helper that
silently falls behind the contract is worse than no helper, because it looks
like the whole surface.
"""
from __future__ import annotations

import inspect
import json

import frameforge_api.model as contract
import pytest

import frameforge_sdk as sdk
from frameforge_sdk import fieldsets


# --------------------------------------------------------------------------- #
#  Drift gates — the helper IS the contract class, or it is a lie              #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    ("helper", "model"),
    [
        ("object_fields", "ObjBase"),
        ("flow_fields", "BreakFields"),
        ("render_output", "RenderOutput"),
        ("rendering_contract", "RenderingContract"),
    ],
)
def test_the_helper_names_exactly_its_contract_class(helper, model):
    parameters = set(inspect.signature(getattr(fieldsets, helper)).parameters)
    assert parameters == set(getattr(contract, model).model_fields), (
        f"{helper}() has drifted from {model}; regenerate it against the contract"
    )


@pytest.mark.parametrize(
    "helper", ["object_fields", "flow_fields", "render_output", "rendering_contract"])
def test_every_parameter_is_keyword_only(helper):
    """Positional order would become API; these are field bags, not tuples."""
    kinds = {p.kind for p in inspect.signature(getattr(fieldsets, helper)).parameters.values()}
    assert kinds == {inspect.Parameter.KEYWORD_ONLY}


def test_the_four_keys_that_motivated_this_are_named():
    """The 140-key cluster, pinned by name so it cannot regress quietly."""
    parameters = set(inspect.signature(fieldsets.object_fields).parameters)
    assert {"grid_span", "matte", "outer_ring", "stroke_opacity"} <= parameters


# --------------------------------------------------------------------------- #
#  Fragment semantics                                                          #
# --------------------------------------------------------------------------- #
def test_only_the_keys_you_passed_come_back():
    assert fieldsets.object_fields(grid_span=[1, 2]) == {"grid_span": [1, 2]}


def test_passing_nothing_yields_an_empty_fragment():
    assert fieldsets.object_fields() == {}


def test_omitted_keys_never_appear_as_none():
    """`None` is how the contract spells absent, and `exclude_none` drops it.
    Emitting explicit nulls would make every fragment carry all 26 keys."""
    fragment = fieldsets.object_fields(matte={"source": "hero"})
    assert list(fragment) == ["matte"]


def test_falsy_values_are_kept():
    """`0` and `False` are values, not absences — the classic sentinel bug."""
    fragment = fieldsets.render_output(crop_marks=False, dpi=0.5)
    assert fragment == {"crop_marks": False, "dpi": 0.5}


# --------------------------------------------------------------------------- #
#  Checked at the call site — the whole reason these exist                     #
# --------------------------------------------------------------------------- #
def test_a_bad_value_is_rejected_where_it_is_written():
    with pytest.raises(sdk.ValidationError):
        fieldsets.object_fields(grid_span="not-an-int")


def test_a_bad_value_names_the_key_and_the_class():
    with pytest.raises(sdk.ValidationError) as caught:
        fieldsets.render_output(dpi="three hundred")
    message = str(caught.value)
    assert "dpi" in message
    assert "RenderOutput" in message


def test_a_misspelled_key_is_a_typeerror_from_python_itself():
    """The signature is the check: an unknown keyword cannot even be called,
    which is the failure mode `**fields` passthrough cannot offer."""
    with pytest.raises(TypeError) as caught:
        fieldsets.object_fields(grid_spn=[1, 2])
    assert "grid_spn" in str(caught.value)


def test_a_valid_value_passes_through_unchanged():
    ring = {"width": 2, "color": "#336699"}
    assert fieldsets.object_fields(outer_ring=ring)["outer_ring"] == ring


# --------------------------------------------------------------------------- #
#  Integration — the fragments must actually compose with the builders         #
# --------------------------------------------------------------------------- #
def test_object_fields_composes_into_a_page_object():
    doc = sdk.DocumentBuilder(title="fieldsets")
    page = doc.page("p1", canvas={"size": [200, 100], "units": "px"})
    page.layer("content")
    page.rect([0, 0, 10, 10], **fieldsets.object_fields(grid_span=[1, 2], stroke_opacity=0.5))

    obj = doc.build().pages[0].layers[0].objects[0]
    assert obj.grid_span == [1, 2]
    assert obj.stroke_opacity == 0.5


def test_object_fields_works_on_every_visual_object_type_that_has_a_builder():
    """These four keys live on `ObjBase`, so they must ride on any object."""
    doc = sdk.DocumentBuilder(title="fieldsets")
    page = doc.page("p1", canvas={"size": [200, 100], "units": "px"})
    page.layer("content")
    shared = fieldsets.object_fields(grid_span=[1, 2], stroke_opacity=0.25)
    page.rect([0, 0, 10, 10], **shared)
    page.text([0, 0, 50, 20], "hi", **shared)
    page.line([0, 0], [10, 10], **shared)

    objects = doc.build().pages[0].layers[0].objects
    assert len(objects) == 3
    assert all(o.grid_span == [1, 2] and o.stroke_opacity == 0.25 for o in objects)


def test_rendering_contract_composes_into_a_page():
    doc = sdk.DocumentBuilder(title="fieldsets")
    doc.page("p1", canvas={"size": [200, 100], "units": "px"},
             rendering=fieldsets.rendering_contract(debug_boxes=True,
                                                    preserve_manual_line_breaks=True))
    rendering = doc.build().pages[0].rendering
    assert rendering.debug_boxes is True
    assert rendering.preserve_manual_line_breaks is True


def test_render_output_reaches_the_document_through_define_target():
    """Before this change `define_target()` had no `output=` and no `**fields`,
    so the whole prepress surface (crop marks, bleed, ICC profile, dpi) could
    not be authored through the builder at all."""
    doc = sdk.DocumentBuilder(title="fieldsets")
    doc.define_target(
        "print", canvas={"size": [200, 100], "units": "mm"},
        output=fieldsets.render_output(dpi=300, crop_marks=True, bleed_marks=True,
                                       color_space="cmyk"),
    )
    doc.page("p1", canvas={"size": [200, 100], "units": "px"})

    output = doc.build().targets[0].output
    assert output.dpi == 300
    assert output.crop_marks is True
    assert output.bleed_marks is True
    assert output.color_space == "cmyk"


def test_define_target_still_accepts_its_original_sugar():
    """Regression: the added passthrough must not disturb the existing
    `font_scale`/`hide`/`padding_delta` adjustments."""
    doc = sdk.DocumentBuilder(title="fieldsets")
    doc.define_target("small", canvas={"size": [100, 50], "units": "px"},
                      font_scale=0.8, hide=["x"], padding_delta=2.0)
    doc.page("p1", canvas={"size": [200, 100], "units": "px"})

    target = doc.build().targets[0]
    assert target.adjustments.font_scale == 0.8
    assert target.adjustments.hide == ["x"]
    assert target.adjustments.padding_delta == 2.0


def test_define_target_returns_a_target_handle_as_before():
    doc = sdk.DocumentBuilder(title="fieldsets")
    handle = doc.define_target("print", canvas={"size": [10, 10], "units": "mm"})
    assert handle.kind == "target"
    assert str(handle) == "print"


# --------------------------------------------------------------------------- #
#  Programmatic / MCP consumption                                              #
# --------------------------------------------------------------------------- #
def test_fragments_are_plain_json_types():
    fragment = fieldsets.render_output(dpi=300, crop_marks=True)
    assert json.loads(json.dumps(fragment)) == fragment


def test_the_named_keys_are_discoverable_at_runtime():
    """An MCP server enumerates what it can offer; the roster must be data,
    not something scraped out of a signature by the caller."""
    roster = fieldsets.named_keys()
    assert roster["object_fields"] == sorted(contract.ObjBase.model_fields)
    assert roster["render_output"] == sorted(contract.RenderOutput.model_fields)
    assert json.loads(json.dumps(roster)) == roster


def test_the_helpers_are_exported_from_the_package_root():
    for name in ("object_fields", "flow_fields", "render_output", "rendering_contract"):
        assert getattr(sdk, name) is getattr(fieldsets, name)
