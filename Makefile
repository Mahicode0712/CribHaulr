.PHONY: api web migrate seed test lint types

api:
	uvicorn backend.main:app --reload --port 8000

web:
	npm run dev

migrate:
	alembic upgrade head

seed:
	python3 -m scripts.seed

test:
	python3 -m pytest -v
	npm test

lint:
	ruff check backend tests scripts
	npm run lint

types:
	python3 -m scripts.generate_openapi_types
