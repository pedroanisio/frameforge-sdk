---
disclaimer: >
  No information within this document should be taken for granted. Verify all
  commands against your environment before relying on them.
last_verified: 2026-08-02
tool_versions:
  - tool: frameforge-sdk
    version: 1.2.0
---

# The supple surface — composing documents instead of emitting them

## Why this exists

Four measurements of the SDK's own surface, and what each one cost an author:

| measurement | value | consequence |
|---|---|---|
| public callables returning a bare mapping (`dict[str, Any]`, `Obj`, `dict[str, object]`, `list[dict[str, Any]]`) | 111 of 569 | an authored object could not be held or composed |
| `**fields: Any` sites | 214 | 277 contract keys named nowhere; a typo surfaced at `build()` |
| names in `frameforge_sdk.__all__` | 358 | one flat namespace, no entry surface |
| distinct return annotations | 134 | `Box.center` answered in `list[float]`, off the vocabulary |

The diagnosis and the vocabulary are Evans, *Domain-Driven Design* ch. 10
("Supple Design") — Intention-Revealing Interfaces, Side-Effect-Free Functions,
Conceptual Contours, Closure of Operations — with the cognitive-load half from
Lidwell, Holden & Butler, *Universal Principles of Design* 3e (§089 Hick's Law,
§147 Progressive Disclosure).

The encouraging part was that the SDK already demonstrated the pattern it was
missing. `planar.union(Sequence[Ring], Sequence[Ring]) -> list[Ring]` is closed
under rings; `Box.inset(pad) -> Box` is closed under boxes. Both compose freely.
This work propagates that discipline to the object layer, the keyword bags, the
namespace, and `Box` itself.

---

## 1. `Obj` — the document object as a value

### The problem

```python
page.rect([0, 0, 1280, 96], fill="#0E0F11")   # -> PageBuilder. The rect is gone.
```

To inset that rect, restyle it, group it, or hand it to `recolor`, you had to
abandon the fluent language and hand-write `{"type": "rect", ...}`. Two authoring
currencies: a fluent one that composed with nothing, and a raw-dict one that was
untyped and unnamed.

### The shape

`Obj` is an **immutable `dict`** whose operations are closed — each takes an
`Obj` (plus primitives) and returns an `Obj`.

```python
from frameforge_sdk.objects import Obj

banner = (Obj.rect(box=[0, 0, 1280, 96])
          .styled(fill="#0E0F11", stroke="#C2410C")
          .named("banner"))

page.add(banner + Obj.text(box=[64, 24, 800, 48], text="Q3 results"))
```

| operation | meaning |
|---|---|
| `Obj.of(type, **fields)` | the general constructor |
| `Obj.rect/text/ellipse/circle/line/polyline/path/image(**fields)` | named constructors carrying the contract's own keys (see §2) |
| `Obj.group(*objs, box=None, **fields)` | a flat group; the n-ary form of `+` |
| `.with_(**fields)` / `.without(*keys)` | merge / drop keys |
| `.at(box)` | place; accepts a `Box` or any `[x, y, w, h]` |
| `.move(dx, dy)` | translate (spelled as `Box.move` is) |
| `.styled(style=None, **style_fields)` | merge into `style`, copying the nested mapping |
| `.named(id)` | give it an id |
| `.grouped_with(*others)` / `a + b` | combine |
| `.type` `.id` `.box` `.children` | queries, answering in the closed vocabulary |

`.box` answers with a `Box`, not a list. `.children` answers with `Obj`s, not
raw dicts. Mutating an `Obj` raises `TypeError`.

### The grouping rule

`a + b` makes a two-child group. Adding to an **anonymous plain** group (one
carrying nothing but `type` and `children`) absorbs, so `a + b + c` is the flat
three-child group an author means. Adding to a group that carries an `id` — or
any other field — **nests** instead: that group is addressable, and quietly
absorbing into it would change what its id refers to.

```python
Obj.group(a, b) + c                      # -> group(a, b, c)
Obj.group(a, b).named("panel") + c       # -> group(group(a, b), c)
```

### Why a `dict` subclass

The document *is* a mapping, and every existing seam says so:
`PageBuilder._prepare_object`, `_stamp`, `_coerce_handles` and `_local_child`
all dispatch on `isinstance(obj, dict)`; pydantic validates a mapping; JSON and
YAML serialize one. A parallel object model would have needed a conversion at
each of those seams, and the first place someone forgot would be a silent wrong
render. The precedent is `provenance.AuthoredDict`, a `dict` subclass for the
same reason.

Consequences, each covered by a test in `tests/test_supple_integration.py`: an
`Obj` passes through `page.add`, `page.extend`, `stack.add/extend`, `expand()`,
`validate_document()`, `recolor()`, provenance capture, and both serializers —
and never leaks into the serialized tree, because the builder normalises it to a
plain dict on the way in.

