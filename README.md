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
| **Housekeeping** | `lint_deprecations`, `migrate_deprecations` — find and rewrite retired FrameForge spellings |

### Deprecated forms

```python
from frameforge_sdk import lint_deprecations, migrate_deprecations

report = lint_deprecations(doc)                 # read-only; never mutates
for issue in report.issues:
    print(issue.severity, issue.path, issue.rule_id, issue.message)

migrated, report = migrate_deprecations(doc)    # returns a NEW document
```

Both are adapters over `frameforge_api.deprecations` — one registry, not a
second copy of the rules — so `issue.rule_id` joins straight to
`frameforge_api.DEPRECATIONS`, and the contract's `code` field joins to the
`deprecated-alias` advisory the engine's validator already emits.

`severity` carries the contract's three values here: `info` for a form that is
still accepted, `warning` for the `tokens.text_styles` shadowing hazard, and
`error` for one the contract rejects (the pre-P3 `stroke` bundle, the pre-P4
`size` object). `report.ok` is still decided on `error` alone, so a document
full of accepted-but-discouraged spellings does not fail a build.

Deliberately **not** folded into `validate_static_rules`: that answers "is this
well-formed", and making it also answer "is this tidy" would start reporting
issues on every correct document a caller has today. `migrate_deprecations`
does not mutate its input and is idempotent, so it is safe in a build step.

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

## Optional: portable closure metrics

`measure_text`, `fit_width`, `wrap_text`, and `text_height` use a
per-character estimate by default. Install the extra and load a `.fp` closure
to make author-time geometry use the exact SHA-256-pinned font bytes:

```bash
pip install 'frameforge-sdk[metrics]'
```

```python
from frameforge_sdk import closure_metrics, measure_text, validate_static_rules

provider = closure_metrics(
    "book.fp",
    store_root=".frameforge-font-store",
    strict=True,
    generics={"sans-serif": "Inter"},
)
width = measure_text(
    "Measured before geometry",
    font_family="Inter, sans-serif",
    font_size=18,
    metrics_provider=provider,
)
report = validate_static_rules(doc, metrics_provider=provider)
```

Pass the same provider to `fit_width`, `wrap_text`, `text_height`, and the
renderer/conformance `metrics_provider` argument. A provider always outranks
`real_metrics`; `strict=True` propagates a missing-face error instead of
silently estimating with different bytes.

`real_metrics=True` remains the legacy host-bound mode when an engine metrics
adapter is installed. It asks fontconfig which local face to use, so it is
faithful to that host but not portable. Without a provider or host adapter,
measurement uses the documented estimate.

## Relationship to the other packages

```
frameforge-api      the contract: what a document IS          (pydantic only)
    ^
    |
frameforge-sdk      composition: how to BUILD one             (+ pyyaml)
    ^
    |
frameforge-render   the engine: render and measure pixels
    ^
    |
frameforge          conform + CLI integration
    ^
    |
frameforge-mcp      agent-facing author → render → verify tools
```

Each layer depends only downward. You can validate a document with just the
contract, build one with just the SDK, and never install an engine until you
need pixels.

See [MIGRATION.md](MIGRATION.md) for the estimate/host-metrics cutover and
`examples/closure_metrics.py` for a runnable measurement command.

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
