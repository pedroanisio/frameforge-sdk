#!/usr/bin/env python3
"""test_deprecations.py — the SDK surfaces the contract's deprecation lint.

The registry and the codemod belong to `frameforge_api`; this suite asserts the
SDK *adapts* them rather than reimplementing them. A second copy of the rules
would be the exact drift hazard the registry was built to remove, so the tests
below check the mapping (Finding -> Issue, contract severity -> SDK severity)
and the two properties that make the codemod safe to put in a build step:
it does not mutate its input, and running it twice changes nothing.
"""
from __future__ import annotations

import pytest

from frameforge_api import DEPRECATIONS, HEAD_VERSION
from frameforge_api.deprecations import DEPRECATIONS_BY_ID
from frameforge_sdk import (
    Issue,
    ValidationReport,
    lint_deprecations,
    migrate_deprecations,
    validate_static_rules,
)


def doc(*objects, **over):
    d = {
        "dsl": "FrameForge", "version": HEAD_VERSION, "title": "sdk-deprecations",
        "pages": [{"mode": "page", "id": "p1",
                   "canvas": {"size": [400, 200], "units": "px"},
                   "layers": [{"id": "main", "objects": list(objects) or [
                       {"type": "text", "box": [20, 20, 360, 40], "text": "Hello"}]}]}],
    }
    d.update(over)
    return d


def _engine_runs() -> bool:
    """Can the engine's static-rule validator actually execute here?

    Deliberately not "is FRAMEFORGE_REPO a directory". A checkout that exists but
    whose own dependencies are not installed raises `ModuleNotFoundError` from
    inside the engine, which is not this suite's failure to report — the SDK is
    designed to work without the engine, and these tests only cross the boundary
    to prove the two vocabularies agree.
    """
    try:
        validate_static_rules({
            "dsl": "FrameForge", "version": HEAD_VERSION, "title": "probe",
            "pages": [{"mode": "page", "id": "p1",
                       "canvas": {"size": [10, 10], "units": "px"},
                       "layers": [{"id": "m", "objects": [
                           {"type": "text", "box": [0, 0, 1, 1], "text": "x"}]}]}]})
    except Exception:                                          # noqa: BLE001
        return False
    return True


#: The engine's static-rule validator is a separate distribution. Tests that
#: cross into it skip cleanly when it cannot run — the SDK's own surface, which
#: is what this module is about, needs nothing but the contract.
needs_engine = pytest.mark.skipif(
    not _engine_runs(),
    reason="the engine's static-rule validator is not runnable here "
           "(no checkout, or its own dependencies are absent)")


CIRCLE = {"type": "circle", "id": "c", "center": [50, 50], "r": 20, "fill": "#d4145a"}
PRE_P3 = {"type": "line", "id": "l", "from": [0, 0], "to": [10, 10],
          "stroke": {"color": "#000", "width": 2}}


def test_a_clean_document_lints_clean():
    report = lint_deprecations(doc())
    assert isinstance(report, ValidationReport)
    assert report.ok and report.issues == ()


def test_a_deprecated_form_is_reported_as_an_sdk_issue():
    (issue,) = lint_deprecations(doc(CIRCLE)).issues
    assert isinstance(issue, Issue)
    assert issue.rule_id == "deprecated-alias-circle"
    assert issue.path == "/pages/0/layers/0/objects/0"
    assert "ellipse" in issue.message


def test_the_rule_ids_are_the_contract_registry_ids():
    """One vocabulary, not two. If the SDK invented its own ids, a consumer
    could not join a lint result to `frameforge_api.DEPRECATIONS`."""
    ids = {issue.rule_id for issue in lint_deprecations(doc(CIRCLE, PRE_P3)).issues}
    assert ids <= {d.id for d in DEPRECATIONS}


def test_an_accepted_form_is_informational_and_does_not_fail_the_report():
    """`circle` is still valid at HEAD. Failing a build over it would make the
    lint unusable, which is why `ok` is decided on error severity alone."""
    report = lint_deprecations(doc(CIRCLE))
    assert report.issues[0].severity == "info"
    assert report.ok


