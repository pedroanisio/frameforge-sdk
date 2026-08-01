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

### B-1 — `Style`'s 49 unnamed keys

`style.Style` is the largest single cluster left after the `fieldsets` work:
49 of its 110 keys (`background_*`, `align_to_baseline`, the CSS-ish surface)
are reachable only through `**fields`.

Deliberately **not** mirrored the way `ObjBase` was. A `style_fields()` with
110 keyword parameters is a large hand-written mirror of a class that tracks
CSS, so it would carry the highest drift risk of anything here for the least
structural gain — `Style` is one class, not a key inherited by 35 of them.

Better shapes, if this is picked up:

- a `TypedDict` for editor completion without 110 runtime parameters;
- generation from the contract at build time rather than by hand.

Evidence: `make audit -v`, "UNNAMED KEYS".

### B-2 — Long tail of unnamed keys (58, outside `Style`)

`shapes.Star` (5), `style.Shadow` (3), `style.FilterFn` (3), `page.PageMargin`
(3), `content.GenerativeObject` (3), then singletons. No cluster large enough
to justify a mirror on its own; worth revisiting only if one grows.

### B-3 — `Gradient.focal` / `.line` / `.radius` have no audit verdict

Three of 1696 keys are reported "no verdict": each is legal only in a
combination the audit's 3-key repair search does not reach (`focal` needs
`kind="radial"` plus `radius` plus a numeric `at`). They are not known to be
broken — they are unproven. Deepening the search would close this.

Evidence: `make audit -v`, "KEYS WITHOUT A VERDICT".

---

## Hazards (not defects yet)

### H-1 — `make extract` deletes repository-owned modules not in `SDK_OWNED`

`tooling/extract_sdk.py` `main()` does `shutil.rmtree(DEST)` before writing.
Any module authored in this repository but missing from its `SDK_OWNED` set is
destroyed, not reported.

Currently unreachable — `build()` raises first because the monorepo has deleted
its `src/frameforge/sdk/`, so there is nothing to extract from. It becomes live
the moment a checkout is restored.

`explain.py` and `fieldsets.py` are listed. **`curves.py` and `spatial.py` are
not** — they were added by concurrent work and would be deleted. Either add
them to `SDK_OWNED` or make the rmtree path refuse to run without an explicit
`--force`.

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
  and discarded. Closed by `explain.py`; see CHANGELOG, Unreleased.
- **277 contract keys had no name in the SDK** — reduced to 107 by `fieldsets`
  naming `ObjBase`, `BreakFields`, `RenderOutput` and `RenderingContract`.
- **`RenderOutput` was unreachable** — `define_target()` had neither `output=`
  nor `**fields`, so crop marks, bleed, ICC profile and dpi could not be
  authored through the builder at all.
