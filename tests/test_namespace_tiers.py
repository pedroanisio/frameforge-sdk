"""F3 — a namespace that discloses itself progressively.

Two measurements meet here. `frameforge_sdk.__all__` carries 358 names in one
flat namespace, and Hick's law says "the time required to make a decision is a
function of the number of available options" (Lidwell, Holden & Butler,
*Universal Principles of Design* 3e, §089). Progressive disclosure is the
counter-measure: "separating information into multiple layers and only
presenting layers that are necessary or relevant […] Information presented to a
person who is not interested or ready to process it is effectively noise"
(§147).

The MCP guide already teaches the SDK by module — `frameforge_sdk.planar`,
`frameforge_sdk.chevreul`, `frameforge_sdk.rand`. The flat re-export contradicts
the taxonomy the guide builds. `tiers` states the taxonomy as data, so it can be
tested, published to an MCP client, and eventually enforced at the package root.

These tests gate the DECLARATION. They do not yet narrow `__all__` — that is a
breaking change and is queued behind the CHANGELOG/MIGRATION surfaces.
"""
from __future__ import annotations

import importlib
import pkgutil

import pytest

import frameforge_sdk as sdk
from frameforge_sdk import tiers

# The Hick's-law budget. A number chosen to be small enough to read in one pass;
# the test exists so that growing past it is a decision rather than a drift.
CORE_BUDGET = 48


# --------------------------------------------------------------------------- #
#  The core tier — what an author meets first                                  #
# --------------------------------------------------------------------------- #
def test_the_core_tier_fits_in_one_screenful():
    assert len(tiers.CORE) <= CORE_BUDGET, (
        f"the entry surface is {len(tiers.CORE)} names; past {CORE_BUDGET} it stops "
        "being an entry surface. Move something to its module.")


def test_the_core_tier_is_deterministic_and_has_no_duplicates():
    assert list(tiers.CORE) == sorted(set(tiers.CORE))


@pytest.mark.parametrize("name", sorted(tiers.CORE))
def test_every_core_name_is_actually_exported(name):
    assert hasattr(sdk, name), f"tiers.CORE names {name!r}, which the package does not export"
    assert name in sdk.__all__, f"{name!r} is in CORE but missing from __all__"


def test_the_core_tier_covers_the_first_five_minutes():
    """The names the README's opening example and the MCP guide's first block
    use. If one of these is not core, the entry surface is wrong."""
    assert {"DocumentBuilder", "FlowBuilder", "Box", "grid", "inset",
            "serialize", "validate_document"} <= set(tiers.CORE)


# --------------------------------------------------------------------------- #
#  The module tier — everything else, reachable and described                  #
# --------------------------------------------------------------------------- #
def test_every_declared_module_exists_and_imports():
    for name in tiers.MODULES:
        importlib.import_module(f"frameforge_sdk.{name}")


def test_every_declared_module_has_a_one_line_purpose():
    for name, purpose in tiers.MODULES.items():
        # A sentence, not a fragment: it is read as prose in `describe()` output
        # and in the README table. (A digit may open one — "3D scenes …".)
        assert purpose and not purpose[0].islower(), f"{name}: {purpose!r}"
        assert purpose.endswith("."), f"{name}: {purpose!r}"
        assert len(purpose) <= 120, f"{name}: purpose is a paragraph, not a line"


def test_the_taxonomy_is_bidirectional_so_a_new_module_cannot_slip_through():
    """The gate that keeps this honest: every importable public module is either
    a declared capability module or declared plumbing. A module added tomorrow
    fails here until someone classifies it."""
    live = {
        m.name for m in pkgutil.iter_modules(sdk.__path__)
        if not m.name.startswith("_")
    }
    unclassified = live - set(tiers.MODULES) - set(tiers.PLUMBING)
    assert not unclassified, (
        f"new sdk modules are neither a declared capability nor declared plumbing "
        f"(classify them in tiers.py): {sorted(unclassified)}")


def test_declared_modules_are_not_also_declared_plumbing():
    assert not (set(tiers.MODULES) & set(tiers.PLUMBING))


def test_declared_names_do_not_point_at_modules_that_were_deleted():
    live = {m.name for m in pkgutil.iter_modules(sdk.__path__)}
    dead = (set(tiers.MODULES) | set(tiers.PLUMBING)) - live
    assert not dead, f"tiers.py names modules that no longer exist: {sorted(dead)}"


# --------------------------------------------------------------------------- #
#  Lookup — the thing a client (or an MCP server) actually calls               #
# --------------------------------------------------------------------------- #
def test_tier_of_locates_a_name_in_the_taxonomy():
    assert tiers.tier_of("DocumentBuilder") == "core"
    assert tiers.tier_of("union") == "module:planar"
    assert tiers.tier_of("no_such_name_anywhere") is None


def test_tier_of_prefers_core_when_a_name_is_both():
    """`Box` is core AND lives in `layout`; the answer an author needs is the
    shortest import that works."""
    assert "Box" in tiers.CORE
    assert tiers.tier_of("Box") == "core"


def test_describe_returns_the_whole_taxonomy_as_json_safe_data():
    """So an MCP server can publish it without re-deriving it."""
    described = tiers.describe()
    assert described["core"] == list(tiers.CORE)
    assert described["modules"]["planar"] == tiers.MODULES["planar"]
    assert set(described) == {"core", "modules", "plumbing", "core_budget"}
    import json
    json.loads(json.dumps(described))
