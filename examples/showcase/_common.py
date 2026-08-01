"""Shared page furniture for the showcase documents."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from frameforge_sdk import DocumentBuilder, EngineUnavailable, serialize, validate_document

PAGE = [960.0, 620.0]
INK = "#1f2933"
MUTED = "#64748b"
RULE = "#cbd5e1"
ACCENT = "#b45309"
OUT = Path(__file__).resolve().parents[2] / "out" / "showcase"


def start(title: str, subtitle: str, gap: str) -> tuple[DocumentBuilder, Any]:
    """A titled A-landscape page, ready for panels."""
    b = DocumentBuilder(title=title, profile="diagram")
    page = b.page("p1", canvas={"size": PAGE, "units": "px"})
    page.rect([0, 0, PAGE[0], PAGE[1]], id="bg", style={"fill": "#ffffff"})
    page.text([48, 30, 860, 34], title, id="title",
              style={"font_size": 21, "color": INK, "weight": 700})
    page.text([48, 66, 860, 58], subtitle, id="subtitle",
              style={"font_size": 12.5, "color": MUTED, "line_height": 1.45})
    page.text([48, PAGE[1] - 34, 500, 16], gap, id="gap-tag",
              style={"font_size": 10, "color": ACCENT, "weight": 600})
    page.add({"type": "polyline", "points": [[48, 124], [PAGE[0] - 48, 124]],
              "stroke": RULE, "fill": "none"})
    return b, page


def panel(page: Any, *, box: list[float], label: str, note: str = "") -> list[float]:
    """Draw a labelled panel frame; return the inner box for content."""
    x, y, w, h = box
    page.rect([x, y, w, h], style={"fill": "#f8fafc", "stroke": RULE})
    page.text([x + 10, y + 8, w - 20, 16], label,
              style={"font_size": 11.5, "color": INK, "weight": 600})
    if note:
        page.text([x + 10, y + 25, w - 20, 30], note,
                  style={"font_size": 9.5, "color": MUTED, "line_height": 1.35})
    top = 46 if note else 30
    return [x + 10, y + top, w - 20, h - top - 10]


def caption(page: Any, *, box: list[float], text: str) -> None:
    page.text(box, text, style={"font_size": 9.5, "color": MUTED, "line_height": 1.4})


def render_svg(doc: Any) -> list[str]:
    """Render a document to SVG with the real engine.

    The SDK does not render — that is the seam this package exists to keep. The
    engine is a DEV dependency here, imported lazily and inside the function, so
    the showcase can prove its documents actually draw without the library ever
    gaining a render-time dependency.

    Returns one SVG string per page. Raises `EngineUnavailable` if the engine is
    not installed, so a missing engine is a clear message rather than a crash.
    """
    try:
        from frameforge_render.application.normalize import normalize_doc
        from frameforge_render.application.renderer import Renderer
    except ImportError as exc:                  # pragma: no cover - env-dependent
        raise EngineUnavailable(
            "rendering the showcase needs the engine: `uv sync --all-groups`, or "
            "`pip install frameforge-render`. The SDK itself never renders."
        ) from exc
    raw = doc.model_dump(mode="json", by_alias=True, exclude_none=True)
    normalized = normalize_doc(raw)
    renderer = Renderer(normalized, str(OUT))
    out: list[str] = []
    for page in normalized["pages"]:
        # `render_page` returns a LIST — a flowed page can spill into several.
        out.extend(renderer.render_page(page))
    return out


def finish(b: DocumentBuilder, name: str, *, svg: bool = True) -> Path:
    """Validate, write the document, and render it to SVG beside itself."""
    doc = b.build()
    validate_document(doc)                      # raises if the contract rejects it
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.fg.yaml"
    path.write_text(serialize(doc, format="yaml"), encoding="utf-8")
    if svg:
        for i, page in enumerate(render_svg(doc)):
            suffix = "" if i == 0 else f"-{i + 1}"
            (OUT / f"{name}{suffix}.svg").write_text(page, encoding="utf-8")
    return path


def dot(page: Any, x: float, y: float, r: float, fill: str) -> None:
    """A filled dot. The contract's ellipse is center/rx/ry — not a box."""
    page.add({"type": "ellipse", "center": [x, y], "rx": r, "ry": r, "fill": fill})
