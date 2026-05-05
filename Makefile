.PHONY: build up down logs shell migrate upgrade downgrade prod restart

build:
	docker compose build

up:
	docker compose up -d

prod:
	docker compose up -d --build

down:
	docker compose down

restart:
	docker compose restart bot

logs:
	docker compose logs -f bot

shell:
	docker compose exec bot sh

migrate:
	docker compose exec bot alembic revision --autogenerate -m "$(if $(m),$(m),manual_migration)"

upgrade:
	docker compose exec bot alembic upgrade head

downgrade:
	docker compose exec bot alembic downgrade -1
