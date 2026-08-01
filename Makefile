UV ?= uv

.PHONY: help sync extract extract-check test lint check build clean

help:  ## show this help
	@grep -hE '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

sync:  ## install the dev environment
	$(UV) sync --all-groups

extract:  ## re-derive src/frameforge_sdk from the frameforge monorepo
	$(UV) run python tooling/extract_sdk.py

extract-check:  ## GATE: fail if the committed tree drifted from upstream
	$(UV) run python tooling/extract_sdk.py --check

test:  ## run the authoring + extraction-fidelity suites
	$(UV) run pytest

lint:  ## ruff (src/ is vendored and excluded; lint upstream)
	$(UV) run ruff check tooling tests

check: extract-check lint test  ## every local gate

build:  ## build the wheel + sdist
	$(UV) build

clean:
	rm -rf dist build .pytest_cache .ruff_cache htmlcov .coverage
