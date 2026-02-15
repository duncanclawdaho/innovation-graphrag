.PHONY: install run test

install:
	python3 -m pip install -e .

run:
	python3 -m uvicorn innovation_graphrag.api.app:app --app-dir src --reload --host 0.0.0.0 --port 8000

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v
