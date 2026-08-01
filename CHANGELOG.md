# frameforge-sdk — CHANGELOG

*Convention mirrors the family: version headings mark distribution releases.
The document contract this SDK authors is `frameforge_api.HEAD_VERSION`, which
moves on its own schedule and is never this number.*

---

## Unreleased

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
