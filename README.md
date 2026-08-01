# frameforge-sdk

The **FrameForge v2 authoring SDK**, standalone: build documents in Python
against the [`frameforge-api`](https://github.com/pedroanisio/frameforge-api)
contract.

This package answers one question — *how do I compose a FrameForge document?* —
and answers it without an engine. It builds and validates the document tree.
It does not render one.

```bash
pip install frameforge-sdk
```

```python
from frameforge_sdk import DocumentBuilder, serialize

b = DocumentBuilder(title="Report", profile="diagram")
page = b.page("p1", canvas={"size": [794, 1123], "units": "px"})
page.rect([0, 0, 794, 1123], id="bg", style={"fill": "#ffffff"})
page.text([56, 80, 680, 40], "Q3 results", id="h",
          style={"font_size": 28, "color": "#111111"})

open("report.fg.yaml", "w").write(serialize(b.build(), format="yaml"))
```

The result is a validated `Document` — hand it to the engine, an MCP server, a
CI validator, or write it to disk. Anything that understands the contract can
consume it.

## What is here

Roughly 320 exports over 60 modules, all of it composition:

| area | what it gives you |
|---|---|
| **Authoring** | `DocumentBuilder`, `PageBuilder`, `MasterBuilder`, `FlowBuilder`, `BookBuilder`, `StackBuilder` |
| **Layout** | `grid`, `row`, `column`, `inset`, `Box`, `johnston_margins`, `modular_scale`, `measure_fits` |
| **Geometry** | `Path`, `Vec2`/`Vec3`, `Mat3`/`Mat4`, hulls, intersections, `Scene3D`, solids, manifolds, lattices |
| **Vector ops** | `planar` (Pathfinder booleans, offset, fills), `stroke_outline`, `repeat_along_path`, `text_on_path` |
| **Colour** | `chevreul` (the painter's wheel, WCAG contrast, closed palettes), `colorspace` (Lab/LCh, OKLab/OKLCh) |
| **Diagrams** | 14 UML 2.5.1 composers + Sugiyama layout, `Chart`, `Graph`, `sparkline` |
| **Generative** | `Noise`, `Rand`, Halton/Poisson sampling, fractals, `Hand` (seeded imperfection) |
| **Content** | `from_markdown`, `md`, `span`, `paragraph`, `lorem`, patterns, themes |

## What is NOT here (by design)

**Rendering and verification.** `render_pages_with_stats`, `render_html`,
`assert_golden`, and the diagnostic reports (`overflow_report`,
`legibility_report`, `collision_report`, `paint_report`) live in the
`frameforge` engine distribution, because every one of them needs to measure
real pixels to answer. A document this SDK builds is *well-formed*, not
*well-made* — the same distinction `frameforge-api` draws between structural
validity and semantic validity.

If you want to author **and** verify in one process, install the engine; the SDK
is a dependency of it, so the two compose:

```python
from frameforge_sdk import DocumentBuilder      # author
from frameforge.conform import legibility_report  # verify
```

**`svg_to_objects()`** is the one exception in the other direction: it ships
here because it is an authoring verb, but vector import lives with the engine,
so calling it without `frameforge` installed raises an ImportError that says so.

## Optional: real font metrics

`measure_text`, `fit_width`, `wrap_text` and `kerned_spans` measure with a
per-character advance estimate by default. Install the extra for real
glyph advances read from the font fontconfig would actually resolve:

```bash
pip install 'frameforge-sdk[metrics]'
```

Without it, measurement still works — it estimates, exactly as the engine does
on a machine without fontTools. Nothing silently degrades; the estimate is the
documented default, and `frameforge_sdk._metrics_port.available()` tells you
which path you are on.

## Relationship to the other packages

```
frameforge-api      the contract: what a document IS          (pydantic only)
    ^
    |
frameforge-sdk      composition: how to BUILD one             (+ pyyaml)
    ^
    |
frameforge          the engine: render, measure, verify, MCP
```

Each layer depends only downward. You can validate a document with just the
contract, build one with just the SDK, and never install an engine until you
need pixels.

## Provenance

Every module under `src/frameforge_sdk/` is extracted verbatim from the
[frameforge](https://github.com/pedroanisio/frameforge) monorepo by
`tooling/extract_sdk.py`, with four declared rewires (contract source, package
identity, the font-metrics port, and the dropped render surface).
`tests/test_extraction_fidelity.py` asserts the copy still matches upstream, so
this package cannot silently drift from the engine it was cut from.

To re-sync after upstream changes:

```bash
make extract        # re-derive src/frameforge_sdk from the monorepo
make extract-check  # GATE: fail if the committed tree drifted
```

## Licence

MIT — see [LICENSE](LICENSE).
