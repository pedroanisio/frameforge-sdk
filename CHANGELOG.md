# frameforge-sdk — CHANGELOG

*Convention mirrors the family: version headings mark distribution releases.
The document contract this SDK authors is `frameforge_api.HEAD_VERSION`, which
moves on its own schedule and is never this number.*

---

## Unreleased

### Developer experience: errors that name your file, keys that have names

Found by `tooling/audit_api_coverage.py`, which measures how much of the
contract the SDK can express and how much of it the SDK actually *names*. The
answer was: everything is expressible (0 blocked classes), but 277 contract
keys were reachable only by writing them into a `**fields` bag — and a mistake
in that bag was reported in the contract's coordinates, not the author's.

**Rejections now carry their authoring site.** A closed contract always caught
a mistyped key, but it reported `pages.0.page.layers.0.objects.0.rect.strok_opacity`
to someone looking at a file with forty `page.rect(...)` calls in it. The
authoring site was already being recorded by `provenance` and thrown away at
exactly the moment it would have paid for itself. `build()`/`build_dict()` now
join the two:

```
my_deck.py:7 in cover_page
  unknown key 'strok_opacity' — did you mean 'stroke_opacity'?
```

- New `explain_validation_error(error, provenance_map)` returning an
  `ExplainedError` of `FieldProblem`s — each with `pointer`, `key`, `message`,
  `kind`, `suggestion` and `site`. `.format()` renders it; `.to_dict()` is
  JSON-safe for an MCP server or any other machine reader.
- The suggestion is drawn from the class the object *actually is*, resolved by
  walking the contract along the error's location, so a bad key on a `text`
  object is matched against text keys rather than a generic pool.
- **NOT a new exception type.** `build()` still raises
  `pydantic.ValidationError`; the explanation is attached with `add_note`
  (PEP 678), so every existing `except ValidationError` is unaffected. On
  Python 3.10, which has no `add_note`, the raw error is unchanged.
- Provenance capture is opt-in (`capture_provenance=True` or
  `FRAMEFORGE_SDK_PROVENANCE=1`) because a stack per authored node is not free.
  With it off the suggestion still works, and the report says how to switch
  locations on rather than quietly reporting less.

**The unnamed keys have names.** New `fieldsets` module: `object_fields`,
`flow_fields`, `render_output`, `rendering_contract` — keyword-for-keyword
mirrors of `ObjBase`, `BreakFields`, `RenderOutput` and `RenderingContract`
that return a plain dict of only what you passed, validated at the call site.

```python
page.rect(box, **object_fields(grid_span=[1, 2], stroke_opacity=0.5))
```

- Four `ObjBase` keys (`grid_span`, `matte`, `outer_ring`, `stroke_opacity`)
  were 140 of the 277 on their own: inherited by all 35 object types and named
  in none of them.
- `named_keys()` reports the roster as data, read from the contract at runtime.
- `tests/test_fieldsets.py` asserts each signature equals its contract class's
  field set exactly. A stale mirror is worse than no mirror, because it looks
  like the whole surface.

**`define_target()` can reach the prepress surface at all.** `RenderOutput`
lives at `targets[].output`, and `define_target` had neither an `output=`
parameter nor the `**fields` escape every other builder ends in — so crop
marks, bleed, ICC profile and dpi could not be authored through the builder.
Both are added; the existing `font_scale`/`hide`/`padding_delta` sugar is
unchanged.

Measured effect on `make audit`: unnamed keys **277 -> 107** (-61%), named
**1413 -> 1586**, with blocked and unproven classes still at 0.


### Computer-graphics correctness (six gaps closed)

Found by auditing the SDK's 3D/curve surface against the graphics literature
(FoCG 5e; Foley, *Principles and Practice* 2e; Harrington, *A Programming
Approach* 2e). Each item names the defect, not just the feature.

