.PHONY: install run test

install:
	python -m pip install -e .

run:
	uvicorn app:app --app-dir src --reload --host 0.0.0.0 --port 8000

test:
	python -c "from app import app; print(app.title)"
