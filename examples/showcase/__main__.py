"""Build every showcase document into ``out/showcase/``."""
from __future__ import annotations

import argparse
import importlib

from frameforge_sdk import EngineUnavailable

from . import BUILDERS
from ._common import finish


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-svg", action="store_true",
                    help="write only the .fg.yaml documents (skip the engine)")
    args = ap.parse_args()
    for name, blurb in BUILDERS:
        module = importlib.import_module(f"{__package__}.{name}")
        try:
            written = finish(module.build(), name, svg=not args.no_svg)
        except EngineUnavailable as exc:
            print(f"{name}: document written, SVG skipped — {exc}")
            written = finish(module.build(), name, svg=False)
        print(f"{written}  — {blurb}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
