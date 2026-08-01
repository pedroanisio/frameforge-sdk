"""A rejected document must say WHERE in the author's file it went wrong.

The contract is closed (`extra="forbid"`), so a mistyped key is always caught.
What it is not is *located*: pydantic reports `pages.0.page.layers.0.objects.0`,
a path through the document, while the author is looking at a file with forty
`page.rect(...)` calls in it. The SDK can already capture the authoring site of
every node (`provenance.provenance_map`, opt-in) — these tests pin the join
between the two, the suggestion that turns "unknown key" into "you meant
`stroke_opacity`", and what the report says when capture is off.
"""
from __future__ import annotations

import inspect

import pytest

import frameforge_sdk as sdk
from frameforge_sdk import explain as explain_mod


def _builder():
    doc = sdk.DocumentBuilder(title="explain", capture_provenance=True)
    page = doc.page("p1", canvas={"size": [200, 100], "units": "px"})
    page.layer("content")
    return doc, page


# --------------------------------------------------------------------------- #
#  The join: a document path becomes a file and a line                         #
# --------------------------------------------------------------------------- #
def test_a_bad_key_is_reported_at_the_line_that_authored_it():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=2); bad_line = inspect.currentframe().f_lineno  # noqa: E702

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    report = sdk.explain_validation_error(caught.value, doc.provenance_map())
    assert len(report.problems) == 1
    problem = report.problems[0]
    assert problem.key == "strok_opacity"
    assert problem.site is not None, "the authoring site was captured but not joined"
    assert problem.site["file"].endswith("test_explain.py")
    assert problem.site["line"] == bad_line


def test_the_suggestion_names_the_key_the_author_meant():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=2)

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    problem = sdk.explain_validation_error(caught.value, doc.provenance_map()).problems[0]
    assert problem.suggestion == "stroke_opacity"


def test_the_suggestion_is_drawn_from_the_class_the_object_actually_is():
    """`spns` on a text object must suggest a TEXT key, not a rect one.

    The discriminator in the error path (`...objects.0.text.spns`) is what
    selects the candidate set; without it every object type would offer the
    same generic suggestions and the advice would be wrong more often than it
    was right."""
    doc, page = _builder()
    page.text([0, 0, 50, 20], "hello", spns=["a"])

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    problem = sdk.explain_validation_error(caught.value, doc.provenance_map()).problems[0]
    assert problem.suggestion == "spans"


def test_every_problem_in_a_multi_error_document_is_located_separately():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=2); first = inspect.currentframe().f_lineno  # noqa: E702
    page.text([0, 0, 50, 20], "hi", spns=["a"]); second = inspect.currentframe().f_lineno  # noqa: E702

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    report = sdk.explain_validation_error(caught.value, doc.provenance_map())
    lines = {p.key: p.site["line"] for p in report.problems}
    assert lines == {"strok_opacity": first, "spns": second}


# --------------------------------------------------------------------------- #
#  Degradation — an explanation must never be worse than the raw error         #
# --------------------------------------------------------------------------- #
def test_without_provenance_the_problem_is_still_reported_minus_the_site():
    doc = sdk.DocumentBuilder(title="explain", capture_provenance=False)
    page = doc.page("p1", canvas={"size": [200, 100], "units": "px"})
    page.layer("content")
    page.rect([0, 0, 10, 10], strok_opacity=2)

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    report = sdk.explain_validation_error(caught.value, doc.provenance_map())
    assert len(report.problems) == 1
    assert report.problems[0].site is None
    assert report.problems[0].key == "strok_opacity"
    assert report.problems[0].suggestion == "stroke_opacity"


def test_an_error_that_is_not_an_unknown_key_is_still_explained():
    """Type errors, missing required fields and failed validators must survive
    the explanation path — reporting only unknown keys would hide them."""
    doc, page = _builder()
    page.rect([0, 0, 10, 10], opacity="not-a-number")

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    report = sdk.explain_validation_error(caught.value, doc.provenance_map())
    assert len(report.problems) == 1
    problem = report.problems[0]
    assert problem.key == "opacity"
    assert problem.suggestion is None          # spelled correctly; the VALUE is wrong
    # `pointer` addresses the authored NODE (which is what provenance is keyed
    # by); the offending field is carried separately in `key`.
    assert problem.pointer == "/pages/0/layers/0/objects/0"
    assert problem.message