def test_a_removed_form_is_an_error_and_fails_the_report():
    report = lint_deprecations(doc(PRE_P3))
    assert report.issues[0].severity == "error"
    assert not report.ok


def test_the_shadowing_hazard_is_a_warning():
    report = lint_deprecations(doc(defs={"tokens": {
        "text_styles": {"body": {"font_size": 10}},
        "styles": {"body": {"font_size": 24}}}}))
    assert [i.severity for i in report.issues] == ["warning"]
    assert report.ok, "still valid; a warning must not fail the build"


def test_linting_a_document_the_contract_rejects_still_works():
    """The two forms that matter most are the two that do not validate, so a
    lint that validated first could never report them."""
    assert lint_deprecations(doc(PRE_P3)).issues


def test_lint_does_not_mutate_the_document():
    document = doc(CIRCLE)
    import copy
    before = copy.deepcopy(document)
    lint_deprecations(document)
    assert document == before


@needs_engine
def test_migrating_returns_a_valid_document_the_static_validator_accepts():
    """End to end: the SDK's own validator must accept what the SDK's own
    codemod produced, or the two halves disagree about the contract."""
    migrated, report = migrate_deprecations(doc(CIRCLE, PRE_P3))
    assert report.ok and report.issues == ()
    assert migrated["pages"][0]["layers"][0]["objects"][0]["type"] == "ellipse"
    assert lint_deprecations(migrated).issues == ()
    assert validate_static_rules(migrated).ok


def test_migrating_does_not_mutate_the_input():
    import copy
    document = doc(CIRCLE, PRE_P3)
    before = copy.deepcopy(document)
    migrate_deprecations(document)
    assert document == before


def test_migrating_is_idempotent():
    once, _ = migrate_deprecations(doc(CIRCLE, PRE_P3))
    twice, report = migrate_deprecations(once)
    assert twice == once and report.ok


def test_what_the_codemod_refuses_comes_back_in_the_report():
    """A shared `stroke_style` token is not the codemod's to rewrite — editing
    it would restyle every other object referencing it."""
    migrated, report = migrate_deprecations(doc(
        {"type": "line", "from": [0, 0], "to": [1, 1],
         "stroke": {"color": "#000", "width": 2}, "stroke_style": "hairline"}))
    assert not report.ok
    assert not any(i.rule_id == "structure" for i in report.issues)
    assert report.issues[0].rule_id == "stroke-single-form"
    assert "by hand" in report.issues[0].message


def test_a_built_model_is_accepted_as_well_as_a_raw_mapping():
    from frameforge_api import Document

    model = Document.model_validate(doc(CIRCLE))
    assert lint_deprecations(model).issues[0].rule_id == "deprecated-alias-circle"


def test_something_that_is_not_a_document_is_rejected_loudly():
    with pytest.raises(TypeError):
        lint_deprecations("not a document")


@needs_engine
def test_the_sdk_does_not_add_a_second_copy_of_the_deprecation_rules():
    """`validate_static_rules` already surfaces the ENGINE's advisory for a
    deprecated alias. `lint_deprecations` must not stack a duplicate on top of
    it — one document, one report per finding.
    """
    engine = validate_static_rules(doc(CIRCLE))
    assert [i.rule_id for i in engine.issues].count("deprecated-alias") == 1
    assert not any(i.rule_id.startswith("deprecated-alias-") for i in engine.issues), (
        "the registry's per-form ids belong to lint_deprecations, not to the "
        "structural verdict")


@needs_engine
def test_the_engine_advisory_and_the_registry_speak_one_vocabulary():
    """The engine reports `deprecated-alias`; the registry carries `code` for
    exactly that reason. If the two drift, a consumer cannot join an engine
    finding to the replacement the registry names.
    """
    engine = validate_static_rules(doc(CIRCLE))
    engine_codes = {i.rule_id for i in engine.issues}
    registry_codes = {d.code for d in DEPRECATIONS}
    assert engine_codes & registry_codes == {"deprecated-alias"}

    sdk = lint_deprecations(doc(CIRCLE))
    assert sdk.issues[0].rule_id == "deprecated-alias-circle"
    assert DEPRECATIONS_BY_ID[sdk.issues[0].rule_id].code in engine_codes
