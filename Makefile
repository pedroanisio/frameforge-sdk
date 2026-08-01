UV ?= uv

.PHONY: help sync extract extract-check test lint audit check build clean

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

lint:  ## ruff (src/ is vendored and excluded; SDK-owned modules are not)
	$(UV) run ruff check tooling tests \
	  src/frameforge_sdk/explain.py src/frameforge_sdk/fieldsets.py

audit:  ## GATE: fail if a contract class or key is not expressible through the SDK
	$(UV) run python tooling/audit_api_coverage.py

check: extract-check lint test audit  ## every local gate

build:  ## build the wheel + sdist
	$(UV) build

clean:
	rm -rf dist build .pytest_cache .ruff_cache htmlcov .coverage
