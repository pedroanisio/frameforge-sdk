# frameforge-sdk — CHANGELOG

*Convention mirrors the family: version headings mark distribution releases.
The document contract this SDK authors is `frameforge_api.HEAD_VERSION`, which
moves on its own schedule and is never this number.*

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

- **Real font metrics are an optional extra.** `_metrics_port.py` routes
  `measure_text` / `fit_width` / `wrap_text` / `kerned_spans` through
  `frameforge-fonts` when `frameforge-sdk[metrics]` is installed, and falls
  back to the per-character `avg` estimate when it is not — byte-identical to
  upstream's behaviour on a machine without fontTools. The extra is wired but
  **inert** until `frameforge_fonts.metrics` lands; `_metrics_port.available()`
  reports which path is live rather than degrading silently.

- **`svg_to_objects()` names its missing dependency.** Vector import lives with
  the engine, so calling it without `frameforge` installed now raises an
  ImportError that says which distribution to install, instead of surfacing a
  raw `ModuleNotFoundError` for an internal path the caller never referenced.

- **Two required runtime dependencies:** `frameforge-api` and `pyyaml`.
  `test_third_party_dependencies_are_all_declared` walks every import in the
  package and fails on a name that is not stdlib, not self, and not declared in
  `pyproject.toml` — which is how `fontTools` was caught being imported by
  `font_kern_pairs` without appearing in any dependency list.