def test_a_key_with_no_near_match_offers_no_suggestion():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], zzzzzzzz=1)

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    problem = sdk.explain_validation_error(caught.value, doc.provenance_map()).problems[0]
    assert problem.suggestion is None


def test_explaining_an_empty_provenance_map_is_not_an_error():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=2)
    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()
    assert sdk.explain_validation_error(caught.value, {}).problems


# --------------------------------------------------------------------------- #
#  The rendered form                                                           #
# --------------------------------------------------------------------------- #
def test_the_rendered_report_leads_with_file_and_line():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=2)

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    text = sdk.explain_validation_error(caught.value, doc.provenance_map()).format()
    assert "test_explain.py:" in text
    assert "strok_opacity" in text
    assert "stroke_opacity" in text
    assert "did you mean" in text.lower()


# --------------------------------------------------------------------------- #
#  Wiring — the improvement must arrive without being asked for                #
# --------------------------------------------------------------------------- #
def test_build_attaches_the_explanation_to_the_raised_error():
    """`build()` still raises `ValidationError` — the type is API. The
    explanation rides along as a note so no caller's `except` clause changes."""
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=2)

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    notes = getattr(caught.value, "__notes__", [])
    assert any("test_explain.py:" in note for note in notes)
    assert any("stroke_opacity" in note for note in notes)


def test_build_dict_attaches_the_explanation_too():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=2)

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build_dict()

    assert any("test_explain.py:" in n for n in getattr(caught.value, "__notes__", []))


def test_the_raised_type_is_unchanged():
    """Pinned deliberately: `tests/test_authoring.py` catches
    `sdk.ValidationError`, and so does every existing user."""
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=2)
    with pytest.raises(sdk.ValidationError):
        doc.build()


def test_a_valid_document_is_untouched_by_the_explanation_path():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], opacity=0.5, radius=3)
    built = doc.build()
    obj = built.pages[0].layers[0].objects[0]
    assert obj.opacity == 0.5 and obj.radius == 3


# --------------------------------------------------------------------------- #
#  Programmatic / MCP consumption                                              #
# --------------------------------------------------------------------------- #
def test_the_report_serializes_to_plain_json_types():
    """An MCP server hands this to a client, so it must survive `json.dumps`
    without a custom encoder."""
    import json

    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=2)
    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    payload = sdk.explain_validation_error(caught.value, doc.provenance_map()).to_dict()
    round_tripped = json.loads(json.dumps(payload))
    assert round_tripped["problems"][0]["key"] == "strok_opacity"
    assert round_tripped["problems"][0]["suggestion"] == "stroke_opacity"
    assert round_tripped["problems"][0]["site"]["line"] > 0


def test_the_module_is_importable_under_its_own_name():
    assert explain_mod.explain_validation_error is sdk.explain_validation_error


# --------------------------------------------------------------------------- #
#  Provenance is opt-in — say so, rather than quietly reporting less           #
# --------------------------------------------------------------------------- #
def test_capture_is_off_by_default():
    """Pinned because the explanation's usefulness depends on it, and because
    an earlier reading of `provenance_enabled` got this backwards."""
    import os

    from frameforge_sdk.provenance import PROVENANCE_ENV, provenance_enabled

    previous = os.environ.pop(PROVENANCE_ENV, None)
    try:
        assert provenance_enabled(None) is False
    finally:
        if previous is not None:
            os.environ[PROVENANCE_ENV] = previous


def test_an_unlocated_report_says_how_to_get_locations():
    doc = sdk.DocumentBuilder(title="explain", capture_provenance=False)
    page = doc.page("p1", canvas={"size": [200, 100], "units": "px"})
    page.layer("content")
    page.rect([0, 0, 10, 10], strok_opacity=0.5)

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    report = sdk.explain_validation_error(caught.value, doc.provenance_map())
    assert report.located is False
    text = report.format()
    assert "capture_provenance=True" in text
    assert "FRAMEFORGE_SDK_PROVENANCE" in text


def test_a_located_report_does_not_nag():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=0.5)

    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()

    report = sdk.explain_validation_error(caught.value, doc.provenance_map())
    assert report.located is True
    assert "FRAMEFORGE_SDK_PROVENANCE" not in report.format()


def test_located_is_reported_to_machine_readers():
    doc, page = _builder()
    page.rect([0, 0, 10, 10], strok_opacity=0.5)
    with pytest.raises(sdk.ValidationError) as caught:
        doc.build()
    assert sdk.explain_validation_error(caught.value, doc.provenance_map()).to_dict()["located"]
