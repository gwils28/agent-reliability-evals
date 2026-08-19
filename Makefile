# Common entry points. Every target runs inside the uv-managed environment.
PY := uv run
LANGS := fr en

.PHONY: install check lint format test eval eval-degraded shared docs docs-fr docs-en site preview parity clean

install:            ## Install runtime and dev dependencies
	uv sync

lint:               ## Static checks (ruff)
	$(PY) ruff check src tests scripts
	$(PY) ruff format --check src tests scripts

format:             ## Auto-format the code
	$(PY) ruff format src tests scripts
	$(PY) ruff check --fix src tests scripts

test:               ## Unit tests and the offline eval gate
	$(PY) pytest

check: lint test    ## Everything CI runs before the docs build

eval:               ## Run the offline harness on the golden set (replays the judge cache)
	$(PY) agent-evals run

eval-degraded:      ## Same run with degraded answers: must exit non-zero
	$(PY) agent-evals run --degrade 4 || echo "exit code $$? (expected non-zero)"

shared:             ## Copy shared assets into each language project
	@for l in $(LANGS); do mkdir -p src/$$l/shared && cp -r src/shared/* src/$$l/shared/; done

docs-fr: shared     ## Render the French site into fr/
	QUARTO_PYTHON=$(CURDIR)/.venv/bin/python quarto render src/fr

docs-en: shared     ## Render the English site into en/
	QUARTO_PYTHON=$(CURDIR)/.venv/bin/python quarto render src/en

docs: docs-fr docs-en parity site   ## Render both languages and assemble _site/

site:
	rm -rf _site && mkdir -p _site && cp -r fr en _site/ && cp src/shared/root-index.html _site/index.html && touch _site/.nojekyll

parity:             ## Every FR source has an EN counterpart (and the reverse)
	$(PY) python scripts/check_parity.py

preview:
	cd _site && python3 -m http.server 8000

clean:
	rm -rf fr en _site src/*/shared src/*/.quarto src/*/_freeze
