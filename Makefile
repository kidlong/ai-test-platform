.PHONY: up down build logs test lint migrate shell

COMPOSE = docker-compose -f docker-compose.yml
COMPOSE_PROD = docker-compose -f docker-compose.yml -f docker-compose.prod.yml

up:
	$(COMPOSE) up --build -d

down:
	$(COMPOSE) down -v

build:
	$(COMPOSE) build --no-cache

logs:
	$(COMPOSE) logs -f api worker

test:
	$(COMPOSE) exec api pytest -v

lint:
	$(COMPOSE) exec api ruff check . && ruff format --check .
	$(COMPOSE) exec web eslint . --ext .ts,.tsx

migrate:
	$(COMPOSE) exec api alembic upgrade head

shell:
	$(COMPOSE) exec api bash