**One viewing pipeline.** `geometry.ViewingPipeline` was exported, had no
callers and no tests, and was *weaker* than the pipeline hand-rolled inside
`Scene3D.render` — its own docstring deferred clipping, culling and ordering to
work that had already shipped somewhere else. The stages now live in `geometry`
as `clip_polygon_near`, `is_back_face`, `depth_key_average` and
`depth_key_from_homogeneous`; `ViewingPipeline` exposes them as
`clip_polyline`, `clip_polygon`, `project_polygon`, `depth_key`, `is_back_face`
and `fit`; and `Scene3D.render`/`Scene3D.wireframe` compose it via a new
`pipeline=` argument (mutually exclusive with `camera=`).

- **BEHAVIOUR CHANGE.** `ViewingPipeline.project()` used to DROP any vertex at
  or behind the near plane, which silently rewrote a polyline into a straight
  chord between the survivors. It now clips the crossing segments at the plane.
  `mode="points"` restores the old point-cloud semantics; see MIGRATION.md.

**Gouraud shading that interpolates.** `shading="gouraud"` computed per-vertex
intensities and then averaged them back to one value per face, flat-filling the
polygon — flat shading wearing Gouraud's name.

- `shading="smooth"` is that algorithm, under an honest name, and reproduces the
  old output byte for byte.
- `shading="gouraud"` now emits a per-face linear gradient fitted to the vertex
  intensities. The axis spans the face's full extent along the intensity
  gradient — SVG pads a gradient beyond its line, so an axis that merely joined
  the darkest vertex to the brightest left most of the face clamped flat.
- `shading="flat"` is added as the canonical name for `"lambert"`, which stays.
- `"phong"` is unchanged and its docstring now says it is per-face.
- New: `face_vertex_intensities()`, `gouraud_gradient()`, `gouraud_fit_residual()`.

**Newell's depth sort.** Ordering faces by mean depth cannot resolve the two
cases Harrington names — penetrating faces and cyclic overlap — and silently
painted one polygon wholly over another.

- `Scene3D.render(depth_sort=...)`: `"average"` (default, output unchanged),
  `"newell"` (the five overlap tests, splitting a face by the other's plane when
  no order exists), `"none"` (authoring order).

**Hidden-line removal.** `multiview`, `section_loops` and `section_object` are
drafting primitives, but the only occlusion available was painting opaque faces,
so a wireframe could not hide or dash its occluded edges.

- New `Scene3D.wireframe(hidden="omit" | "dash" | "show")`. Each edge is clipped
  in screen space against the faces in front of it, so a partially occluded edge
  is split into its visible pieces.
- `multiview(..., wireframe=True, hidden="dash")` renders the panel grid as an
  engineering line drawing.

**The rational curve family.** No conic was exact — `quarter_circle_kappa()`
exists precisely because a polynomial Bezier cannot be a circle.

- New module `frameforge_sdk.curves`: `RationalBezier`, `circular_arc` (exact to
  machine precision, any sweep including 360°), `nurbs_curve`/`NurbsCurve`,
  `nurbs_surface`/`NurbsSurface` (with an exact `.cylinder()`), `hermite`,
  `elevate_degree`, `bezier_point` (any degree), `curve_curve_intersections`
  (the pair `geometry` never had), and `fit_cubic`.

**A broad phase.** `planar` and every per-face pass were brute force.

- New module `frameforge_sdk.spatial`: `AABBTree` (a BVH with `query` and
  `pairs`), `Quadtree` (`query`, `nearest`, `depth`), and `bounds_of`.
- Wired into hidden-line removal and into `planar.fill_regions`, which now skips
  any subset containing two provably disjoint shapes. Results are identical — a
  broad phase may return false positives, never false negatives.

### Robustness

- `_metrics_port` probed optional font backends catching only `ImportError`, so
  an installed-but-BROKEN backend (a half-finished edit in an editable sibling
  checkout) raised straight through and took the whole SDK's import down. Both
  probes now degrade exactly as absence does.

### Documentation

- `examples/showcase/` — one runnable, contract-valid document per gap, each
  drawing the before and after side by side. `python -m examples.showcase`
  writes `.fg.yaml` and, when the engine is installed, `.svg`.
- `frameforge-render` is added to the **dev** dependency group so the showcase
  can render itself. It is deliberately NOT a runtime dependency: the SDK builds
  documents and does not render them.

