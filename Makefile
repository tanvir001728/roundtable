.PHONY: up down reset seed logs psql

up:
	docker compose up --build

down:
	docker compose down

reset:
	docker compose exec api python -m app.seed --reset

seed:
	docker compose exec api python -m app.seed

logs:
	docker compose logs -f

psql:
	docker compose exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'
