"""Author-time text measurement for the FrameForge SDK.

These helpers answer the question an author repeatedly needs when placing text
in absolute boxes: *how wide is this string, where will it wrap, and how tall is
the wrapped block?* — so box heights can be computed instead of guessed.

When ``fontTools`` is available (install the ``metrics`` dependency-group) the
width comes from the real glyph advances of the font ``fc-match`` resolves, the
same file the rasterizer draws with — see
:mod:`frameforge.rendering.infrastructure.font_metrics`. Otherwise it falls back
to the proxy renderer's per-character ``avg`` estimate (0.52 proportional / 0.60
monospace, ×1.04 bold), so the functions are always defined and deterministic.

``font_family`` accepts either a CSS family string (``"Fira Mono, monospace"``)
or a stack list (``["Fira Mono", "DejaVu Sans Mono", "monospace"]``) — the same
shapes the builders accept — and the whole chain is handed to ``fc-match``.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Protocol, TypeAlias

from frameforge_sdk import _metrics_port as _fm

__all__ = [
    "FaceMetrics",
    "MetricsProvider",
    "closure_metrics",
    "fit_width",
    "font_kern_pairs",
    "kerned_spans",
    "measure_text",
    "text_height",
    "wrap_text",
]

FontFamily = str | Sequence[str]


class FaceMetrics(Protocol):
    """One exact face selected by a reusable metrics provider."""

    def width(self, text: str, font_size: float) -> float: ...


MetricsProvider: TypeAlias = Callable[[str, bool], FaceMetrics | None]


def closure_metrics(
    closure_path: str | Path,
    *,
    store_root: str | Path | None = None,
    strict: bool = False,
    generics: Mapping[str, str] | None = None,
) -> MetricsProvider:
    """Load a portable ``.fp`` closure as the SDK's exact metrics provider.

    This import is lazy so the core SDK remains dependency-light. Install
    ``frameforge-sdk[metrics]`` to use it. The returned provider is reusable:
    pass the same value to every author-time measurement helper and to the
    renderer's ``metrics_provider`` argument.
    """
    try:
        from frameforge_fonts import closure_provider
    except ImportError as exc:
        raise ImportError(
            "closure_metrics() requires the metrics extra: "
            "pip install 'frameforge-sdk[metrics]'"
        ) from exc
    return closure_provider(
        closure_path,
        store_root=store_root,
        strict=strict,
        generics=generics,
    )


def _chain(font_family: FontFamily) -> str:
    """Render a family (string or stack list) as a CSS font-family chain."""
    if isinstance(font_family, str):
        return font_family
    return ", ".join(str(f) for f in font_family)


def _first(font_family: FontFamily) -> str:
    """First concrete-or-generic name in the family, for the mono heuristic."""
    if isinstance(font_family, str):
        parts = [p.strip().strip("'\"") for p in font_family.split(",") if p.strip()]
        return parts[0] if parts else ""
    return str(font_family[0]) if len(font_family) else ""


def _avg(font_family: FontFamily, bold: bool) -> float:
    """Per-character advance ratio matching ``TextStyleResolver``'s estimate."""
    avg = 0.60 if "mono" in _first(font_family).lower() else 0.52
    return avg * 1.04 if bold else avg


def measure_text(
    text: str,
    *,
    font_family: FontFamily,
    font_size: float,
    bold: bool = False,
    feature_settings: str | None = None,
    variation_settings: str | None = None,
    real_metrics: bool | None = None,
    metrics_provider: MetricsProvider | None = None,
) -> float:
    """Return the rendered width of ``text`` in pixels.

    Uses the same metric mode as the renderer: deterministic ``avg`` estimates
    by default, or real font metrics when ``real_metrics=True`` (or the shared
    ``FRAMEFORGE_REAL_METRICS`` opt-in is set). Always returns a number (0.0 for
    empty text). ``feature_settings`` is accepted so
    author-time measurement has the same call surface as ``text_style``; current
    fontTools advance measurement only uses variation ``wght`` to choose the
    bold face when present.
    """
    s = str(text)
    effective_bold = bool(bold) or _variation_weight_is_bold(variation_settings)
    if metrics_provider is not None:
        metrics = metrics_provider(_chain(font_family), effective_bold)
        if metrics is not None:
            return float(metrics.width(s, float(font_size)))
    if _fm.real_metrics_enabled(real_metrics):
        real = _fm.measure_text(s, _chain(font_family), float(font_size), effective_bold)
        if real is not None:
            return real
    return len(s) * float(font_size) * _avg(font_family, effective_bold)


def fit_width(
    text: str,
    *,
    font_family: FontFamily,
    font_size: float,
    bold: bool = False,
    feature_settings: str | None = None,
    variation_settings: str | None = None,
    real_metrics: bool | None = None,
    metrics_provider: MetricsProvider | None = None,
    tolerance: float = 0.5,
) -> float:
    """Return a positioned-text box width accepted by the line breaker.

    Measurement and breaking must use the same ``real_metrics`` value and font
    stack.  The non-negative tolerance covers the renderer's half-pixel fit
    boundary and floating-point round trips through YAML/JSON.
    """
    return measure_text(
        text,
        font_family=font_family,
        font_size=font_size,
        bold=bold,
        feature_settings=feature_settings,
        variation_settings=variation_settings,
        real_metrics=real_metrics,
        metrics_provider=metrics_provider,
    ) + max(0.0, float(tolerance))


