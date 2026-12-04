# PanelGuard - common tasks. Works offline. Override the interpreter with: make test PY=python3
PY ?= python

.PHONY: setup world test test-common lint

setup:
	$(PY) -m pip install -r requirements/dev.txt
	$(PY) -m pip install -e . --no-deps

world:
	$(PY) scripts/build_world.py

test:
	$(PY) -m pytest -q

test-common:
	$(PY) -m pytest tests/common -q

lint:
	$(PY) -m ruff check src tests scripts
