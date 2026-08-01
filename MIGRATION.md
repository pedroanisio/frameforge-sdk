---
disclaimer: >
  No information within this document should be taken for granted. Verify all
  commands against your environment before relying on them.
last_verified: 2026-08-01
tool_versions:
  - tool: frameforge-sdk
    version: 1.0.0
---

# How to make SDK text geometry use a portable font closure

## Overview

Use this guide when SDK-computed boxes and rendered text can disagree because
the SDK estimates widths or resolves fonts from the host. The end state uses
one strict `.fp` provider for measurement, validation, and rendering.

## Prerequisites

1. Install `frameforge-sdk[metrics]` in the active Python environment.
2. Export a closure that contains every concrete face used by the document.
3. Identify any CSS generic families and their pinned concrete replacements.

## Steps

### Step 1: Load one provider

```python
from frameforge_sdk import closure_metrics

provider = closure_metrics(
    "book.fp",
    store_root=".frameforge-font-store",
    strict=True,
    generics={"sans-serif": "Inter"},
)
```

### Step 2: Pass the provider to author-time measurement

```python
from frameforge_sdk import fit_width, text_height, wrap_text

box_width = fit_width(
    copy, font_family="Inter", font_size=12, metrics_provider=provider)
lines = wrap_text(
    copy, width=box_width, font_family="Inter", font_size=12,
    metrics_provider=provider)
height = text_height(
    copy, width=box_width, font_family="Inter", font_size=12,
    metrics_provider=provider)
```

### Step 3: Pass the same provider to validation and rendering

```python
from frameforge_sdk import validate_static_rules
from frameforge.conform import render_pages_with_stats

report = validate_static_rules(doc, metrics_provider=provider)
svgs, stats = render_pages_with_stats(doc, metrics_provider=provider)
assert report.ok
```

## Verification

Compute each text box with the provider, render the document with the same
provider, and assert that no new `text-truncated` or layout-overflow finding is
reported. Repeat from an empty store; page hashes must remain unchanged.

## Troubleshooting

- `closure_metrics() requires the metrics extra`: reinstall the active
  environment with `frameforge-sdk[metrics]`.
- `no face in the closure satisfies ...`: add the concrete face or correct the
  generic mapping. Keep `strict=True` in CI.
- An existing `real_metrics=True` call changes after migration: remove the flag
  or leave it; `metrics_provider` has explicit precedence in either case.


---

# How to migrate the v1.1 graphics changes

## Overview

v1.1 closes six computer-graphics gaps. Five are pure additions. **Two are
behaviour changes** and are the only reason you need this section.

## 1. `ViewingPipeline.project()` now clips instead of dropping

`ViewingPipeline.project()` used to discard any vertex at or behind the camera's
near plane. On connected geometry that silently replaced the crossing with a
straight chord between the surviving vertices — geometry you never authored.

It now treats the input as a polyline and cuts each crossing segment AT the
plane.

**If you passed connected geometry** (a path, an outline, a face): you were
getting wrong output and now get correct output. No change needed.

**If you passed an unordered point cloud**, where there are no edges to
preserve, dropping was the right behaviour. Ask for it explicitly:

```python
# before v1.1 — implicit
pts = pipeline.project(cloud)

# v1.1 — same result, stated
pts = pipeline.project(cloud, mode="points")
```

`mode="polygon"` closes the chain before clipping.

## 2. `shading="gouraud"` now interpolates

`shading="gouraud"` averaged its per-vertex intensities down to one value per
face and flat-filled the polygon. That is flat shading with a smoothed normal,
not Gouraud shading, and the fill it produced was a colour string.

It now emits a **linear-gradient Paint** per face.

**To keep the previous output byte for byte**, rename the mode:

```python
scene.render(box=box, camera=cam, shading="smooth")   # was shading="gouraud"
```

`tests/test_shading.py::test_smooth_reproduces_the_legacy_gouraud_output_exactly`
pins this against a golden captured before the change.

**To adopt the new behaviour**, keep `shading="gouraud"` and check that your
consumer accepts a gradient Paint in a polyline `fill`. The contract does; a
consumer that assumed `fill` was always a string does not.

## 3. Everything else is additive

`depth_sort="average"` remains the default, so `Scene3D.render` output is
unchanged unless you opt into `"newell"`. `Scene3D.wireframe`, the `curves`
module, and the `spatial` module are new surface. `shading="flat"` is a new
alias for `"lambert"`, which is unchanged.

## Verification

```bash
uv run pytest tests/test_graphics_integration.py -q   # goldens + cross-gap paths
python -m examples.showcase --no-svg                  # one document per gap
```

---

# How to adopt the v1.1 authoring-error and named-field changes

## Overview

Nothing here requires a migration: every change is additive and the exception
type raised by `build()` is unchanged. This section says what arrives on its
own, what you have to opt into, and the one output difference to expect.

## 1. Better rejection messages arrive on their own

`build()` and `build_dict()` still raise `pydantic.ValidationError`. Existing
handlers keep working:

```python
try:
    doc.build()
except ValidationError:      # unchanged
    ...
```

What changes is that the error now carries an explanation as a PEP 678 note, so
tracebacks gain a trailing block:

```
Authored at:
my_deck.py:7 in cover_page
  unknown key 'strok_opacity' — did you mean 'stroke_opacity'?
```

If you assert on exact stderr text, that block is new. `str(exc)` is unchanged;
the note lives in `exc.__notes__`. On Python 3.10 (no `add_note`) nothing is
attached and the error is byte-identical to before.

## 2. File and line are opt-in

The suggestion works always. The `file:line` needs provenance capture, which is
off by default because it records a stack per authored node:

```python
doc = DocumentBuilder(title="deck", capture_provenance=True)
```

or set `FRAMEFORGE_SDK_PROVENANCE=1` for a process. When it is off, the report
says so instead of silently giving you less.

## 3. Replacing `**fields` bags with named fragments — optional

Existing passthrough calls keep working exactly as they did:

```python
page.rect(box, grid_span=[1, 2])                       # still fine
page.rect(box, **object_fields(grid_span=[1, 2]))      # checked at this line
```

The second form is the same dict; it just fails at the call rather than at
`build()` when you get a key or a value wrong.

## 4. `define_target()` gained `output=` and `**fields`

Purely additive — existing `font_scale`/`hide`/`padding_delta`/`adjustments`
calls are unaffected. It makes the prepress surface reachable for the first
time:

```python
doc.define_target("print", canvas="A4",
                  output=render_output(dpi=300, crop_marks=True, bleed_marks=True))
```

## Verification

```bash
make test     # 220 passed
make audit    # unnamed keys 107 (was 277); blocked 0
```
