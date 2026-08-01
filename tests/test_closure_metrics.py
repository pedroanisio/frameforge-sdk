"""Gap 01: SDK geometry and rendering can share one pinned metrics provider."""

from __future__ import annotations

import sys
from types import ModuleType

import pytest

from frameforge_sdk import (
    FaceMetrics,
    _metrics_port,
    closure_metrics,
    fit_width,
    measure_text,
    text_height,
    wrap_text,
)


class _Metrics:
    """Deterministic provider result shaped like exact closure metrics."""

    sha256 = "a" * 64

    def width(self, text: str, font_size: float) -> float:
        return len(text) * float(font_size) * 0.75


def _provider(font_family: str, _bold: bool):
    if font_family == "Missing Face":
        raise RuntimeError("Missing Face is not pinned")
    return _Metrics()


def test_measure_text_uses_provider_even_when_host_metrics_are_disabled() -> None:
    assert FaceMetrics.__name__ == "FaceMetrics"
    measured = measure_text(
        "AB",
        font_family="Closure Sans",
        font_size=20,
        real_metrics=False,
        metrics_provider=_provider,
    )

    assert measured == pytest.approx(30.0)
    assert measured != pytest.approx(2 * 20 * 0.52)


def test_provider_threads_through_fit_wrap_and_height() -> None:
    measured = measure_text(
        "AB", font_family="Closure Sans", font_size=20, metrics_provider=_provider
    )
    fitted = fit_width(
        "AB",
        font_family="Closure Sans",
        font_size=20,
        metrics_provider=_provider,
        tolerance=0.75,
    )
    lines = wrap_text(
        "AB AB",
        width=measured + 0.1,
        font_family="Closure Sans",
        font_size=20,
        metrics_provider=_provider,
    )
    height = text_height(
        "AB AB",
        width=measured + 0.1,
        font_family="Closure Sans",
        font_size=20,
        line_height=1.5,
        metrics_provider=_provider,
    )

    assert fitted == pytest.approx(measured + 0.75)
    assert lines == ["AB", "AB"]
    assert height == pytest.approx(2 * 20 * 1.5)


def test_strict_provider_does_not_silently_fall_back_to_estimates() -> None:
    with pytest.raises(RuntimeError, match="Missing Face"):
        measure_text(
            "AB",
            font_family="Missing Face",
            font_size=20,
            metrics_provider=_provider,
        )


def test_closure_metrics_is_a_lazy_optional_extra_boundary(monkeypatch) -> None:
    fake = ModuleType("frameforge_fonts")
    seen = {}

    def factory(closure_path, **options):
        seen.update(path=closure_path, options=options)
        return _provider

    fake.closure_provider = factory
    monkeypatch.setitem(sys.modules, "frameforge_fonts", fake)

    provider = closure_metrics(
        "book.fp", store_root=".font-store", strict=True, generics={"serif": "Exact Serif"}
    )

    assert provider is _provider
    assert seen == {
        "path": "book.fp",
        "options": {
            "store_root": ".font-store",
            "strict": True,
            "generics": {"serif": "Exact Serif"},
        },
    }


def test_closure_only_module_is_not_treated_as_the_legacy_host_provider() -> None:
    class ClosureOnly:
        closure_provider = object()

    assert _metrics_port._is_host_metrics_provider(ClosureOnly()) is False