def wrap_text(
    text: str,
    *,
    width: float,
    font_family: FontFamily,
    font_size: float,
    bold: bool = False,
    feature_settings: str | None = None,
    variation_settings: str | None = None,
    real_metrics: bool | None = None,
    metrics_provider: MetricsProvider | None = None,
) -> list[str]:
    """Greedily word-wrap ``text`` to ``width`` pixels, returning the lines.

    Over-long single tokens are hard-broken so no returned line exceeds
    ``width``. A non-positive ``width`` returns the text unwrapped.
    """
    width = float(width)
    s = str(text)
    if width <= 0:
        return [s]

    def w(part: str) -> float:
        return measure_text(
            part,
            font_family=font_family,
            font_size=font_size,
            bold=bold,
            feature_settings=feature_settings,
            variation_settings=variation_settings,
            real_metrics=real_metrics,
            metrics_provider=metrics_provider,
        )

    out: list[str] = []
    cur = ""
    for word in s.split():
        while w(word) > width:                       # hard-break an over-long token
            take = 1
            while take < len(word) and w(word[: take + 1]) <= width:
                take += 1
            if cur:
                out.append(cur)
                cur = ""
            out.append(word[:take])
            word = word[take:]
            if not word:
                break
        if not word:
            continue
        cand = (cur + " " + word).strip()
        if cur and w(cand) > width:
            out.append(cur)
            cur = word
        else:
            cur = cand
    if cur:
        out.append(cur)
    return out or [""]


def text_height(
    text: str,
    *,
    width: float,
    font_family: FontFamily,
    font_size: float,
    line_height: float = 1.25,
    bold: bool = False,
    feature_settings: str | None = None,
    variation_settings: str | None = None,
    real_metrics: bool | None = None,
    metrics_provider: MetricsProvider | None = None,
) -> float:
    """Return the total height (px) of ``text`` wrapped to ``width``.

    Equals ``len(wrap_text(...)) * font_size * line_height`` — the number an
    author needs to size a text box's height to its content.
    """
    lines = wrap_text(
        text,
        width=width,
        font_family=font_family,
        font_size=font_size,
        bold=bold,
        feature_settings=feature_settings,
        variation_settings=variation_settings,
        real_metrics=real_metrics,
        metrics_provider=metrics_provider,
    )
    return len(lines) * float(font_size) * float(line_height)


def _variation_weight_is_bold(variation_settings: str | None) -> bool:
    if not variation_settings:
        return False
    match = re.search(r'["\']?wght["\']?\s+(-?\d+(?:\.\d+)?)', variation_settings)
    return bool(match and float(match.group(1)) >= 600.0)


def kerned_spans(text: str, *, pairs: dict[tuple[str, str], float],
                 style: dict | None = None) -> list[dict]:
    """``text`` as spans whose ``letter_spacing`` applies explicit kern pairs
    (AI-24 — pair kerning beyond uniform tracking, without any renderer
    support: the kern rides in grammar-native span styles).

    ``pairs`` maps ``(left, right)`` character pairs to a px adjustment
    (negative tightens). Runs without a kern boundary stay merged; ``style``
    is merged into every span that carries a kern.
    """
    if not text:
        return []
    spans: list[dict] = []
    run = ""
    for left, right in zip(text, text[1:]):
        kern = pairs.get((left, right))
        if kern:
            if run:
                spans.append({"text": run})
                run = ""
            spans.append({"text": left,
                          "style": {**(style or {}), "letter_spacing": kern}})
        else:
            run += left
    run += text[-1]
    if run:
        spans.append({"text": run})
    return spans


def font_kern_pairs(font_family: FontFamily, text: str, *,
                    font_size: float, bold: bool = False,
                    ) -> dict[tuple[str, str], float]:
    """Real kern pairs for ``text``'s adjacent characters, in px at
    ``font_size``, read from the resolved font's ``kern`` table via
    fontTools (the ``metrics`` dependency-group). Degrades to ``{}`` when
    fontTools, the font file, or the table is missing — explicit pairs via
    :func:`kerned_spans` remain the dependency-free path.
    """
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return {}
    path = _fm.resolve_font_file(_chain(font_family), bold)
    if not path:
        return {}
    try:
        font = TTFont(path, lazy=True)
        cmap = font.getBestCmap()
        upem = font["head"].unitsPerEm
        kern = font["kern"] if "kern" in font else None
        if kern is None:
            return {}
        out: dict[tuple[str, str], float] = {}
        scale = float(font_size) / float(upem)
        for left, right in set(zip(text, text[1:])):
            gl, gr = cmap.get(ord(left)), cmap.get(ord(right))
            if not gl or not gr:
                continue
            for table in kern.kernTables:
                value = getattr(table, "kernTable", {}).get((gl, gr))
                if value:
                    out[(left, right)] = value * scale
                    break
        return out
    except Exception:  # noqa: BLE001 — any malformed font degrades to no kerning
        return {}
