.PHONY: install lint format check test

install:
	pip install -e ".[dev]"
	pre-commit install

lint:
	ruff check app tests --fix
	ruff format app tests

format: lint

check:
	ruff check app tests
	ruff format app tests --check

test:
	pytest
