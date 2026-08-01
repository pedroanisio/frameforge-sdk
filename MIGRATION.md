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
