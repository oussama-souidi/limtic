# LIMTIC — Site web du laboratoire

Plateforme du laboratoire LIMTIC (ISI, Université de Tunis El Manar) :
- site public et back-office (Partie 1 du cahier des charges),
- rapport d'activité annuel (Partie 2),
- moteur de recherche documentaire (Partie 3).

| Layer | Stack |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind 4, shadcn/ui (Base UI) |
| Backend | Django 6 + Django REST Framework, drf-spectacular (OpenAPI) |
| Database | PostgreSQL 18 via ParadeDB (`pg_search` BM25 + `pgvector`) |
| Infra | Docker Compose, Caddy (reverse proxy), Mailpit (dev e-mail) |

## Run it

Requirements: Docker with Compose. Nothing else is needed to run the app.

```bash
cp .env.example .env
docker compose up -d --build
make seed            # or: docker compose exec api python manage.py seed
```

| URL | What |
|---|---|
| http://localhost | Site (public + `/espace` back-office) |
| http://localhost/api/docs/ | Swagger UI |
| http://localhost/django-admin/ | Django admin (raw data, super-admin only) |
| http://localhost:8025 | Mailpit (e-mails sent by the app) |

Optional environment variables:
- `SITE_URL`: public URL used in e-mail links. The default is `http://localhost`.
- `GOTENBERG_URL`: set by Compose to the `gotenberg` service, which converts DOCX to PDF. If it is empty, PDF generation is skipped.
- `EMBEDDINGS_ENABLED` (default `true`), `SEARCH_DEFAULT_MODE` (`hybrid`, `lexical` or `semantic`) and `SEARCH_SEMANTIC_MIN_SIM` (default `0.82`) control semantic search.
- `EMBEDDING_MODEL` (default `intfloat/multilingual-e5-small`) is the local embedding model.
  - It is baked into the `api`/`worker` image, and the containers run offline. The first build downloads about 500 MB.
  - To change it: set it in `.env`, run `docker compose up -d --build`, then run `docker compose exec api python manage.py reindex_vectors --all`.

Deliverables (in French): `docs/livrables/` holds the design report, the user guides and the test report. Search metrics are in `docs/EVALUATION.md`.

Demo accounts (fake data, dev only):
- `admin@limtic.local` is the super-admin.
- `chercheur@limtic.local` is a researcher.
- Both use the password `SEED_PASSWORD` from `.env`.

If port 80 is already in use, set `HTTP_PORT=8080` in `.env`.

Reset everything:
1. Run `docker compose down -v`. This deletes the DB and uploaded files.
2. Run `up` again.
3. Run `make seed`.

## Develop

Backend, with hot reload outside Docker:

```bash
docker compose up -d db
cd backend
uv sync
POSTGRES_PORT=5433 POSTGRES_PASSWORD=limtic-dev-db \
  CIN_ENCRYPTION_KEY=ZGV2LW9ubHkta2V5LWNoYW5nZS1tZS0zMi1ieXRlcyE= DJANGO_DEBUG=true \
  uv run python manage.py runserver
```

Frontend, with hot reload:

```bash
cd frontend
npm install
API_INTERNAL_URL=http://localhost:8000 npm run dev
```

Browser calls to `/api` need the same origin.
- **Simplest:** keep the whole stack in Docker and rebuild the service you changed with `docker compose up -d --build web`.
- **Hot reload for the frontend:** add a dev rewrite in `next.config.ts`.

Useful commands:

| Command | Does |
|---|---|
| `make test-back` | pytest (needs `docker compose up -d db`) |
| `make test-front` | lint + typecheck + production build |
| `make schema` | regenerate `backend/schema.yml` and `frontend/lib/api/schema.d.ts` after API changes |
| `docker compose exec api python manage.py rappels_campagne` | send report-deadline reminders (run daily, e.g. from cron) |

## Repository layout

```
backend/   Django project
  config/        settings, urls
  apps/core      audit log, signed private-file links (shared)
  apps/accounts  User model (roles), session auth
  apps/lab       Membre, Etablissement, AxeRecherche, Encadrement, seed command
  apps/publications  Publication, PublicationAuteur, Venue, MotCle
  apps/events    Evenement, Photo, Intervenant
  apps/reports   Part 2: campaigns, report forms, rules/checks, DOCX/PDF/XLSX generation
frontend/  Next.js app
  app/           routes (public pages, /connexion, /espace back-office)
  components/site     public UI building blocks
  components/espace   back-office shell (nav-a.ts / nav-b.ts per developer)
  messages/fr    all UI strings (one file per area)
  lib/api        typed API clients (server.ts for Server Components, browser.ts for Client Components)
infra/caddy  reverse proxy config
docs/        plan, task lists
```

## Rules

- **Never commit real personal data.** The 2025 activity report contains CIN numbers. Test data must be fake or anonymised.
- **No secrets in git.** Use `.env`, which is git-ignored.
- **UI strings go in `frontend/messages/fr/*`.** Colours come from tokens in `app/globals.css` only, never as hex in components.
- **After changing a serializer or endpoint, run `make schema`.** Commit the regenerated files.
- **Authorization lives in Django, not the frontend.** Every write endpoint needs an explicit permission class. The default lets anyone read and only admins write.
