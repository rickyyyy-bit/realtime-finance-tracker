.PHONY: install test lint run up down

install:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

test:
	pytest -q

lint:
	ruff check app tests

run:
	uvicorn app.main:app --reload

up:
	docker compose up --build

down:
	docker compose down -v
