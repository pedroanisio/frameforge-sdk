"""Real glyph-advance metrics — the optional `frameforge-fonts` seam.

Upstream, `sdk/metrics.py` imports `rendering.infrastructure.font_metrics`: an
fc-match + fontTools reader that answers "how wide will the rasterizer actually
draw this?", and returns ``None`` whenever fontTools, ``fc-match`` or the font
file is unavailable — in which case every caller falls back to the per-character
``avg`` estimate.

That optionality is the whole design (the core renderer stays dependency-free),
so the extracted SDK preserves it rather than promoting fontTools to a hard
dependency. With `frameforge-sdk[metrics]` installed the real measurement is
used; without it this module answers exactly as upstream answers on a machine
with no fontTools, so results are unchanged rather than degraded silently.

NOTE (extraction gap): `frameforge_fonts` currently exposes a font STORE and
harfbuzz shaping — provisioning and `shape_text` — not the fc-match/advance
reader this port needs. Until a `frameforge_fonts.metrics` module lands (a port
of the monorepo's `font_metrics.py`), the extra resolves to the estimate path.
`tests/test_metrics_port.py` pins both branches so the day it lands is a
one-line change here, not a behavioural surprise.
"""
from __future__ import annotations

try:  # frameforge-sdk[metrics]
    from frameforge_fonts import metrics as _impl  # type: ignore[attr-defined]
except ImportError:  # pragma: no cover - exercised by the absent-extra branch
    _impl = None

__all__ = ["available", "real_metrics_enabled", "measure_text", "resolve_font_file"]


def available() -> bool:
    """True when real glyph-advance measurement is installed and usable."""
    return _impl is not None


def real_metrics_enabled(value: bool | None) -> bool:
    """Whether to consult real metrics: explicit flag, else the shared env opt-in.

    Without the extra this is always False, which routes every caller to the
    ``avg`` estimate — upstream's fontTools-absent behaviour.
    """
    if _impl is None:
        return False
    return bool(_impl.real_metrics_enabled(value))


def measure_text(text: str, font_family: str, font_size: float,
                 bold: bool) -> float | None:
    """Real rendered width, or None when unavailable (caller estimates)."""
    if _impl is None:
        return None
    return _impl.measure_text(text, font_family, font_size, bold)


def resolve_font_file(font_family: str, bold: bool) -> str | None:
    """The font file fontconfig would resolve, or None when unavailable."""
    if _impl is None:
        return None
    return _impl.resolve_font_file(font_family, bold)
