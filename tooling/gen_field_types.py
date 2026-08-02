#!/usr/bin/env python3
"""gen_field_types.py — name every contract key, from the contract itself.

WHY A GENERATOR AND NOT A HAND-WRITTEN MODULE
---------------------------------------------
`tooling/audit_api_coverage.py` measures how much of the FrameForge contract the
SDK *names* in its own source. The answer was 277 keys named nowhere: every
builder ends in `**fields: Any`, so the whole contract is reachable and none of
it completes in an editor, and a typo is caught at `build()` rather than where
it was typed. Evans, *Domain-Driven Design* ch. 10: "Type names, method names,
and argument names all combine to form an INTENTION-REVEALING INTERFACE." A
`**fields: Any` bag supplies none of the three.

`fieldsets.py` named four of those classes by hand, and its own docstring says
why that is the dangerous option: "A hand-written mirror of a contract class is
exactly the kind of thing that [drifts]". So all 125 of them are GENERATED from
the contract, and `tests/test_field_types.py` fails the build the moment the
committed file and a fresh generation disagree — the same discipline
`extract_sdk.py --check` applies to the vendored package.

`audit_api_coverage.py` now reports `unnamed 0`, and `--strict` passes.

WHAT IT EMITS
-------------
`src/frameforge_sdk/_fieldtypes.py`: one `total=False` `TypedDict` per authorable
contract class, plus the roster as data. It is the vocabulary an annotation
refers to::

    def rect(self, **fields: Unpack[RectFields]) -> Obj: ...

`Unpack` (PEP 692) is a typing-time construct, so the generated module imports
nothing but `typing` and costs nothing at import. `typing_extensions` is NOT a
runtime dependency of this package — `tests/test_extraction_fidelity.py` holds
the required surface to pydantic + pyyaml + stdlib — so annotation sites import
`typing.Unpack` (3.11+) under `TYPE_CHECKING` instead.

WHAT IT DELIBERATELY DOES NOT DO
--------------------------------
It does not reproduce the contract's value types. Rendering
`Union[str, Style, None]` here would mean importing the contract at runtime,
which is exactly the cost this module exists to avoid; the contract itself still
checks every value at `build()`. Scalars that ARE simple (`Optional[str]`,
`Optional[bool]`, `Optional[int]`, `Optional[float]`) are rendered precisely;
everything else is `Any`. The guarantee is over KEYS: a name
that is not in the contract is rejected, and a name that is in the contract
completes.

Usage:
    python tooling/gen_field_types.py            # write the module
    python tooling/gen_field_types.py --check    # exit non-zero on drift
"""
from __future__ import annotations

import argparse
import keyword
import sys
import typing
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DEST = HERE / "src" / "frameforge_sdk" / "_fieldtypes.py"

#: `Optional[X]` renderings that are safe to reproduce without importing the
#: contract. Everything else becomes `Any` — see the module docstring.
_SIMPLE = {str: "str", bool: "bool", int: "int", float: "float"}


def _contract():
    sys.path.insert(0, str(HERE / "src"))
    from frameforge_sdk.model import model_module

    return model_module()


def contract_classes() -> tuple[str, ...]:
    """Every class the contract exports, sorted.

    Deliberately EVERY model, not just the ``type``-discriminated object types.
    The first cut named only those, and `audit_api_coverage.py` promptly showed
    what that leaves behind: 86 keys still unnamed, 48 of them on ``Style``
    alone — the single bag an author touches most, reached as a nested value
    rather than as a top-level object. A key is no less unnamed for living one
    level down.

    Reading the contract's own exports means no hand-kept list of class names
    can fall behind it.
    """
    import pydantic

    contract = _contract()
    return tuple(sorted(
        name for name in dir(contract)
        if not name.startswith("_")
        and isinstance(getattr(contract, name), type)
        and issubclass(getattr(contract, name), pydantic.BaseModel)
        and getattr(contract, name).model_fields
    ))


def _render_annotation(annotation: object) -> str:
    """`Optional[str]` -> `str`; anything with real contract types -> `Any`."""
    args = [a for a in typing.get_args(annotation) if a is not type(None)]
    if len(args) == 1 and args[0] in _SIMPLE:
        return _SIMPLE[args[0]]
    if annotation in _SIMPLE:
        return _SIMPLE[annotation]  # type: ignore[index]
    return "Any"


