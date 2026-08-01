#!/usr/bin/env python3
"""Runnable tour of the two authoring-experience surfaces.

    python examples/authoring_errors.py

Shows, in order:

1. what a mistyped key looks like WITHOUT provenance capture (suggestion, no
   location, and a nudge saying how to get one);
2. the same mistake WITH capture — file, line and function;
3. the machine-readable form an MCP server would return;
4. `fieldsets`, which moves both failures from `build()` to the call site.

Nothing here writes a file; every block prints and moves on.
"""
from __future__ import annotations

from frameforge_sdk import (
    DocumentBuilder,
    ValidationError,
    explain_validation_error,
    named_keys,
    object_fields,
    render_output,
)


def _deck(*, capture: bool) -> DocumentBuilder:
    """A two-object cover page with one mistyped key on the second object."""
    doc = DocumentBuilder(title="Quarterly Review", capture_provenance=capture)
    page = doc.page("cover", canvas={"size": [400, 300], "units": "px"})
    page.layer("content")
    page.rect([0, 0, 400, 80], fill="#336699")
    page.rect([0, 90, 400, 60], strok_opacity=0.5)      # <- the mistake
    return doc


def rule(title: str) -> None:
    print(f"\n{title}\n{'-' * len(title)}")


# --------------------------------------------------------------------------- #
rule("1. Without provenance capture (the default)")
doc = _deck(capture=False)
try:
    doc.build()
except ValidationError as exc:
    print(explain_validation_error(exc, doc.provenance_map()).format())

# --------------------------------------------------------------------------- #
rule("2. With capture_provenance=True")
doc = _deck(capture=True)
try:
    doc.build()
except ValidationError as exc:
    print(explain_validation_error(exc, doc.provenance_map()).format())

# --------------------------------------------------------------------------- #
rule("3. The same thing, for a machine")
doc = _deck(capture=True)
try:
    doc.build()
except ValidationError as exc:
    import json

    print(json.dumps(explain_validation_error(exc, doc.provenance_map()).to_dict(), indent=2))

# --------------------------------------------------------------------------- #
rule("4. It also arrives unasked-for, as a note on the exception")
doc = _deck(capture=True)
try:
    doc.build()
except ValidationError as exc:
    for note in getattr(exc, "__notes__", []) or ["(python 3.10: no add_note)"]:
        print(note)

# --------------------------------------------------------------------------- #
rule("5. fieldsets: the same mistakes, caught where they are written")

try:
    object_fields(grid_spn=[1, 2])                      # unknown keyword
except TypeError as exc:
    print(f"TypeError from Python itself: {exc}")

try:
    object_fields(grid_span="two")                      # wrong type
except ValidationError as exc:
    print(f"ValidationError naming the class: {str(exc).splitlines()[0]}")

fragment = object_fields(grid_span=[1, 2], stroke_opacity=0.5)
print(f"a fragment is just a dict of what you passed: {fragment}")

# --------------------------------------------------------------------------- #
rule("6. The prepress surface, reachable through define_target()")
doc = DocumentBuilder(title="Quarterly Review")
doc.define_target(
    "print", canvas={"size": [210, 297], "units": "mm"},
    output=render_output(dpi=300, crop_marks=True, bleed_marks=True, color_space="cmyk"),
)
doc.page("cover", canvas={"size": [400, 300], "units": "px"})
target = doc.build().targets[0]
print(f"{target.name}: dpi={target.output.dpi} crop_marks={target.output.crop_marks} "
      f"color_space={target.output.color_space}")

# --------------------------------------------------------------------------- #
rule("7. The roster, as data (what an MCP server would advertise)")
for helper, keys in named_keys().items():
    print(f"{helper:<20} {len(keys):3d} keys: {', '.join(keys[:6])} ...")
