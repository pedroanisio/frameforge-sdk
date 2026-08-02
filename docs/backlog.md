# frameforge-sdk — backlog

Deferred work and known hazards, with the evidence that motivated each. Items
are closed by a CHANGELOG entry, not by editing this file into agreement with
itself.

The measurement referred to throughout is `make audit`
(`tooling/audit_api_coverage.py`), which walks every contract class reachable
from `Document`, writes each one through the SDK, reads it back, and reports
what the SDK can express and what it actually *names*.

---

## Open

### B-6 — `frameforge`'s mcp integration tests do not run against mcp 2.x

120 of the engine's tests fail with `'coroutine' object is not subscriptable`.
`frameforge-mcp` 2.0.0 routes every tool through `progress.offload()` — "wrap a
synchronous tool body as an async, Context-receiving, reported tool", so a slow
render can no longer block the event loop. In-process callers that did
`server.tools[name](...)` now get a coroutine back.

Scope: **test-only**. The engine's `src/` never imports `frameforge_mcp`; only
its suite does, so nothing ships broken. ~50 call sites over 16 files, 28 test
files failing. The mechanical fix is `asyncio.run(...)`, which is how mcp's own
tests drive them.

NOT DONE, deliberately. The change is breaking for in-process callers and the
word "async" appears nowhere in `frameforge-mcp`'s CHANGELOG or MIGRATION.md —
its 2.0.0 notes cover the annotation surface and filesystem confinement
instead. Until that contract is stated by its owner, 28 files of consumer churn
may be migrating to a shape that is about to gain a sync facade. Sequence: mcp
documents the in-process call contract, then the engine migrates.

### B-7 — Two packages declare a version their CHANGELOG never mentions

Same class as B-5, surfaced by the pairing gate: `frameforge` declares 2.11.0
and `frameforge-fonts` declares 0.1.0, neither with a matching release heading.
`test_the_declared_version_has_a_changelog_section` is enabled in
`frameforge-sdk`, `frameforge-render`, `frameforge-vision` and `frameforge-mcp`,
which all satisfy it; the copied file in the other repositories says where the
test would have been and why it is absent.

### B-3 — `Gradient.focal` / `.line` / `.radius` have no audit verdict

Three of 1696 keys are reported "no verdict": each is legal only in a
combination the audit's 3-key repair search does not reach (`focal` needs
`kind="radial"` plus `radius` plus a numeric `at`). They are not known to be
broken — they are unproven. Deepening the search would close this.

Evidence: `make audit -v`, "KEYS WITHOUT A VERDICT".

### B-5 — `frameforge-render` declared 1.9.0 with no 1.9.0 CHANGELOG section (CLOSED)

Its newest release heading is `## [1.8.0]`, and `[Unreleased]` holds fixes made
*after* 1.9.0 shipped (commit `d8b0397`), so the 1.9.0 notes were never written.
Retitling `[Unreleased]` would be wrong — it is not that work.

**CLOSED** by writing a `[1.9.0]` section that records the release commit
(`d8b0397`) and says plainly that it is a reconstructed pointer, not notes
someone wrote at the time. The pairing gate is now enabled in that repository
and passes.

---

## Hazards (not defects yet)

### H-1 — `make extract` deletes repository-owned modules not in `SDK_OWNED`

`tooling/extract_sdk.py` `main()` does `shutil.rmtree(DEST)` before writing.
Any module authored in this repository but missing from its `SDK_OWNED` set is
destroyed, not reported.

Currently unreachable — `build()` raises first because the monorepo has deleted
its `src/frameforge/sdk/`, so there is nothing to extract from. It becomes live
the moment a checkout is restored.

**The census is now complete**: `curves.py`, `spatial.py`, `explain.py`,
`fieldsets.py`, `objects.py`, `tiers.py` and `_fieldtypes.py` are all listed, so
nothing authored here is destroyed by a restored checkout (CHANGELOG 1.2.0).

What remains is the shape of the hazard rather than an instance of it: the list
is hand-kept, so the NEXT module authored here is unprotected until someone
remembers. Closing it properly means either making the rmtree path refuse to run
without an explicit `--force`, or deriving the set from "present here, absent
upstream" instead of from a constant.

A second-order gap, noted rather than fixed: `SDK_OWNED` governs which FILES
survive, while `SDK_OWNED_IMPORTS` governs what a regenerated `__init__.py`
imports. `curves` and `spatial` are in the first and not the second, so a fresh
extraction against a restored monorepo would keep the modules and drop their
root exports. Harmless today (there is nothing to extract from), and it should
be reconciled before any checkout is restored.

### H-2 — `_metrics_port.py` has drifted from the constant that generates it

The committed `src/frameforge_sdk/_metrics_port.py` imports
`frameforge_render.infrastructure.font_metrics`; the `METRICS_PORT` constant in
`tooling/extract_sdk.py` that is supposed to produce it imports
`frameforge_fonts`. They disagree, so a regeneration would silently change
which backend the SDK looks for.

Found when a syntactically broken `frameforge-render` checkout made
`import frameforge_sdk` fail outright: `_load()` caught only `ImportError`, and
a `SyntaxError` in an *optional* backend took down the whole package. The
constant has since been widened to `except Exception`; the committed file
should be reconciled with it.

---

## Closed

- **Rejections did not name the author's file** — `build()` reported the
  contract's coordinates while the authoring site was recorded by `provenance`
  and discarded. Closed by `explain.py`; see CHANGELOG 1.1.0.
- **277 contract keys had no name in the SDK** — reduced to 107 by `fieldsets`
  naming `ObjBase`, `BreakFields`, `RenderOutput` and `RenderingContract`, then
  to **0** by `tooling/gen_field_types.py`. Closes former B-1 (`Style`'s 49) and
  B-2 (the 58-key long tail) together, in the shape B-1 asked for: generated
  `TypedDict`s rather than a hand-written mirror with 110 keyword parameters —
  125 classes, 1974 keys, `make fieldtypes-check` gating the drift. `make audit`
  reports `unnamed 0` and `--strict` passes. See CHANGELOG 1.2.0.
- **An authored object could not be held or composed** — builder methods return
  the builder, so composition meant dropping to raw dicts. Closed by `objects.Obj`,
  a value closed under its own operations; see CHANGELOG 1.2.0.
- **Design diagnostics reported in the document's coordinates** — `explain` was
  wired to contract rejections only, while `validate_static_rules` and
  `lint_deprecations` answer with pointers keyed exactly like the provenance map.
  Closed by `explain_validation_report` and by `@explained` on `write`.
- **`RenderOutput` was unreachable** — `define_target()` had neither `output=`
  nor `**fields`, so crop marks, bleed, ICC profile and dpi could not be
  authored through the builder at all.
- **Unbounded and stale family pins** — five repositories fixed and gated by
  `tests/test_dependency_pins.py`; `frameforge-vision`'s lockfile was three
  contract revisions behind. See each repository's CHANGELOG. Former B-4
  (`frameforge-mcp`'s two unpinned runtime dependencies) was closed there by
  `agent-claude-opus5-9e3726bb`: it now carries `frameforge>=2.9,<3` and
  `frameforge-sdk[metrics]>=1.1,<2`, and its lockfile resolves the SDK by path.
  One stale assertion is left behind in that repository —
  `test_font_closure.py::test_default_mcp_install_includes_the_sdk_metrics_extra`
  looks for the bare string `"frameforge-sdk[metrics]"`, which the now-pinned
  spec no longer matches. Theirs to fix; noted here so it is not lost.