### Portable closure metrics

- Added `closure_metrics()`, `FaceMetrics`, and `MetricsProvider` at the package
  root. The lazy helper uses the `frameforge-sdk[metrics]` extra and returns the
  canonical provider owned by `frameforge-fonts`.
- Added `metrics_provider=` to `measure_text`, `fit_width`, `wrap_text`,
  `text_height`, and `validate_static_rules`. One provider can now drive
  author-time sizing, static text-fit validation, and rendering.
- A provider takes precedence over host-bound `real_metrics`. Strict closure
  failures propagate; permissive providers may return `None` to retain the
  documented host/estimate fallback.
- Hardened `_metrics_port` so the portable closure module is not mistaken for
  the distinct legacy host/fontconfig provider.

### Documentation

- Added a runnable closure measurement example and migration guide.

### Deprecated forms, surfaced in the SDK's own vocabulary

- **`lint_deprecations` / `migrate_deprecations`** (`frameforge_sdk.validate`,
  re-exported from the package root). Adapters over
  `frameforge_api.deprecations` — the registry and the codemod stay in the
  contract package, because a second copy of the rules is the drift hazard the
  registry exists to remove. A `Finding` becomes an SDK `Issue`, keeping the
  registry's id as `rule_id` so a lint result joins back to
  `frameforge_api.DEPRECATIONS`, and the contract's `code` joins to the
  `deprecated-alias` advisory the engine's static validator already emits.
- Neither validates first, on purpose: two of the deprecated forms are
  *rejected* by the contract, so a lint that required a valid document could
  never report the two that matter most.
- Kept out of `validate_static_rules`, also on purpose: that answers "is this
  well-formed", and folding in "is this tidy" would start reporting issues on
  every correct document a caller has today.
- `frameforge-api` floor raised to **`>=1.2.0`**, the release that ships the
  registry and `ff-codemod`.

---

## 1.0.0 — extraction from the monorepo

First cut of the authoring SDK as a standalone distribution. Nothing in the
`frameforge` monorepo has changed yet; see [CUTOVER.md](CUTOVER.md) for the
remaining work.

- **59 of 60 SDK modules extracted** from `frameforge/src/frameforge/sdk/`,
  reproducibly, by `tooling/extract_sdk.py`. The package is a *function of
  upstream*, not a fork: `make extract-check` fails if the committed tree
  drifts, and `tests/test_extraction_fidelity.py` asserts that the declared
  rewires are the only differences from the originals.

- **`conform.py` deliberately left behind.** It is the verification surface
  (`render_pages_with_stats`, `render_html`, `assert_golden`, `page_hashes`,
  and the overflow / collision / legibility / paint reports) and the SDK's only
  eager dependency on the render engine. Every one of those calls needs real
  pixels to answer, so they stay with the engine that can measure them. The
  package root exports 323 names rather than upstream's 337.

- **The contract comes from `frameforge-api`.** `model.py`'s single accessor
  now resolves `frameforge_api.model`, so the `Document` type has one identity
  in `sys.modules` no matter which package validated it — asserted by
  `test_the_contract_comes_from_frameforge_api`.

- **Portable metrics are an optional extra.** `frameforge-sdk[metrics]`
  installs `frameforge-fonts`; `closure_metrics()` loads its exact `.fp`
  provider. The legacy `_metrics_port.py` remains only for host/fontconfig
  measurement and feature-detects that separate surface.

- **`svg_to_objects()` names its missing dependency.** Vector import lives with
  the engine, so calling it without `frameforge` installed now raises an
  ImportError that says which distribution to install, instead of surfacing a
  raw `ModuleNotFoundError` for an internal path the caller never referenced.

- **Two required runtime dependencies:** `frameforge-api` and `pyyaml`.
  `test_third_party_dependencies_are_all_declared` walks every import in the
  package and fails on a name that is not stdlib, not self, and not declared in
  `pyproject.toml` — which is how `fontTools` was caught being imported by
  `font_kern_pairs` without appearing in any dependency list.
