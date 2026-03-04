.PHONY: install run test

install:
	python3 -m pip install -e .

run:
	uv run uvicorn innovation_graphrag.api.app:app --app-dir src --reload --host 0.0.0.0 --port 8000

test:
	PYTHONPATH=src uv run python -m unittest discover -s tests -v