def render() -> str:
    """The full text of `_fieldtypes.py`."""
    contract = _contract()
    classes = contract_classes()
    out: list[str] = [
        '"""Every authorable contract key, named — GENERATED, do not edit.',
        "",
        "Written by ``tooling/gen_field_types.py`` from the ``frameforge-api``",
        "contract; ``tests/test_field_types.py`` fails if this file and a fresh",
        "generation disagree. Regenerate with::",
        "",
        "    python tooling/gen_field_types.py",
        "",
        "These are the `Unpack` (PEP 692) vocabulary behind the SDK's ``**fields``",
        "bags: a key that is not in the contract is rejected by a type checker where",
        "it is typed, and a key that IS in the contract completes in an editor.",
        "",
        "Values are typed only where the contract's own type is a plain scalar; the",
        "rest are ``Any``, because reproducing them would mean importing the contract",
        "at runtime. The contract still checks every value at ``build()``.",
        "",
        "Note on aliases: keys are the contract's FIELD names. Where a field is",
        "aliased (``Line.from_`` is authored as ``from``), the contract accepts the",
        "field name too, so ``from_=[0, 0]`` both type-checks and validates.",
        '"""',
        "from __future__ import annotations",
        "",
        "from typing import Any, TypedDict",
        "",
        '__all__ = [',
    ]
    out += [f'    "{name}Fields",' for name in classes]
    out += ['    "FIELD_TYPES",', '    "NAMED_KEYS",', '    "unnamed_keys",', "]", ""]

    for name in classes:
        fields = getattr(contract, name).model_fields
        keys = sorted(fields)
        if all(key.isidentifier() and not keyword.iskeyword(key) for key in keys):
            out += ["", f"class {name}Fields(TypedDict, total=False):",
                    f'    """Keys of the contract\'s ``{name}``."""', ""]
            for key in keys:
                out.append(f"    {key}: {_render_annotation(fields[key].annotation)}")
            out.append("")
        else:
            # A field named for a Python keyword cannot use the class syntax.
            # The functional form is not a style choice; it is the only spelling
            # that compiles, so the generator picks it rather than the contract
            # having to avoid a legal key name.
            out += ["", f'{name}Fields = TypedDict("{name}Fields", {{']
            for key in keys:
                out.append(f'    "{key}": {_render_annotation(fields[key].annotation)},')
            out += ["}, total=False)",
                    f'"""Keys of the contract\'s ``{name}``."""', ""]

    out += ["", "#: Contract class name -> the TypedDict naming its keys.",
            "FIELD_TYPES: dict[str, type] = {"]
    out += [f'    "{name}": {name}Fields,' for name in classes]
    out += ["}", "", "#: Contract class name -> its keys, sorted. The roster as data, for a doc",
            "#: generator or an MCP server advertising what it can set.",
            "NAMED_KEYS: dict[str, tuple[str, ...]] = {"]
    for name in classes:
        keys = ", ".join(f'"{k}"' for k in sorted(getattr(contract, name).model_fields))
        out.append(f'    "{name}": ({keys},),')
    out += ["}", "", "", "def unnamed_keys() -> tuple[tuple[str, str], ...]:",
            '    """Contract keys this module fails to name, as ``(class, key)`` pairs.',
            "",
            "    The number `audit_api_coverage.py` put at 277. It is zero, and this",
            "    reads it from the live contract rather than asserting it from memory.",
            '    """',
            "    from frameforge_sdk.model import model_module",
            "",
            "    contract = model_module()",
            "    missing: list[tuple[str, str]] = []",
            "    for name, keys in NAMED_KEYS.items():",
            "        cls = getattr(contract, name, None)",
            "        if cls is None:",
            "            continue",
            "        missing += [(name, key) for key in cls.model_fields if key not in keys]",
            "    return tuple(sorted(missing))",
            ""]
    return "\n".join(out)


def check() -> list[str]:
    """Drift messages; empty when the committed module matches a generation."""
    fresh = render()
    if not DEST.exists():
        return [f"{DEST.relative_to(HERE)} is missing — run `python tooling/gen_field_types.py`"]
    if DEST.read_text(encoding="utf-8") != fresh:
        return [f"{DEST.relative_to(HERE)} is stale — run `python tooling/gen_field_types.py`"]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="write nothing; exit non-zero if the committed module drifted")
    args = parser.parse_args(argv)
    if args.check:
        problems = check()
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1 if problems else 0
    DEST.write_text(render(), encoding="utf-8")
    named = sum(len(keys) for keys in _named_key_counts())
    print(f"wrote {DEST.relative_to(HERE)}: "
          f"{len(contract_classes())} classes, {named} keys named")
    return 0


def _named_key_counts() -> list[tuple[str, ...]]:
    contract = _contract()
    return [tuple(getattr(contract, n).model_fields) for n in contract_classes()]


if __name__ == "__main__":
    raise SystemExit(main())
