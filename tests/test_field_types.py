"""F2 — the contract's keys get names a type checker can see.

Evans, ch. 10 (Intention-Revealing Interfaces): "Type names, method names, and
argument names all combine to form an INTENTION-REVEALING INTERFACE." A
`**fields: Any` bag supplies none of the three. The SDK has 214 such sites, and
`tooling/audit_api_coverage.py` measured the consequence: 277 contract keys
reachable only by spelling them into an untyped bag, where nothing completes in
an editor and nothing catches a typo where it is typed.

`fieldsets.py` named four classes of them by hand. This closes the rest by
GENERATION, which is the only way a hand-written mirror of a closed contract
does not rot: `tooling/gen_field_types.py` reads the contract and emits
`_fieldtypes.py`, and the drift gate below fails the build the moment the two
disagree — the same discipline `extract_sdk.py --check` applies to the package.

The TypedDicts carry no runtime cost and change no call site: they are the
`Unpack[...]` vocabulary an annotation refers to.
"""
from __future__ import annotations

import sys
import typing
from pathlib import Path

import pytest

from frameforge_sdk import _fieldtypes
from frameforge_sdk.model import model_module

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tooling import gen_field_types as gen

CONTRACT = model_module()


# --------------------------------------------------------------------------- #
#  The drift gate — generated, or it is a lie                                  #
# --------------------------------------------------------------------------- #
def test_committed_fieldtypes_matches_a_fresh_generation():
    """`make fieldtypes` is the only thing that may write `_fieldtypes.py`."""
    committed = Path(_fieldtypes.__file__).read_text(encoding="utf-8")
    assert committed == gen.render(), (
        "src/frameforge_sdk/_fieldtypes.py is stale — run "
        "`python tooling/gen_field_types.py` and commit the result")


def test_generator_check_mode_agrees_with_the_committed_tree():
    assert gen.check() == [], "generator --check reported drift"


# --------------------------------------------------------------------------- #
#  Coverage — every authorable contract class is named                         #
# --------------------------------------------------------------------------- #
def test_every_object_type_in_the_contract_has_a_field_type():
    missing = [name for name in gen.contract_classes() if name not in _fieldtypes.FIELD_TYPES]
    assert not missing, f"contract classes with no TypedDict: {sorted(missing)}"


@pytest.mark.parametrize("class_name", sorted(gen.contract_classes()))
def test_a_field_type_names_every_key_of_its_contract_class(class_name):
    """The gate that makes the count real: a key added to the contract fails
    here until it is regenerated into the TypedDict."""
    expected = set(getattr(CONTRACT, class_name).model_fields)
    named = set(typing.get_type_hints(_fieldtypes.FIELD_TYPES[class_name], include_extras=True))
    assert expected - named == set(), f"{class_name}: unnamed keys {sorted(expected - named)}"


def test_no_field_type_invents_a_key_the_contract_does_not_have():
    for class_name, td in _fieldtypes.FIELD_TYPES.items():
        expected = set(getattr(CONTRACT, class_name).model_fields)
        named = set(typing.get_type_hints(td, include_extras=True))
        assert named - expected == set(), f"{class_name}: invented {sorted(named - expected)}"


def test_the_named_key_roster_is_available_as_data():
    """For a doc generator or an MCP server advertising what it can set."""
    assert _fieldtypes.NAMED_KEYS["Rect"] == tuple(sorted(CONTRACT.Rect.model_fields))
    assert set(_fieldtypes.NAMED_KEYS) == set(_fieldtypes.FIELD_TYPES)


def test_the_unnamed_key_count_is_zero_and_is_reported_as_a_number():
    """`audit_api_coverage.py` found 277. The point of this module is that the
    number is now measurable, and zero."""
    assert _fieldtypes.unnamed_keys() == ()


# --------------------------------------------------------------------------- #
#  Shape — total=False, runtime-cheap, importable on the floor Python          #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("class_name", sorted(gen.contract_classes()))
def test_every_field_type_is_totally_optional(class_name):
    """Authoring passes a fragment, never a whole class."""
    td = _fieldtypes.FIELD_TYPES[class_name]
    assert td.__total__ is False
    assert td.__required_keys__ == frozenset()


def test_the_module_imports_nothing_beyond_the_standard_library():
    """It is loaded on every `import frameforge_sdk`; it may not cost anything
    and may not add a runtime dependency (`typing_extensions` is not one)."""
    source = Path(_fieldtypes.__file__).read_text(encoding="utf-8")
    for line in source.splitlines():
        if line.startswith(("import ", "from ")) and "TYPE_CHECKING" not in line:
            assert line.split()[1].split(".")[0] in {"__future__", "typing"}, line


def test_field_types_accept_a_fragment_as_an_ordinary_dict():
    """TypedDicts are dicts at runtime — the generated names cost nothing."""
    fragment: _fieldtypes.RectFields = {"box": [0, 0, 1, 1], "stroke_opacity": 0.5}
    assert fragment == {"box": [0, 0, 1, 1], "stroke_opacity": 0.5}


def test_objbase_keys_are_named_including_the_four_that_were_140_of_277():
    named = set(typing.get_type_hints(_fieldtypes.ObjBaseFields, include_extras=True))
    assert {"grid_span", "matte", "outer_ring", "stroke_opacity"} <= named
