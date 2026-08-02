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
| **Viewing** | `ViewingPipeline` — one clip → project → cull → depth-order pipeline, composed by `Scene3D` |
| **Curves** | `RationalBezier`, `circular_arc` (exact conics), `nurbs_curve`/`nurbs_surface`, `hermite`, `fit_cubic`, `curve_curve_intersections` |
| **Spatial** | `AABBTree` (BVH broad phase), `Quadtree` (range + nearest) |
| **Vector ops** | `planar` (Pathfinder booleans, offset, fills), `stroke_outline`, `repeat_along_path`, `text_on_path` |
| **Colour** | `chevreul` (the painter's wheel, WCAG contrast, closed palettes), `colorspace` (Lab/LCh, OKLab/OKLCh) |
| **Diagrams** | 14 UML 2.5.1 composers + Sugiyama layout, `Chart`, `Graph`, `sparkline` |
| **Generative** | `Noise`, `Rand`, Halton/Poisson sampling, fractals, `Hand` (seeded imperfection) |
| **Content** | `from_markdown`, `md`, `span`, `paragraph`, `lorem`, patterns, themes |
| **Housekeeping** | `lint_deprecations`, `migrate_deprecations` — find and rewrite retired FrameForge spellings |
| **Authoring errors** | `explain_validation_error` — a rejected document reported at the file and line that wrote it, with did-you-mean |
| **Named fields** | `object_fields`, `flow_fields`, `render_output`, `rendering_contract` — checked, completable keywords for contract keys the builders leave to `**fields` |

### Composing, not emitting

Builder methods return the builder, so the object they just made is out of
reach. `Obj` is that object as a **value** — immutable, and closed under its own
operations, so a page is composed rather than emitted:

```python
from frameforge_sdk import Obj

card = Obj.rect().styled(fill="#1C1C1A", stroke="#C2410C").with_(radius=8)
page.add(Obj.group(*[card.at(cell).named(f"card-{i}")
                     for i, cell in enumerate(content.column(3, gap=12))]))
```

`with_` `without` `at` `move` `styled` `named` `grouped_with`/`+` all take an
`Obj` and return one; `.box` answers in `Box`, `.children` in `Obj`s. It *is* a
`dict`, so it goes straight into `page.add(...)` and through every validator and
serializer unchanged. `as_obj` / `objects` lift widget and chart output into the
same vocabulary.

Every contract key has a name a type checker can see — 125 classes, 1974 keys,
generated from the contract into `frameforge_sdk._fieldtypes` as the
`Unpack` (PEP 692) vocabulary behind each `**fields` bag. `make fieldtypes-check`
fails if it drifts, and `tooling/audit_api_coverage.py` reports `unnamed 0`.

And when something is rejected, it is rejected at *your* file and line — the
contract's rejections from `build()`, the static rules' from
`write(fail_on_error=True)`, or on demand:

```python
from frameforge_sdk import explain_validation_report, lint_deprecations

print(explain_validation_report(lint_deprecations(doc.build_dict()),
                                doc.provenance_map()).format())
```

Full walkthrough: [docs/supple-surface.md](docs/supple-surface.md), worked
example: [examples/supple_surface.py](examples/supple_surface.py).

### Finding your way around

`frameforge_sdk.tiers` maps the 358 exports into layers, as data — so you can ask
rather than grep:

```python
from frameforge_sdk import tiers

tiers.CORE                  # the 46-name entry surface
tiers.MODULES["planar"]     # 'The planar kernel: booleans, offsets, path surgery, fill regions.'
tiers.tier_of("union")      # 'module:planar'
tiers.describe()            # the whole taxonomy, JSON-safe
```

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

## When the contract says no

Every builder ends in `**fields`, so the whole contract is reachable — and a
mistyped key is always caught, because the contract is closed. What you used to
get back was the contract's coordinates:

```
pages.0.page.layers.0.objects.0.rect.strok_opacity
  Extra inputs are not permitted
```

which is precise about *what* and silent about *where*. `build()` now attaches
the authoring site and a suggestion:

```
my_deck.py:7 in cover_page
  unknown key 'strok_opacity' — did you mean 'stroke_opacity'?
```

The file and line come from provenance capture, which is **opt-in** because it
records a stack per authored node:

```python
doc = DocumentBuilder(title="deck", capture_provenance=True)   # or FRAMEFORGE_SDK_PROVENANCE=1
```

Without it the suggestion still works and the report tells you how to turn
locations on. `build()` still raises `pydantic.ValidationError` — the
explanation rides along as a note (PEP 678), so existing `except` clauses are
untouched.

To handle it yourself, or to hand it to an MCP server:

```python
from frameforge_sdk import explain_validation_error

try:
    doc.build()
except ValidationError as exc:
    report = explain_validation_error(exc, doc.provenance_map())
    print(report.format())          # human
    payload = report.to_dict()      # JSON-safe: pointer, key, kind, suggestion, site
```

## Naming the keys the builders leave open

`tooling/audit_api_coverage.py` measures the SDK against the contract. It found
every class expressible, but 277 keys reachable only by hand-writing them into
`**fields` — no completion, no check until `build()`. Four `ObjBase` keys were
140 of those on their own, inherited by all 35 object types and named nowhere.

`fieldsets` names them, validated where you write them:

```python
from frameforge_sdk import object_fields, render_output

page.rect(box, **object_fields(grid_span=[1, 2], stroke_opacity=0.5))

doc.define_target("print", canvas="A4",
                  output=render_output(dpi=300, crop_marks=True, color_space="cmyk"))
```

`object_fields(grid_spn=...)` is a `TypeError` from Python itself;
`object_fields(grid_span="two")` is a `ValidationError` naming `ObjBase`. Both
land at the call, not at `build()`. `named_keys()` returns the roster as data.

Run `make audit` to see the current numbers.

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

See [MIGRATION.md](MIGRATION.md) for the estimate/host-metrics cutover and the
`ViewingPipeline.project` clipping change, and `examples/closure_metrics.py` for
a runnable measurement command.

## 3D, drawing, and curves

`Scene3D` projects meshes to FrameForge polygons through one named pipeline.

```python
from frameforge_sdk import Camera, Scene3D, Vec3

part = Scene3D().extrude([[0, 0], [3, 0], [3, 1], [1, 1], [1, 3], [0, 3]], 1.2)
cam = Camera(eye=Vec3(5.5, 4.5, 6.0), target=Vec3(1.4, 1.4, 0.6))

# Shaded solid. `depth_sort="newell"` splits penetrating / cyclically
# overlapping faces, which mean-depth ordering cannot resolve.
solid = part.render(box=[0, 0, 300, 300], camera=cam,
                    shading="gouraud", depth_sort="newell")

# The same part as an engineering drawing: occluded edges dashed.
drawing = part.wireframe(box=[0, 0, 300, 300], camera=cam, hidden="dash")
```

**Shading modes.** `none`; `flat` (alias `lambert`) one Lambert value per face;
`smooth` averaged vertex normals, still per-face; `phong` Blinn-Phong, also
per-face; `gouraud` the only mode that *interpolates* — a per-face linear
gradient over the vertex intensities, exact on a triangle.

**Exact conics.** A polynomial Bézier cannot be a circle, which is why
`quarter_circle_kappa()` exists. A rational quadratic can:

```python
from frameforge_sdk import circular_arc, fit_cubic, nurbs_surface

arc = circular_arc(radius=1.0, sweep_angle=90.0)   # on the circle, every t
cyl = nurbs_surface.cylinder(radius=1.0, height=2.0)
curves = fit_cubic(sampled_points, tolerance=0.5)  # points back into curves
```

**Broad phase.** `AABBTree` and `Quadtree` answer "what could possibly touch
this?" — used internally by hidden-line removal and `fill_regions`, and
available directly.

### Showcase

One runnable document per capability, drawing before and after side by side:

```bash
python -m examples.showcase           # out/showcase/*.fg.yaml (+ *.svg)
python -m examples.showcase --no-svg  # documents only, no engine needed
```

The SVG step needs the engine (`uv sync --all-groups`); the SDK itself never
renders.

## Provenance

`src/frameforge_sdk/` began as a verbatim extraction from the
[frameforge](https://github.com/pedroanisio/frameforge) monorepo by
`tooling/extract_sdk.py`, with six declared rewires (contract source, package
identity, the font-metrics port, the dropped render surface, the SDK-owned
exports, and the `author.py` authoring-error wiring).

> **This repository is now the source of truth.** The monorepo has deleted its
> `src/frameforge/sdk/`, so `make extract` and `make extract-check` have no
> upstream to read and exit with an error, and the four `@needs_monorepo` tests
> in `tests/test_extraction_fidelity.py` skip. Edit `src/` here.
>
> One thing that script still governs: it ends with `shutil.rmtree(DEST)`, so a
> module authored here and absent from its `SDK_OWNED` set would be deleted if a
> checkout were ever restored. Add new repository-owned modules to that set.
>
> The *seam* tests in that file still run and are the real guard: they assert
> that no module imports the engine at module level, that the render surface has
> not crept back in, that the contract comes from `frameforge-api`, and that the
> third-party dependency set is exactly what `pyproject.toml` declares.
> `tooling/extract_sdk.py` is retained for history and is stale.

## Licence

MIT — see [LICENSE](LICENSE).
