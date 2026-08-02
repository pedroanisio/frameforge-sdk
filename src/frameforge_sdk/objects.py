"""The document object as a VALUE — closed under its own operations.

SDK-OWNED MODULE. Like :mod:`frameforge_sdk.explain` and
:mod:`frameforge_sdk.fieldsets` this file is authored here rather than extracted
from the monorepo; it is declared in ``tooling/extract_sdk.py`` under
``SDK_OWNED``.

WHAT PROBLEM THIS SOLVES
------------------------
Evans, *Domain-Driven Design* ch. 10, on CLOSURE OF OPERATIONS: "Where it fits,
define an operation whose return type is the same as the type of its
argument(s). […] A closed operation provides a high-level interface without
introducing any dependency on other concepts", and the property "tremendously
simplifies the interpretation of an operation, and it is easy to think about
chaining together or combining closed operations."

The SDK already had that in its geometry kernel. ``planar.union(Sequence[Ring],
Sequence[Ring]) -> list[Ring]`` is closed under rings; ``Box.inset(pad) -> Box``
is closed under boxes. Both compose freely. The layer where documents are
actually authored did not::

    def rect(self, box, **fields) -> "PageBuilder":
        return self.add({"type": "rect", "box": box, **fields})

The rect is unreachable. To inset it, restyle it, group it, or hand it to
``recolor`` you had to abandon the fluent language and hand-write a raw
``{"type": "rect", ...}`` — which is the *other* half of the same chapter:
"Stripping interfaces down to deal with nothing but primitives can impoverish
them", and "eliminating dependencies should not mean dumbing down the model by
arbitrarily reducing everything to primitives."

So the SDK had two authoring currencies: a fluent one that composed with
nothing, and a raw-dict one that was untyped and unnamed.

WHY A ``dict`` SUBCLASS AND NOT A NEW MODEL
-------------------------------------------
Because the document IS a mapping, and every existing seam already says so.
``PageBuilder._prepare_object``, ``_stamp``, ``_coerce_handles`` and
``_local_child`` all dispatch on ``isinstance(obj, dict)``; pydantic validates a
mapping; ``json``/``yaml`` serialize one. A parallel object model would have
needed a conversion at every one of those seams, and the first place someone
forgot would be a silent wrong render.

``Obj`` is therefore a ``dict`` that happens to be immutable and to have closed
operations. ``page.add(obj)`` needed no change; neither did the validator, the
serializer, or any downstream helper. The precedent is
``provenance.AuthoredDict``, which is a ``dict`` subclass for the same reason.

Immutability is what makes the closure safe: a value you can combine freely is
only safe to hand around if nobody can change it underneath you.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any

from frameforge_sdk.layout import Box

if TYPE_CHECKING:  # pragma: no cover - typing-only, no runtime dependency
    # `Unpack` (PEP 692) is stdlib from 3.11. It is imported HERE rather than
    # from `typing_extensions` on purpose: `tests/test_extraction_fidelity.py`
    # holds this package to `pydantic` + `pyyaml` + stdlib, and its docstring is
    # right that "a new name here is a packaging decision". The import never
    # executes — `from __future__ import annotations` makes every annotation a
    # string — so nothing changes at runtime on the 3.10 floor. A type checker
    # configured for 3.10 will not resolve it; point that checker at 3.11+, or
    # add `typing_extensions` to a typing extra and declare it in the gate.
    from typing import Unpack

    from frameforge_sdk._fieldtypes import (
        CircleFields,
        EllipseFields,
        GroupFields,
        ImageFields,
        LineFields,
        PathFields,
        PolylineFields,
        RectFields,
        TextFields,
    )

__all__ = ["Obj", "as_obj"]

#: Keys a group produced by :meth:`Obj.group` carries when it is nothing but a
#: container. Adding to such a group flattens; adding to one that carries an
#: ``id`` or any other field nests, because that group is a thing in the
#: document and absorbing into it would change what its id refers to.
_PLAIN_GROUP_KEYS = frozenset({"type", "children"})

_IMMUTABLE = (
    "Obj is immutable — it is a value, not a record. Use a closed operation "
    "({hint}) to derive a new one."
)


class Obj(dict):
    """One FrameForge document object, as an immutable value.

    ``Obj`` is a ``dict`` — ``isinstance(obj, dict)`` is true, ``{**obj}``
    works, it compares equal to the plain mapping it mirrors, and it passes
    through every builder, validator and serializer that already accepted a
    dict. What it adds is a set of operations that are *closed*: each one takes
    an ``Obj`` (plus primitives) and returns an ``Obj``, so authoring reads as
    one expression instead of a sequence of dict surgeries::

        banner = (Obj.rect(box=[0, 0, 1280, 96])
                  .styled(fill="#0E0F11")
                  .named("banner"))
        page.add(banner + Obj.text(box=[64, 24, 800, 48], text="Q3 results"))

    Mutating it raises ``TypeError``; every derivation is a new value.
    """

    __slots__ = ()

    # ---- construction ----------------------------------------------------- #
    def __init__(self, data: Mapping[str, Any] | None = None, /, **fields: Any) -> None:
        merged: dict[str, Any] = {**(dict(data) if data is not None else {}), **fields}
        if "children" in merged:
            merged["children"] = [as_obj(c) for c in merged["children"]]
        dict.__init__(self, merged)

    @classmethod
    def of(cls, type: str, **fields: Any) -> Obj:
        """Build an object of ``type``.

        The general constructor. Prefer the named ones below where one exists —
        they carry the contract's own key names, so an editor completes them and
        a type checker rejects a typo where it is typed.
        """
        if not type:
            raise ValueError("an object needs a non-empty type (e.g. Obj.of('rect'))")
        return cls({"type": type, **fields})

    # -- named constructors: the contract's keys, named (see `_fieldtypes`) --- #
    @classmethod
    def rect(cls, **fields: Unpack[RectFields]) -> Obj:
        """A rectangle. Keys are ``Rect``'s, completed and checked."""
        return cls.of("rect", **fields)

    @classmethod
    def text(cls, **fields: Unpack[TextFields]) -> Obj:
        """A text object. Keys are ``Text``'s."""
        return cls.of("text", **fields)

    @classmethod
    def ellipse(cls, **fields: Unpack[EllipseFields]) -> Obj:
        """An ellipse. Keys are ``Ellipse``'s."""
        return cls.of("ellipse", **fields)

    @classmethod
    def circle(cls, **fields: Unpack[CircleFields]) -> Obj:
        """A circle. Keys are ``Circle``'s."""
        return cls.of("circle", **fields)

    @classmethod
    def line(cls, **fields: Unpack[LineFields]) -> Obj:
        """A line. Keys are ``Line``'s (note ``from``/``to`` need ``**{...}``)."""
        return cls.of("line", **fields)

    @classmethod
    def polyline(cls, **fields: Unpack[PolylineFields]) -> Obj:
        """A polyline. Keys are ``Polyline``'s."""
        return cls.of("polyline", **fields)

    @classmethod
    def path(cls, **fields: Unpack[PathFields]) -> Obj:
        """A path. Keys are ``Path``'s."""
        return cls.of("path", **fields)

    @classmethod
    def image(cls, **fields: Unpack[ImageFields]) -> Obj:
        """An image. Keys are ``Image``'s."""
        return cls.of("image", **fields)

    @classmethod
    def group(
        cls,
        *objects: Mapping[str, Any],
        box: Sequence[float] | Box | None = None,
        **fields: Unpack[GroupFields],
    ) -> Obj:
        """A group of ``objects``, flat. The n-ary form of :meth:`__add__`."""
        if not objects:
            raise ValueError("a group needs at least one object")
        out: dict[str, Any] = {"type": "group", "children": [as_obj(o) for o in objects]}
        if box is not None:
            out["box"] = _box_list(box)
        out.update(fields)
        return cls(out)

    # ---- closed operations ------------------------------------------------ #
    def with_(self, **fields: Any) -> Obj:
        """This object with ``fields`` merged over it."""
        return Obj({**self, **fields})

    def without(self, *keys: str) -> Obj:
        """This object with ``keys`` removed. Absent keys are not an error."""
        return Obj({k: v for k, v in self.items() if k not in keys})

    def at(self, box: Sequence[float] | Box) -> Obj:
        """This object placed at ``box``.

        Accepts a :class:`~frameforge_sdk.layout.Box` or any ``[x, y, w, h]``
        sequence, and always stores a plain list: the document is JSON, so a
        ``Box`` may not leak into the serialized tree.
        """
        return self.with_(box=_box_list(box))

    def move(self, dx: float = 0.0, dy: float = 0.0) -> Obj:
        """This object translated. Spelled as :meth:`Box.move` is."""
        current = self.box
        if current is None:
            raise ValueError("move() needs a box; this object has none")
        return self.at(current.move(dx, dy))

    def styled(self, style: Mapping[str, Any] | None = None, **style_fields: Any) -> Obj:
        """This object with ``style`` merged into its own.

        The nested mapping is copied, never aliased — two objects sharing one
        mutable style dict is exactly the aliasing bug a value type exists to
        prevent.
        """
        current = self.get("style")
        merged: dict[str, Any] = dict(current) if isinstance(current, Mapping) else {}
        if style is not None:
            merged.update(style)
        merged.update(style_fields)
        return self.with_(style=merged)

    def named(self, id: str) -> Obj:
        """This object with an ``id``, so the document can refer to it."""
        return self.with_(id=id)

    def grouped_with(
        self,
        *others: Mapping[str, Any],
        box: Sequence[float] | Box | None = None,
        **fields: Any,
    ) -> Obj:
        """This object grouped with ``others``.

        If the receiver is an anonymous plain group — one carrying nothing but
        ``type`` and ``children`` — the result absorbs into it rather than
        nesting, so ``a + b + c`` is the flat three-child group an author means.
        A group with an ``id`` (or any other field) nests instead: it is
        addressable, and quietly absorbing into it would change what that id
        refers to.
        """
        if self._is_plain_group() and box is None and not fields:
            return Obj.group(*self.children, *others)
        return Obj.group(self, *others, box=box, **fields)

    def __add__(self, other: Mapping[str, Any]) -> Obj:
        """``Obj + Obj -> Obj``. The operator form of :meth:`grouped_with`."""
        if not isinstance(other, Mapping):
            return NotImplemented
        return self.grouped_with(other)

    def copy(self) -> Obj:
        """A copy, still an ``Obj`` — ``dict.copy`` would escape the set."""
        return Obj(self)

    # ---- queries: side-effect-free, in the closed vocabulary --------------- #
    @property
    def type(self) -> str | None:
        """The object's contract type, e.g. ``"rect"``."""
        value = self.get("type")
        return value if isinstance(value, str) else None

    @property
    def id(self) -> str | None:
        """The object's id, or ``None`` when it is anonymous."""
        value = self.get("id")
        return value if isinstance(value, str) else None

    @property
    def box(self) -> Box | None:
        """The object's box as a :class:`~frameforge_sdk.layout.Box`, or ``None``.

        Answering in ``Box`` rather than a raw list is the same contour choice
        ``Box.center`` makes: a query hands back a value you can keep composing
        with, not four floats you have to re-wrap.
        """
        value = self.get("box")
        if isinstance(value, Box):
            return value
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes)) and len(value) >= 4:
            return Box.from_xywh(value)
        return None

    @property
    def children(self) -> tuple[Obj, ...]:
        """This object's children, as ``Obj``s. Empty for a leaf."""
        value = self.get("children")
        if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
            return ()
        return tuple(as_obj(child) for child in value)

    def _is_plain_group(self) -> bool:
        return self.type == "group" and set(self) <= _PLAIN_GROUP_KEYS

    # ---- immutability ----------------------------------------------------- #
    def __setitem__(self, key: str, value: Any) -> None:
        raise TypeError(_IMMUTABLE.format(hint="with_"))

    def __delitem__(self, key: str) -> None:
        raise TypeError(_IMMUTABLE.format(hint="without"))

    def update(self, *args: Any, **kwargs: Any) -> None:  # type: ignore[override]
        raise TypeError(_IMMUTABLE.format(hint="with_"))

    def setdefault(self, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        raise TypeError(_IMMUTABLE.format(hint="with_"))

    def pop(self, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        raise TypeError(_IMMUTABLE.format(hint="without"))

    def popitem(self) -> Any:  # type: ignore[override]
        raise TypeError(_IMMUTABLE.format(hint="without"))

    def clear(self) -> None:  # type: ignore[override]
        raise TypeError(_IMMUTABLE.format(hint="without"))

    def __repr__(self) -> str:
        return f"Obj({dict.__repr__(self)})"


def as_obj(value: Mapping[str, Any]) -> Obj:
    """Coerce a mapping to an :class:`Obj`, passing an ``Obj`` through unchanged."""
    return value if type(value) is Obj else Obj(value)


def _box_list(box: Sequence[float] | Box) -> list[float]:
    if isinstance(box, Box):
        return box.list()
    values = list(box)
    if len(values) != 4:
        raise ValueError(f"a box is [x, y, w, h]; got {len(values)} values")
    return values


def objects(values: Iterable[Mapping[str, Any]]) -> tuple[Obj, ...]:
    """Coerce many mappings at once — e.g. the output of a chart or a widget."""
    return tuple(as_obj(v) for v in values)
