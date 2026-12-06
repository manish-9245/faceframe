.PHONY: llms-full landing-build setup run test lint smoke docker deploy-landing clean
PY ?= python3
VENV := .venv
BIN := $(VENV)/bin

$(BIN)/faceframe: pyproject.toml
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -q -U pip
	$(BIN)/pip install -e ".[dev]"

setup: $(BIN)/faceframe  ## create .venv and install everything

run: setup  ## start faceframe at http://localhost:8000
	$(BIN)/faceframe

test: setup  ## unit tests (no models needed)
	$(BIN)/pytest -q

lint: setup
	$(BIN)/ruff check .

smoke: setup  ## end-to-end test against a running server: make smoke DIR=/path/to/photos
	$(BIN)/python scripts/smoke.py "$(DIR)"

docker:  ## build and run in Docker (CPU)
	docker compose up --build

landing-build: llms-full  ## copy shared UI assets and the installer into landing/
	mkdir -p landing/_shared && cp faceframe/web/app.css faceframe/web/mascot.js landing/_shared/ && cp scripts/install.sh landing/install.sh && $(PY) scripts/build_releases.py

deploy-landing: landing-build  ## needs CLOUDFLARE_API_TOKEN
	npx wrangler pages deploy landing --project-name faceframe --branch main

clean:
	rm -rf $(VENV) build dist *.egg-info .pytest_cache .ruff_cache

llms-full:  ## bundle README and docs into one LLM-friendly file for the landing page
	@{ cat README.md; for f in docs/how-it-works.md docs/deploy.md docs/api.md docs/faq.md docs/troubleshooting.md; do printf '\n\n---\n\n'; cat $$f; done; } > landing/llms-full.txt
