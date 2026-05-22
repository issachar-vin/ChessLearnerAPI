.PHONY: install lint format check seed

install:
	pip install -e ".[dev]"
	pre-commit install

lint:
	ruff check app scripts --fix
	ruff format app scripts

format: lint

check:
	ruff check app scripts
	ruff format app scripts --check

seed:
	python scripts/seed_openings.py
