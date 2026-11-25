.PHONY: up down reset seed logs psql types test e2e report dev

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
	@echo "== API and rule tests"
	docker compose run --rm --build api-test
	@echo "== Web types, lint and formatting"
	docker build --target check web
	@echo "== Two-browser tests"
	$(MAKE) e2e

E2E = docker compose -p roundtable-e2e -f docker-compose.yml -f docker-compose.e2e.yml

e2e:
	@mkdir -p e2e/test-results
	$(E2E) up --build --attach e2e --exit-code-from e2e e2e; status=$$?; $(E2E) down -v --remove-orphans; exit $$status

report:
	@docker compose exec -T api python -m app.report $(if $(APP_NOW),--now $(APP_NOW)) < /dev/null

dev:
	WEB_UPSTREAM=host.docker.internal:3000 docker compose up -d gateway
	cd web && npm run dev
