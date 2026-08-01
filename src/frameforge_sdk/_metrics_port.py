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

`frameforge_fonts.metrics` now owns portable closure metrics. That module is
not a host/fontconfig provider, so this port feature-detects the older surface
instead of assuming every module named ``metrics`` implements it.
"""
from __future__ import annotations


def _is_host_metrics_provider(impl) -> bool:
    """Whether ``impl`` implements the legacy host/fontconfig metrics port."""
    return (
        callable(getattr(impl, "real_metrics_enabled", None))
        and callable(getattr(impl, "measure_text", None))
        and (
            callable(getattr(impl, "resolve_font_file", None))
            or callable(getattr(impl, "_resolve_font_file", None))
        )
    )


def _load():
    """The first real advance-width provider available, else None.

    Two can supply it, and the order matters:

    1. `frameforge_fonts.metrics` — the intended long-term home, installed via
       `frameforge-sdk[metrics]`.
    2. the engine's `frameforge.rendering.infrastructure.font_metrics` — the
       implementation this module was extracted alongside. It is still the only
       working one today, and the engine calls back into this SDK for layout,
       so omitting it would silently downgrade the engine's own measurement
       from real advances to the estimate. That is a regression, not a
       degradation, and it is exactly what a "graceful fallback" is good at
       hiding.
    """
    # Both probes catch Exception, not just ImportError. This module runs at
    # IMPORT time, and an optional backend that is installed but BROKEN — a
    # half-finished edit in an editable checkout, a bad C extension, a
    # SyntaxError in a sibling package — otherwise takes the whole SDK down with
    # it. The contract of an optional accelerator is "use it if it works", so
    # anything that stops it working must degrade to the estimate, exactly as
    # absence does.
    try:
        from frameforge_fonts import metrics as impl  # type: ignore[attr-defined]
        if _is_host_metrics_provider(impl):
            return impl
    except Exception:
        pass
    try:
        from frameforge_render.infrastructure import font_metrics as impl
        return impl if _is_host_metrics_provider(impl) else None
    except Exception:
        return None


_impl = _load()

__all__ = ["available", "measure_text", "real_metrics_enabled", "resolve_font_file"]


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
    resolve = getattr(_impl, "resolve_font_file", None) or _impl._resolve_font_file
    return resolve(font_family, bold)
