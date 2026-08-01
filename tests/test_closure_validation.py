"""Static validation uses the same portable metrics provider as rendering."""
from __future__ import annotations

from types import SimpleNamespace

from frameforge_sdk import validate as validation

DOCUMENT = {
    "dsl": "FrameForge",
    "version": "2.2.0",
    "title": "closure validation",
    "pages": [
        {
            "mode": "page",
            "id": "p1",
            "canvas": {"size": [200, 100], "units": "px"},
            "layers": [{"id": "content", "objects": []}],
        }
    ],
}


def test_validate_static_rules_forwards_the_metrics_provider(monkeypatch):
    seen = []
    provider = lambda _family, _bold: None  # noqa: E731

    def validate_doc(_path, **kwargs):
        seen.append(kwargs)
        return {}, [], 0

    monkeypatch.setattr(
        validation,
        "_load_tooling_validate",
        lambda: SimpleNamespace(validate_doc=validate_doc),
    )

    report = validation.validate_static_rules(
        DOCUMENT, real_metrics=False, metrics_provider=provider
    )

    assert report.ok is True
    assert seen == [
        {"text_fit": True, "real_metrics": False, "metrics_provider": provider}
    ]
