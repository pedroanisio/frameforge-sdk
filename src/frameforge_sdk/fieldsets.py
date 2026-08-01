"""Named, checked fragments for contract keys the builders never spell.

SDK-OWNED MODULE. Like :mod:`frameforge_sdk.explain` this file is not extracted
from the monorepo; it is declared in ``tooling/extract_sdk.py`` under
``SDK_OWNED``.

WHY THESE EXIST
---------------
Every builder ends in ``**fields: Any``, so the whole contract has always been
*reachable*. What it has not been is *named*: nothing completes in an editor,
nothing catches a typo where it is typed, and nothing tells you the key exists.
``tooling/audit_api_coverage.py`` put a number on it — 277 contract keys the
SDK never spells anywhere in its own source — and, more usefully, showed the
gap was concentrated rather than spread:

* ``grid_span``, ``matte``, ``outer_ring``, ``stroke_opacity`` — four keys on
  ``ObjBase``, inherited by all 35 object types, unnamed in all of them: **140
  of the 277 on their own.**
* ``break_before`` / ``break_after`` / ``break_inside`` on ``BreakFields``,
  across 12 flow classes.
* ``RenderOutput`` — the prepress surface (crop marks, bleed, ICC profile,
  dpi). Not merely unnamed: ``define_target()`` had no ``output=`` and no
  ``**fields``, so it could not be authored through the builder at all.
* ``RenderingContract`` — 5 of its 7 keys unnamed.

A fragment is a plain ``dict`` of exactly the keys you passed, validated
against its contract class before it is returned, so::

    page.rect(box, **object_fields(grid_span=2, stroke_opacity=0.5))

completes in an editor, rejects ``grid_spn=2`` as a ``TypeError`` from Python
itself, and rejects ``grid_span="two"`` as a ``ValidationError`` naming the
class — all at the line that wrote it rather than at ``build()``.

THE DRIFT RISK, AND THE GATE ON IT
----------------------------------
A hand-written mirror of a contract class is exactly the kind of thing that
falls silently behind it, and a stale mirror is worse than none: it looks like
the whole surface. ``tests/test_fieldsets.py`` asserts each signature equals
its class's field set exactly, so a key added to the contract fails here until
it is added here too.
"""
from __future__ import annotations

from typing import Any

from frameforge_sdk.model import model_module

__all__ = [
    "flow_fields",
    "named_keys",
    "object_fields",
    "render_output",
    "rendering_contract",
]


def _fragment(model_name: str, values: dict[str, Any]) -> dict[str, Any]:
    """Keep the keys that were actually passed, and validate them as a group.

    ``None`` means "not passed": it is how the contract itself spells absent
    (every one of these fields is ``Optional[...] = None``) and how the model
    dump drops them, so there is no value in carrying explicit nulls. ``False``
    and ``0`` are values and are kept — the sentinel bug this note exists to
    prevent.

    The values are returned exactly as given, not as pydantic coerced them:
    the fragment is an authoring convenience, and silently changing a caller's
    value would make it a rewriting one.
    """
    fragment = {key: value for key, value in values.items() if value is not None}
    if fragment:
        getattr(model_module(), model_name).model_validate(fragment)
    return fragment


def object_fields(
    *,
    id: Any = None,
    box: Any = None,
    rotation: Any = None,
    ports: Any = None,
    bind: Any = None,
    decorative: Any = None,
    containment: Any = None,
    overlap: Any = None,
    construction: Any = None,
    z: Any = None,
    opacity: Any = None,
    fill_opacity: Any = None,
    stroke_opacity: Any = None,
    stroke_style: Any = None,
    style: Any = None,
    shadow: Any = None,
    glow: Any = None,
    effects: Any = None,
    appearance: Any = None,
    outer_ring: Any = None,
    grid_span: Any = None,
    sizing: Any = None,
    meta: Any = None,
    humanize: Any = None,
    name: Any = None,
    matte: Any = None,
) -> dict[str, Any]:
    """Fields every visual object accepts (``ObjBase``), as named keywords.

    Spread into any object builder::

        page.rect([0, 0, 10, 10], **object_fields(grid_span=2, matte="hero"))
    """
    # `locals()` here is exactly the keyword-only parameters above: it is read
    # as the first statement, before any other name is bound.
    return _fragment("ObjBase", locals())


def flow_fields(
    *,
    break_before: Any = None,
    break_after: Any = None,
    break_inside: Any = None,
) -> dict[str, Any]:
    """Pagination controls (``BreakFields``) shared by the flow block types."""
    return _fragment("BreakFields", locals())


def render_output(
    *,
    format: Any = None,
    dpi: Any = None,
    scale: Any = None,
    quality: Any = None,
    background: Any = None,
    color_space: Any = None,
    color_profile: Any = None,
    output_intent: Any = None,
    font_embedding: Any = None,
    crop_marks: Any = None,
    bleed_marks: Any = None,
    registration_marks: Any = None,
    color_bars: Any = None,
    page_information: Any = None,
) -> dict[str, Any]:
    """Prepress and raster output settings (``RenderOutput``) for a target::

        doc.define_target("print", canvas="A4",
                          output=render_output(dpi=300, crop_marks=True,
                                               color_space="cmyk"))
    """
    return _fragment("RenderOutput", locals())


def rendering_contract(
    *,
    coordinate_mode: Any = None,
    text: Any = None,
    baseline_grid: Any = None,
    typography: Any = None,
    semantics: Any = None,
    debug_boxes: Any = None,
    preserve_manual_line_breaks: Any = None,
) -> dict[str, Any]:
    """Per-page rendering promises (``RenderingContract``)::

        doc.page("p1", canvas="A4",
                 rendering=rendering_contract(baseline_grid={"step": 12}))
    """
    return _fragment("RenderingContract", locals())


#: Which contract class each helper mirrors — the roster :func:`named_keys`
#: reports and the drift gate checks against.
_MIRRORS = {
    "object_fields": "ObjBase",
    "flow_fields": "BreakFields",
    "render_output": "RenderOutput",
    "rendering_contract": "RenderingContract",
}


def named_keys() -> dict[str, list[str]]:
    """The keys each helper names, as data.

    For callers that publish this surface onward — an MCP server advertising
    what it can set, a doc generator — so the roster is read from the contract
    at runtime instead of being scraped out of a signature or copied by hand.
    """
    model = model_module()
    return {
        helper: sorted(getattr(model, model_name).model_fields)
        for helper, model_name in _MIRRORS.items()
    }
