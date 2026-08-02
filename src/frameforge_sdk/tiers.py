"""The SDK's surface, in layers — the taxonomy as data.

SDK-OWNED MODULE. Authored here rather than extracted from the monorepo; it is
declared in ``tooling/extract_sdk.py`` under ``SDK_OWNED``.

WHAT PROBLEM THIS SOLVES
------------------------
``frameforge_sdk.__all__`` carries 358 names in one flat namespace. Hick's law:
"the time required to make a decision is a function of the number of available
options" (Lidwell, Holden & Butler, *Universal Principles of Design* 3e, §089).
The counter-measure is progressive disclosure — "separating information into
multiple layers and only presenting layers that are necessary or relevant […]
Information presented to a person who is not interested or ready to process it
is effectively noise" (§147).

The SDK already HAS a taxonomy: the MCP guide teaches it by module
(``frameforge_sdk.planar``, ``frameforge_sdk.chevreul``, ``frameforge_sdk.rand``)
and the README's table groups by area. Neither is readable by a program, so
neither can be tested, published, or enforced — and the flat re-export quietly
contradicts both.

This module states the taxonomy as data:

* :data:`CORE` — the entry surface. What an author meets first, and all they
  need for the README's opening example. Bounded by :data:`CORE_BUDGET`, so
  growing it is a decision rather than a drift.
* :data:`MODULES` — every capability module, with the one line that says when to
  reach for it. This is the "More" button: present when wanted, absent when not.
* :data:`PLUMBING` — modules carrying no author-facing capability of their own.

``tests/test_namespace_tiers.py`` holds it bidirectional: a module added
tomorrow fails the gate until someone classifies it, exactly as the MCP server's
capability gate does upstream.

WHAT THIS DOES NOT DO YET
-------------------------
It does not narrow ``__all__``. Removing 300-odd names from the top level is a
breaking change and belongs with its CHANGELOG and MIGRATION entries; this
declares and tests the target so that change becomes mechanical. Until then the
flat namespace still works and this is the map through it.
"""
from __future__ import annotations

import importlib
import sys
from typing import Any

__all__ = ["CORE", "CORE_BUDGET", "MODULES", "PLUMBING", "describe", "tier_of"]

#: The Hick's-law budget for the entry surface. Not a hard limit on the SDK —
#: a limit on how much of it an author must read before writing a first page.
CORE_BUDGET = 48

#: The entry surface: sorted, deduplicated, and every name really exported.
CORE: tuple[str, ...] = (
    "BookBuilder",
    "Box",
    "Camera",
    "Chart",
    "CubicBezier",
    "DocumentBuilder",
    "Edge",
    "FlowBuilder",
    "Frame",
    "Graph",
    "HEAD_VERSION",
    "Hand",
    "Handle",
    "MasterBuilder",
    "Mat3",
    "Mat4",
    "Node",
    "Noise",
    "Obj",
    "PageBuilder",
    "Path",
    "Rand",
    "Scene3D",
    "StackBuilder",
    "Vec2",
    "Vec3",
    "column",
    "expand",
    "explain_validation_error",
    "explain_validation_report",
    "fill_stroke",
    "fit_width",
    "from_markdown",
    "grid",
    "inset",
    "linear_gradient",
    "lint_deprecations",
    "md",
    "measure_text",
    "object_fields",
    "row",
    "serialize",
    "span",
    "stroke",
    "text_style",
    "validate_document",
)

