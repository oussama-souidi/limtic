# LIMTIC — instructions for Claude Code

University project (ISI, 2nd year IDL). The spec is the "Cahier des charges LIMTIC v3.0" (Parts 1–3). Section references like §3.7 point to it. `docs/PLAN.md` is the overall plan. `docs/TASKS-A.md` and `docs/TASKS-B.md` are the per-developer task lists. Work only on the list for your developer.

## Stack

- Django 6 + DRF in `backend/`, managed with uv.
- Next.js 16.4 in `frontend/`. Read `frontend/AGENTS.md` and `frontend/node_modules/next/dist/docs/` before writing Next code; APIs differ from older Next versions.
- Postgres 18 via ParadeDB, with `pg_search` for BM25 and `pgvector` for vectors.
- The stack runs with `docker compose up -d --build`. Add fake data with `make seed`.

## Conventions

- The app's UI and data are French. Code identifiers follow the spec's French domain names (`Membre`, `Publication`, `annee`). Comments and docs are in English.
- **Strings:** every UI string goes in `frontend/messages/fr/<area>.ts`, read through `t.<area>`. Never hardcode French text in components.
- **Colours:** use tokens only (`bg-primary`, `text-muted-foreground`, `text-rank-q1`…). Never use hex values or `bg-white`. Light and dark mode both have to work.
- **UI:** use the shadcn components in `components/ui` (Base UI flavour). These use a `render` prop instead of `asChild`.
- **Data fetching:**
  - Public pages are Server Components that fetch with `api` from `lib/api/server.ts`.
  - Back-office pages under `/espace` are Client Components that use `browserApi` from `lib/api/browser.ts`, which adds CSRF automatically.
- **API types:** they are generated. After any serializer or URL change, run `make schema` and commit `backend/schema.yml` and `frontend/lib/api/schema.d.ts`. Never edit `schema.d.ts` by hand.
- **Auth:**
  - Use Django session cookies plus CSRF. The site is same-origin through Caddy, so CORS is not needed.
  - Roles are `SUPER_ADMIN`, `ADMIN`, `CHERCHEUR` and `MEMBRE` (`apps/accounts/models.py`).
  - The DRF default permission lets anyone read and only admins write. Views that authenticated non-admins can call need explicit `permission_classes`. A missing one already caused a logout bug.
- **CIN:**
  - Only ever set it with `Membre.set_cin()`.
  - Never add `cin` to a public serializer.
  - Admin-only serializers must use a separate class.
- **Shared helpers (`apps/core`):** log critical actions with `apps.core.audit.audit(user, action, obj, diff=...)`. Serve private files with `apps.core.files.signed_url(path, request.user)`: the link is valid 10 minutes and only for that user. Don't build a second version of either.
- **Files:**
  - Public images go under `MEDIA_ROOT`, which Caddy serves directly.
  - PDFs and reports go under `PRIVATE_ROOT` and are served only by a Django view that checks permissions.
- **Search / NLP (Part 3):**
  - The `embedding` vector columns are raw SQL (migration `documents/0003`) and are never mapped in the ORM. Read and write them with raw SQL through `apps/documents/enrichment.py`.
  - Keep vector SQL in its own statement, separate from the BM25 `@@@` query. Apply the same visibility filter (`search_scope`).
  - Tests use `EMBEDDING_MODEL=hash` (see `tests/conftest.py`), so they never download a model.
  - After changing the model, run `python manage.py reindex_vectors --all`.
- **Migrations:** each developer creates migrations only in apps they own. Never edit a migration that is already on `main`.
- **Tests:**
  - Write backend tests with pytest in `backend/tests/`.
  - Before saying work is done, run `make test-back` and `make test-front`.

## Don't

- Don't commit `.env`, real member data, or the professor's documents (`../docs/` stays outside the repo).
- Don't add a dependency for something a few lines can do.
- Don't touch files the other developer owns (see the ownership table in `docs/TASKS-A.md`).
