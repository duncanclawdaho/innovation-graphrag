.PHONY: install run test

install:
	python3 -m pip install -e .

run:
	python3 -m uvicorn innovation_graphrag.api.app:app --app-dir src --reload --host 0.0.0.0 --port 8000

test:
	python3 -c "from innovation_graphrag.api.app import app; print(app.title)"