#: Capability modules: reach for one when its line describes your problem.
MODULES: dict[str, str] = {
    "author": "Build a document: DocumentBuilder, pages, layers, masters, flows.",
    "book": "Long-form structure: chapters, front/back matter, generated TOC.",
    "canon": "Typographic canon after Johnston 1906 — modular scales, page margins.",
    "chart": "Data plots: Chart + Frame, line/bars/scatter/area/pie/donut series.",
    "chevreul": "The painter's colour wheel after Chevreul 1839 — closed palettes, contrast.",
    "clip": "Clipping and masking bags for an object or a group.",
    "colorspace": "Perceptual colour: Lab/LCh, OKLab/OKLCh, mixing, ramps, delta-E.",
    "curves": "Rational curves: NURBS, exact conics, Hermite, fitting.",
    "draw": "3D scenes lowered to page geometry: Scene3D render, wireframe, shading.",
    "expand": "Lower grammar-level symbols and macros to plain contract objects.",
    "explain": "Turn a contract rejection into a sentence about the author's own file.",
    "fields": "Scalar and vector fields, sampled to drawable geometry.",
    "fieldsets": "Named, checked fragments for contract keys the builders never spell.",
    "figure": "Figures: place, load, and reference external artwork with provenance.",
    "flow": "FlowBuilder — typed, chainable flowables that lower to a story.",
    "fractal": "L-systems and a turtle engine for recursive geometry.",
    "geometry": "The geometry kernel: vectors, matrices, intersections, hulls, the viewing pipeline.",
    "humanize": "Seeded, bounded imperfection so a mechanical layout reads as hand-placed.",
    "io": "SVG ingest and embedded-SVG lowering to native objects.",
    "lattices": "Regular and semi-regular tilings and lattices.",
    "layout": "Static box arithmetic: Box, grid, row, column, inset.",
    "macros": "Authoring shorthands: spans, greebles, grid lines, inline markup.",
    "manifold": "Parametric surfaces and bicubic patches tessellated to a Scene3D.",
    "markdown": "Convert Markdown to a flow story or a whole document.",
    "metrics": "Text measurement: measure_text, fit_width, wrap_text, font closures.",
    "noise": "Sampleable coherent noise: value, Perlin, simplex, fBm, domain warp.",
    "objects": "The document object as a value: Obj, closed under its own operations.",
    "outline": "Stroke outlines, calligraphic pens, and stamping along a path.",
    "paint": "Paint and style: strokes, gradients, patterns, effects, filters.",
    "params": "Document parameters — named numbers resolved at expand time.",
    "pathtext": "Type on a path: fit and place text along arbitrary geometry.",
    "planar": "The planar kernel: booleans, offsets, path surgery, fill regions.",
    "rand": "Deterministic sampling: seeded streams, Halton, Poisson-disk, jittered grids.",
    "recolor": "Remap a document's palette in one call, by token or by value.",
    "region": "Select, extract, grade and re-place regions of an authored document.",
    "separate": "Push overlapping rectangles apart without changing their sizes.",
    "solids": "Solid modelling: extrude, revolve, and boolean-ready profiles.",
    "spatial": "Broad-phase acceleration: AABBTree (BVH) and Quadtree.",
    "sugiyama": "Layered graph layout for diagrams with a direction.",
    "tiers": "This map: the SDK's surface in layers, as testable data.",
    "topology": "Graphs: Node, Edge, Graph, automatic layout and lowering.",
    "uml": "The 14 UML 2.5.1 diagram composers.",
    "uml_models": "Typed semantic models the UML composers validate and compose.",
    "validate": "Static validation and golden assertions against the contract.",
    "widgets": "Ready-made UI furniture: cards, KPIs, tables, badges, panels.",
}

#: Modules carrying no author-facing capability of their own. They are real and
#: importable; they are simply not somewhere an author goes looking for one.
PLUMBING: dict[str, str] = {
    "model": "Accessor for the frameforge-api contract, so the model has ONE identity.",
    "provenance": "Records the authoring site behind each node, for explain().",
}


def tier_of(name: str) -> str | None:
    """Where a public name lives: ``"core"``, ``"module:<name>"``, or ``None``.

    Core wins when a name is both — the answer an author needs is the shortest
    import that works, not an exhaustive list of the places it appears.
    """
    if name in CORE:
        return "core"
    for declared in (True, False):
        for module_name in sorted(MODULES):
            module = _module(module_name)
            if module is None:
                continue
            names = getattr(module, "__all__", None)
            if declared:
                if names is not None and name in names:
                    return f"module:{module_name}"
            elif names is None and hasattr(module, name):
                return f"module:{module_name}"
    return None


def describe() -> dict[str, Any]:
    """The whole taxonomy as JSON-safe data, for an MCP client or a doc build."""
    return {
        "core": list(CORE),
        "modules": dict(MODULES),
        "plumbing": dict(PLUMBING),
        "core_budget": CORE_BUDGET,
    }


def _module(name: str) -> Any | None:
    full = f"frameforge_sdk.{name}"
    module = sys.modules.get(full)
    if module is not None:
        return module
    try:
        return importlib.import_module(full)
    except Exception:  # pragma: no cover - a module that cannot import is not a tier
        return None
