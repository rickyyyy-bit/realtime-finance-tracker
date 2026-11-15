.PHONY: install test lint run up down benchmark-up benchmark-steady benchmark-saturation benchmark-down

PYTHON ?= python
KAFKA_BOOTSTRAP ?= localhost:29092

install:
	$(PYTHON) -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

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

benchmark-up:
	docker compose up -d kafka

benchmark-steady:
	KAFKA_BOOTSTRAP=$(KAFKA_BOOTSTRAP) \
		EVENTS=100000 TRIALS=3 RATE=20000 bash ./scripts/benchmark-kafka.sh

benchmark-saturation:
	KAFKA_BOOTSTRAP=$(KAFKA_BOOTSTRAP) \
		EVENTS=20000 TRIALS=5 bash ./scripts/benchmark-kafka.sh

benchmark-down:
	docker compose down
