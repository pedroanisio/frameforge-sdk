# Cutover — what the monorepo must do

> **STATUS 2026-08-01 — THE CUTOVER IS DONE.** `src/frameforge/sdk/` is deleted
> from the monorepo, `conform.py` was relocated to `frameforge/conform.py`, and
> 294 files were codemodded onto `frameforge_sdk` / `frameforge.conform`. This
> file is kept as the record of what was decided and what it cost. Sections 1-3
> describe the seam as measured; section 4 is annotated with what actually
> happened; section 5 lists the gaps that are still open.
>
> `tooling/extract_sdk.py` and the fidelity tests that compared this tree
> against `src/frameforge/sdk/` are now historical — there is no upstream copy
> left to compare against. **This repository is the source of truth for the SDK.**

---

## 1. What the split actually is

```
frameforge-api      the contract: what a document IS          pydantic
    ^
    |
frameforge-sdk      composition: how to BUILD one             + pyyaml
    ^
    |
frameforge          the engine: render, measure, verify, MCP
```

Verified acyclic in the monorepo as it stands:

- `rendering/` does **not** import `sdk/` (one comment mentions it, no code).
- `model.py` imports nothing from `frameforge`.
- `sdk/` reaches outside itself in exactly four places, three of which are
  single lines.

## 2. The seam, as measured

| | count |
|---|---|
| modules under `src/frameforge/sdk/` | 60 |
| that reach the engine **eagerly** | 1 — `conform.py` |
| that reach it **lazily** | 1 — `io.svg_to_objects` (inside the function) |
| single-line rewires | 2 — `model.py`, `uml/_v2.py` |
| everything else | 57, pure `pydantic` + `pyyaml` + stdlib |

`conform.py` stays in the monorepo. It is the verification surface —
`render_pages_with_stats`, `render_html`, `assert_golden`, `page_hashes`, and
the `overflow`/`collision`/`legibility`/`paint` reports — and every one of them
needs to measure real pixels to answer.

## 3. The cost: 117 files, 496 call sites

Leaving `conform` behind means every consumer that imported those names from
`frameforge.sdk` must import them from wherever they land in the monorepo.

| location | files |
|---|---|
| `static/examples/` | 56 |
| `tests/` | 52 |
| `tooling/` | 5 |
| `src/frameforge/mcp/` | 3 |
| `docs/` | 1 |

By symbol:

| name | call sites |
|---|---|
| `render_page_svgs` | 220 |
| `render_pages_with_stats` | 91 |
| `render_html` | 55 |
| `overflow_report` | 31 |
| `page_hashes` | 27 |
| `collision_report` | 25 |
| `paint_report` | 17 |
| `legibility_report` | 11 |
| `assert_golden` | 11 |
| `write_golden` | 8 |

This is mechanical — a codemod, not a redesign — but it is not small, and it
lands on the public cookbook. After the cut, an example that authors *and*
verifies reads:

```python
from frameforge_sdk import DocumentBuilder        # author
from frameforge.conform import render_page_svgs   # verify
```

Two import lines where there was one. That is the real, permanent price of the
clean leaf, and it is worth stating plainly before it is paid.

## 4. Ordered plan

Each step is independently green — no step leaves the monorepo broken.

1. **Publish `frameforge-api`.** Nothing in the family is on PyPI yet, and the
   built wheel in `frameforge-api/dist/` is `2.8.2` while its `pyproject.toml`
   declares `version = "1.0.0"`. Resolve that before anything depends on a
   version range. Until then this package resolves it by path
   (`[tool.uv.sources]`, dev-only — the built wheel still declares plain
   requirements).

2. **Completed 2026-08-01: land portable closure metrics.**
   `frameforge-fonts` now owns `closure_provider()` and shaped face metrics;
   this SDK exposes it through `closure_metrics()` and `metrics_provider=` on
   every measurement helper and static validation. The host/fontconfig port is
   intentionally separate because it is not portable.

3. **Move `conform.py` to `frameforge/conform.py`** in the monorepo, importing
   `frameforge_sdk` for the model access it needs. It is the only module that
   changes home.

4. **Codemod the 117 files.** `frameforge.sdk` → `frameforge_sdk` everywhere,
   except the ten conform names, which become `frameforge.conform`. The
   monorepo's own `tooling/codemod.py` already does source rewriting of this
   shape.

5. **Add `frameforge-sdk` to the monorepo's dependencies** and delete
   `src/frameforge/sdk/`. Run `make check` — 2998 tests are the gate.

6. **Re-point the docs generators.** `docs/sdk-api.md` is generated from the
   SDK's exports; after the cut it must read `frameforge_sdk`, and the
   capability manifest must count 323 exports rather than 337.

## 5. Known gaps, honestly

- **Closed 2026-08-01 — the `[metrics]` extra is active.** Call
  `closure_metrics()` and pass the resulting provider to authoring,
  validation, and render entry points. Calls that omit a provider retain the
  historical host/estimate behavior.

- **Vendored docstrings still name monorepo paths.** Seven modules carry prose
  like ``:mod:`frameforge.model``` or
  ``:func:`frameforge.vision.infrastructure.svg_import.svg_to_objects```. The
  code is rewired; the prose is not, because rewriting it would widen the diff
  against upstream that `test_extraction_fidelity.py` depends on. Fix it
  upstream (where the prose should name the package the reader will install),
  then re-extract.

- **`svg_to_objects` ships in an authoring package but needs the engine.** It
  now fails with an actionable message naming the distribution to install. The
  alternative — leaving it behind with `conform` — was not taken because it is
  an authoring verb, not a verification one. Revisit if the error proves
  annoying in practice.

- **Nothing here is committed to git.** This directory is not yet a repository.

## 6. Verification already done

Run against the extracted tree with `frameforge` blocked at the import hook, so
the engine could not be reached even accidentally:

```
imported frameforge_sdk OK
exports: 323                       (337 upstream, minus conform's 14)
conform surface absent: OK
built + validated: Document        HEAD_VERSION 2.8.2 from frameforge_api
serialize -> yaml -> parse: round trip OK
measure_text (estimate path): 41.6
real metrics available: False
kern pairs degrade to {}: True
planar / uml / chevreul / geometry / outline / book / markdown: live
svg_to_objects: fails loudly with an actionable message
```

Package gates: `pytest` 16 passed · `ruff` clean · `uv build` produces
`frameforge_sdk-1.0.0` wheel + sdist · `extract_sdk.py --check` reports in sync
with the monorepo, 61 files.
