"""Measure and wrap text with one portable .fp metrics provider."""
from __future__ import annotations

import argparse
import json

from frameforge_sdk import closure_metrics, fit_width, measure_text, wrap_text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("closure")
    parser.add_argument("family")
    parser.add_argument("text")
    parser.add_argument("--size", type=float, default=12.0)
    parser.add_argument("--width", type=float, default=240.0)
    parser.add_argument("--generic", action="append", default=[])
    args = parser.parse_args()

    provider = closure_metrics(
        args.closure,
        strict=True,
        generics=dict(item.split("=", 1) for item in args.generic),
    )
    measured = measure_text(
        args.text, font_family=args.family, font_size=args.size,
        metrics_provider=provider)
    print(json.dumps({
        "measured_width": measured,
        "fit_width": fit_width(
            args.text, font_family=args.family, font_size=args.size,
            metrics_provider=provider),
        "lines": wrap_text(
            args.text, width=args.width, font_family=args.family,
            font_size=args.size, metrics_provider=provider),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
