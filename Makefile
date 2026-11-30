.PHONY: up down logs seed reset test test-back test-front schema shell

up:            ## Build and start everything
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

seed:          ## Fake demo data + demo accounts + demo documents (Part 3)
	docker compose exec api python manage.py seed
	docker compose exec api python manage.py seed_documents

reset:         ## Wipe the database and re-seed
	docker compose exec api python manage.py seed --reset

shell:
	docker compose exec api python manage.py shell

test: test-back test-front

test-back:     ## Needs `docker compose up -d db`
	cd backend && POSTGRES_PORT=5433 POSTGRES_PASSWORD=limtic-dev-db uv run pytest -q

test-front:
	cd frontend && npm run lint && npm run typecheck && npm run build

schema:        ## Regenerate OpenAPI schema + TS types after changing the API
	cd backend && uv run python manage.py spectacular --file schema.yml
	cd frontend && npm run gen:api