Interop for the 111 helpers that still return raw mappings:

```python
from frameforge_sdk.objects import as_obj, objects

card = as_obj(widget_output).named("kpi")     # one
cards = objects(chart.render(box))            # many
```

---

## 2. `_fieldtypes` — every contract key, named

`tooling/audit_api_coverage.py` measured 277 contract keys reachable only by
spelling them into a `**fields: Any` bag. `fieldsets.py` named four classes by
hand; its own docstring says why that is the dangerous option ("a hand-written
mirror of a contract class is exactly the kind of thing that drifts").

So all **125** contract classes — **1974 keys** — are generated:

```bash
python tooling/gen_field_types.py            # write src/frameforge_sdk/_fieldtypes.py
python tooling/gen_field_types.py --check    # exit non-zero on drift
```

`tests/test_field_types.py` fails the build the moment the committed module and
a fresh generation disagree — the same discipline `extract_sdk.py --check`
applies to the vendored package. **`audit_api_coverage.py` now reports
`unnamed 0`, and `--strict` passes.**

Use them as the `Unpack` (PEP 692) vocabulary behind a `**fields` bag:

```python
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import Unpack                      # 3.11+; see the caveat below
    from frameforge_sdk._fieldtypes import RectFields

def banner(**fields: "Unpack[RectFields]") -> Obj:
    return Obj.rect(**fields)
```

or as data, for a doc generator or an MCP server advertising what it can set:

```python
from frameforge_sdk import _fieldtypes
_fieldtypes.NAMED_KEYS["Rect"]        # ('appearance', 'bind', 'box', ...)
_fieldtypes.FIELD_TYPES["Style"]      # the TypedDict itself
_fieldtypes.unnamed_keys()            # () — read from the live contract
```

**Value types.** Only plain scalars are reproduced (`Optional[str]`,
`Optional[bool]`, `Optional[int]`, `Optional[float]`); everything else is `Any`.
Rendering `Union[str, Style, None]` would mean importing the contract at runtime,
which is the cost this module exists to avoid. The guarantee is over **keys**: a
name not in the contract is rejected where it is typed, and a name in the
contract completes. Values are still checked by the contract at `build()`.

**Aliases.** Keys are the contract's *field* names. Where a field is aliased
(`Line.from_` is authored as `from`), the contract sets `populate_by_name`, so
`from_=[0, 0]` both type-checks and validates. There is a test for that claim.

**The 3.10 caveat.** `Unpack` is stdlib from 3.11. The usual idiom
(`from typing_extensions import Unpack`) is deliberately *not* used:
`tests/test_extraction_fidelity.py::test_third_party_dependencies_are_all_declared`
holds this package's required surface to pydantic + pyyaml + stdlib, and it is
right that "a new name here is a packaging decision". The import lives under
`TYPE_CHECKING` and never executes, so the 3.10 runtime floor is unaffected; a
type checker configured for 3.10 will not resolve it. Point that checker at
3.11+, or declare `typing_extensions` in a typing extra and add it to the gate's
allowlist.

---

## 3. `tiers` — the surface in layers

358 names in one flat namespace is Hick's Law working against you. The SDK
already *had* a taxonomy — the MCP guide teaches by module, the README groups by
area — but neither was readable by a program, so neither could be tested or
published.

```python
from frameforge_sdk import tiers

tiers.CORE                  # 44 names: the entry surface, budgeted at 48
tiers.MODULES["planar"]     # 'The planar kernel: booleans, offsets, path surgery, fill regions.'
tiers.PLUMBING              # modules with no author-facing capability of their own
tiers.tier_of("union")      # 'module:planar'
tiers.tier_of("Box")        # 'core' — core wins when a name is both
tiers.describe()            # the whole taxonomy, JSON-safe
```

`tests/test_namespace_tiers.py` holds it **bidirectional**: every importable
public module is either a declared capability or declared plumbing, so a module
added tomorrow fails the gate until someone classifies it. `CORE_BUDGET = 48`
makes growing the entry surface a decision rather than a drift.

**This does not narrow `__all__`.** Removing ~300 names from the top level is a
breaking change and belongs with its CHANGELOG and MIGRATION entries; this
declares and tests the target so that change becomes mechanical. Until then the
flat namespace still works and this is the map through it.

---

## 4. `Box` — closed, and answering in the vocabulary

`Box.inset` and `Box.grid` were already closed. `Box.center` was not:

```python
box.center            # was list[float] -> now Vec2
box.corners()         # new: (Vec2, Vec2, Vec2, Vec2), clockwise from the origin
box.scaled(sx, sy=None)
box.union(other)              # smallest box containing both
box.intersection(other)       # the overlap, or None
box.split_x(t) / split_y(t)   # -> (Box, Box)
```

`move`, `resize`, `inset`, `row`, `column`, `grid` are unchanged — the new
operations use the existing vocabulary rather than adding synonyms, which is the
same principle (conceptual contours) that motivated the change.

`intersection` returns `None` rather than a zero or negative box: an empty
overlap is not a region, and returning one that reads as a region is how a
layout bug gets painted instead of raised. Boxes that merely share an edge do
not overlap.

`Box` remains a `Sequence[float]`, so every `[x, y, w, h]` call site is
untouched: `list(box)`, `box[2]`, `x, y, w, h = box` and `page.rect(box)` all
behave exactly as before.

### `Box.center` answers in `Vec2` — additively

`Box.center` returned `list[float]` and now returns `Vec2`, so the answer
composes: `box.center + Vec2(1, 1)` works, and `box.corners()` feeds the geometry
kernel directly.

That would have been a breaking change on its own — and four sibling
distributions pin `frameforge-sdk>=1.0,<2`, so it would have cost a major bump
for a property with no in-tree callers. Instead `Vec2` and `Vec3` gained the
sequence protocol they conceptually already had (the SDK accepts a point
anywhere it accepts an `[x, y]` sequence, and `_v3(p)` has always relied on it).
So every existing spelling keeps working:

```python
cx, cy = box.center      # unpacks
box.center[0]            # indexes
len(box.center)          # 2
list(box.center)         # [50.0, 25.0]
```

The one residual difference is equality against a literal list —
`box.center == [50, 25]` is now `False`; use `Vec2(50, 25)` or
`list(box.center)`. That form appears in test assertions rather than document
code, and there were no `Box.center` call sites in this repository at all.

---

## 5. Diagnostics that name your file — for design, not just the contract

v1.1 taught contract rejections to say `my_deck.py:41 in cover_page`. The join it
built — `provenance_map()` is keyed by JSON pointer — serves the other reporter
just as well: `validate_static_rules` (the engine's rules, text fit, collisions)
and `lint_deprecations` (retired spellings) both answer with a `ValidationReport`
whose every `Issue` carries a pointer.

```python
from frameforge_sdk import explain_validation_report, lint_deprecations

report = lint_deprecations(doc.build_dict())
explained = explain_validation_report(report, doc.provenance_map())
print(explained.format())
# my_deck.py:41 in cover_page
#   [info] deprecated-alias-circle: circle is an ellipse with rx == ry — use `ellipse`
```

`ExplainedReport` carries `problems` (each a `DesignProblem` with `rule_id`,
`severity`, `path`, `message`, `site`), the report's `ok`, and
`.errors`/`.warnings`/`.notices` split by severity — named separately because a
deprecation advisory and a rule violation call for different responses.
`.to_dict()` is JSON-safe for an MCP server.

End to end, `write(fail_on_error=True)` attaches the same explanation to its
`StaticValidationError` as a PEP 678 note. The `@explained` decorator now covers
`build`, `build_dict` and `write`, and handles both kinds of "no" — because an
author does not experience them as different problems.

As in v1.1, file and line need `DocumentBuilder(capture_provenance=True)` or
`FRAMEFORGE_SDK_PROVENANCE=1`. Without them every issue is still reported, with
its JSON pointer standing in, and the report names the switch rather than
silently giving you the weaker version.

---

## Where each piece is wired

| surface | what it exposes |
|---|---|
| `frameforge_sdk` root | `Obj`, `as_obj`, `objects`, `tiers`, `DesignProblem`, `ExplainedReport`, `explain_validation_report` |
| `tiers.CORE` | `Obj` and `explain_validation_report` join the 46-name entry surface |
| `extract_sdk.py` | `SDK_OWNED` covers `objects.py`, `tiers.py`, `_fieldtypes.py`; `write` joins the `@explained` rewrite |
| `Makefile` | `make fieldtypes`, `make fieldtypes-check` (in `make check`), lint covers the new modules |
| MCP guide | `frameforge_sdk.objects`, `.tiers` and `._fieldtypes` entries, so an MCP client can see them |
| README / CHANGELOG / MIGRATION | usage, the 1.2.0 entry, and the `Box.center` note |

---

## Verification

```bash
make check                                      # extract-check, fieldtypes-check, lint, test, audit
uv run pytest                                   # 672 passed, 8 skipped (whole repo)
uv run python tooling/gen_field_types.py --check
uv run python tooling/audit_api_coverage.py --strict     # unnamed 0
uv run python -m examples.supple_surface        # writes supple-surface.fg.yaml
```

Two `make check` steps fail for reasons that predate this work and are unrelated
to it, both verified at HEAD:

- `make extract-check` — the monorepo's `src/frameforge/sdk/` no longer exists,
  so there is nothing to compare against. The test-suite form of the same gate
  skips rather than failing, and `tests/test_extraction_fidelity.py` still holds
  the rewrite rules against the committed tree.
- `make lint` — one `RUF059` in `tests/test_deprecations.py`, untouched here.

