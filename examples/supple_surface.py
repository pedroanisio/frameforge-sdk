#!/usr/bin/env python3
"""The supple surface, worked end to end.

Run it::

    python -m examples.supple_surface            # writes supple-surface.fg.yaml

WHAT IT DEMONSTRATES
--------------------
Four changes that together let a document be COMPOSED rather than emitted:

1. ``Obj`` — the document object as a value, closed under its own operations.
   Every call below returns another ``Obj``, so authoring is one expression
   instead of a sequence of dict surgeries.
2. ``_fieldtypes`` — the contract's keys, named. ``Obj.rect(...)`` completes in
   an editor and a type checker rejects ``strok_opacity`` where it is typed
   rather than at ``build()``.
3. ``tiers`` — the surface in layers, so you can find things without reading
   358 names.
4. ``Box`` — closed too: ``split_x``, ``union``, ``intersection``, and a
   ``center`` that answers in ``Vec2`` so it composes with the geometry kernel.

Compare with the old shape, which could not hold what it made::

    page.rect([0, 0, 1280, 96], fill="#0E0F11")   # -> PageBuilder; the rect is gone
    page.rect([0, 0, 1280, 96], **{"fil": "#000"})  # typo: caught at build(), not here
"""
from __future__ import annotations

from pathlib import Path

from frameforge_sdk import DocumentBuilder, serialize
from frameforge_sdk.layout import Box
from frameforge_sdk.objects import Obj

CANVAS = Box(0, 0, 1280, 720)
INK, PAPER, ACCENT = "#0E0F11", "#F5F5F4", "#C2410C"


def build() -> DocumentBuilder:
    """Compose the page as values, then place it once."""
    doc = DocumentBuilder(title="The supple surface", profile="deck")
    heading = doc.define_text_style("h1", font_family="sans", font_size=52, color=PAPER)
    body = doc.define_text_style("body", font_family="serif", font_size=20, color=PAPER)

    # --- Box is closed: carve the page without ever unpacking to four floats --
    content = CANVAS.inset([48, 64])
    header, main = content.split_y(0.28)
    left, right = main.split_x(0.5)

    # --- Obj is closed: build, refine, and combine without leaving the type ---
    background = Obj.rect(box=CANVAS).styled(fill=INK).named("bg")

    title = (Obj.text(box=header, text="Composition, not emission")
             .styled(fill=PAPER)
             .with_(style=heading)
             .named("title"))

    rule = (Obj.rect(box=header.split_y(0.92)[1].resize(h=3))
            .styled(fill=ACCENT)
            .named("rule"))

    # One card, then the same value re-placed — the point of a value type.
    card = Obj.rect().styled(fill="#1C1C1A", stroke=ACCENT).with_(radius=8)
    cards = [card.at(cell).named(f"card-{i}")
             for i, cell in enumerate(left.inset(12).column(3, gap=12))]

    captions = [
        Obj.text(box=cell.inset([0, 16]), text=label).with_(style=body).named(f"cap-{i}")
        for i, (cell, label) in enumerate(zip(
            right.inset(12).column(3, gap=12),
            ["Closed under its own operations",
             "Every contract key has a name",
             "A surface you can find your way around"], strict=True))
    ]

    # `+` groups; an anonymous group absorbs, so this is one flat group.
    panel = cards[0]
    for obj in cards[1:] + captions:
        panel = panel + obj
    panel = panel.named("panel")

    page = doc.page("p1", canvas={"size": list(CANVAS.resize(w=1280, h=720))[2:],
                                  "units": "px"},
                    coordinate_mode="absolute")
    page.layer("main")
    for obj in (background, title, rule, panel):
        page.add(obj)
    return doc


def main() -> None:
    document = build().build()
    out = Path(__file__).with_name("supple-surface.fg.yaml")
    out.write_text(serialize(document, format="yaml"), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
