.PHONY: help up down restart logs backfill test lint format dbt-run dbt-test dbt-docs pdf reset clean

help:
	@echo "Bharat AQI Lakehouse - Commands:"
	@echo "  make up          - Start all docker containers in background"
	@echo "  make down        - Stop all docker containers"
	@echo "  make restart     - Restart all docker containers"
	@echo "  make logs        - Tail container logs"
	@echo "  make backfill    - Run historical data backfill (last 12 months)"
	@echo "  make test        - Run unit tests with pytest"
	@echo "  make lint        - Run ruff linter & black format check"
	@echo "  make format      - Auto-format code with black & ruff"
	@echo "  make dbt-run     - Run dbt models inside container"
	@echo "  make dbt-test    - Run dbt tests inside container"
	@echo "  make dbt-docs    - Generate dbt documentation & serve"
	@echo "  make pdf         - Compile Architecture & Workflow PDF manual"
	@echo "  make reset       - Stop containers and remove volumes (clean reset)"

up:
	docker compose up -d --build

down:
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f

backfill:
	docker compose exec airflow-scheduler airflow dags trigger aqi_historical_backfill

test:
	docker compose run --rm --entrypoint bash airflow-init -c "pytest tests/ -v"

lint:
	ruff check .
	black --check .

format:
	ruff check --fix .
	black .

dbt-run:
	docker compose exec airflow-scheduler bash -c "cd /opt/airflow/dbt_project && dbt run --profiles-dir ."

dbt-test:
	docker compose exec airflow-scheduler bash -c "cd /opt/airflow/dbt_project && dbt test --profiles-dir ."

dbt-docs:
	docker compose exec airflow-scheduler bash -c "cd /opt/airflow/dbt_project && dbt docs generate --profiles-dir ."

pdf:
	python scripts/generate_architecture_pdf.py

reset:
	docker compose down -v --remove-orphans
