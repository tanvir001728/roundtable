.PHONY: up down reset seed logs psql types test report dev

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

types:
	cd web && npx openapi-typescript http://localhost:8080/api/openapi.json -o lib/api-types.ts

test:
	docker compose run --rm --build api-test

report:
	@docker compose exec -T api python -m app.report $(if $(APP_NOW),--now $(APP_NOW)) < /dev/null

dev:
	WEB_UPSTREAM=host.docker.internal:3000 docker compose up -d gateway
	cd web && npm run dev
