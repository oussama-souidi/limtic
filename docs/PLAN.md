# LIMTIC platform — plan

Source of truth: *Cahier des charges LIMTIC v3.0* (Parts 1, 2, 3). Section numbers (§x.y) refer to it.
Constraints: university assignment (not production), **2 developers, 1 week**, both using Claude Code.
The UI is in French; code docs are in English.

## 1. Decisions

| Topic | Decision | Why |
|---|---|---|
| Approach | **Rewrite** from scratch. Last year's Spring/Next app is kept only as reference | It covered about 15 % of Part 1 and none of Parts 2–3. Its roles, data model and auth all had to change |
| Backend | **Django 6 + DRF** | Built-in auth, sessions, CSRF, migrations, admin and password reset cover much of §4.1. Python is needed anyway for Part 3 NLP, so there is one language and no Java↔Python bridge |
| Frontend | **Next.js 16.4** (App Router, Server Components for public pages), **shadcn/ui** (Base UI), Tailwind 4 tokens | SEO plus fast public pages (§5.2.1). One accessible design system |
| Database | **PostgreSQL 18 via ParadeDB** (`pg_search` + `pgvector`), image pinned `0.27.1-pg18` | One engine for relational data, **BM25** with numeric field boosts (§22.3, §26.2) and vectors (§26.3). Meilisearch was rejected because it isn't BM25, its weights are order-only, and it has no OR |
| Job queue | Postgres table (`TraitementJob`) + `SELECT … FOR UPDATE SKIP LOCKED`, worker = same image | The spec already requires that table (§25.8). No Redis |
| Auth | Django session cookie + CSRF, same origin behind Caddy | Matches §4.1 and §5.2.2. No CORS. No tokens in `localStorage` |
| API contract | drf-spectacular → `schema.yml` → `openapi-typescript` → typed `openapi-fetch` clients | Prevents the front/back payload mismatches that last year's app had |
| i18n | Plain typed dictionaries in `frontend/messages/fr/*.ts` | §5.2.4 only asks for externalised strings. Adding English later means a copy of the folder |
| Embeddings (Part 3) | `intfloat/multilingual-e5-base`, CPU, worker only | FR↔EN cross-lingual search (RS-19). Last year's MiniLM was English-only |
| Report output (Part 2) | `docxtpl` (DOCX), Gotenberg (DOCX→PDF), `openpyxl` (XLSX) | §17.2: the PDF must match the Word file |
| Docker | `proxy` (Caddy), `web`, `api`, `db`, `mail` (Mailpit); Dev B adds `worker`; Dev A adds `gotenberg` | `docker compose up -d --build && make seed` works on a laptop without a GPU |

## 2. Architecture

```
Browser ── Caddy :80 ─┬─ /api, /django-admin, /static ─▶ api (Django, gunicorn)
                      ├─ /media (public images only) ─▶ volume
                      └─ everything else ─▶ web (Next.js; SSR fetches http://api:8000)
api / worker ─▶ db (Postgres: data + BM25 + vectors + job queue)
api ─▶ mail (Mailpit in dev) · gotenberg (DOCX→PDF)
private files (PDFs, reports) live in a volume Caddy cannot see; served only via permission-checked Django views / signed links
```

## 3. Roles

| Role | Rights (merged §4.2, §12, §23.1) |
|---|---|
| Visiteur | Public site; public documents |
| `MEMBRE` | + documents with visibility *Interne* |
| `CHERCHEUR` | + edit own profile; own publications and records (draft → submit); upload own documents; own activity sheet |
| `ADMIN` | + CRUD on everything incl. CIN; validate or reject; publish documents; report **without** CIN |
| `SUPER_ADMIN` (director) | + accounts and roles, settings, campaigns, report **with** CIN, search settings and reindex |

## 4. Scope for one week

**In:**
- every **M** requirement of Parts 1, 2 and 3;
- **S** items only once the M items in the same area are done.

**Out (unless time is left):**
- every **C** item;
- OCR (RS-14);
- email reminders (RA-17);
- ClamAV;
- multi-template support (RA-22);
- thematic map and Q&A (RS-27/28).

The work is split by part, with disjoint file ownership:

| Dev A — `docs/TASKS-A.md` | Dev B — `docs/TASKS-B.md` |
|---|---|
| Part 1: members, accounts and auth flows, publications (workflow, export), axes, director page, back-office, audit log, dashboard, settings | Part 3: documents, upload, extraction pipeline, BM25 search, verification screen, embeddings and hybrid search, evaluation |
| Part 2: campaigns, forms F1–F18, summary, checks, preview, DOCX/PDF/XLSX, Rapports page, signed downloads, import | Part 1 §3.8–3.9: events and contact |

### Done on day 0 (foundation, on `main`)

- **Repo and stack:**
  - monorepo;
  - Docker Compose with healthchecks;
  - Caddy routing;
  - `.env.example`, Makefile.
- **Backend:**
  - Django settings from env;
  - custom `User` with roles;
  - session login, logout, `me` and CSRF endpoints, with login throttling;
  - core models (`Membre` with encrypted CIN and an HMAC uniqueness hash, `Encadrement`, `AxeRecherche`, `Etablissement`, `Publication` with ordered authors, `Venue`, `MotCle`, `Evenement`);
  - read APIs with filters and server pagination;
  - stats endpoint, OpenAPI docs, Django admin;
  - shared `apps/core`: `audit()` (CIN/password masked) and signed 10-minute private-file links (`signed_url()` + `/api/files/<token>/`);
  - `seed` command (fake data only);
  - 7 backend tests.
- **Frontend:**
  - design tokens with light/dark and rank-badge colours;
  - layout with skip link, responsive header and footer;
  - home, researchers list and profile, publications list with filters, login;
  - `/espace` shell with a guard and a sidebar that each dev extends.

### Merge protocol

1. Commit the foundation to `main` and push it.
2. Each dev branches from it: `feat/a-site-rapport`, `feat/b-recherche`.
3. Each dev only touches their own files, plus lines marked `Dev A` / `Dev B` in shared files.
4. Migrations are created only in your own apps. Cross-app links point from B's models to A's (`Document.publication`), so A's apps never need a migration for B.
5. Generated files (`schema.yml`, `schema.d.ts`) are never merged by hand. Run `make schema` after the merge.
6. Merge whichever branch is ready first. The second dev rebases, then runs `make test-back`, `make test-front`, and a fresh `down -v / up / seed`.

## 5. Questions for the supervisor (ask on day 1)

1. II-1: should WOS-indexed conferences be counted as "publications impactées (JCR)"?
2. II-3: where do indexed or national articles go?
3. I-3: are doctorants who defended during year N counted in N?
4. III-3: which projects count as "coopération internationale"?
5. Which official DGRS template should we use for 2026? Can we get the blank DOCX?
6. Can we get a few real PDFs (articles, a thesis) to use in a protected test environment?
7. Is fake or anonymised data acceptable for the demo and the Annex E test? (We will not put real CINs in the repo.)

## 6. Deliverables (§8.2, §20.4, §33.2)

- [x] Source code with README
- [x] Design report: UML (use cases, classes, sequences), data dictionary: `docs/livrables/rapport-conception.md` (screenshots still to take)
- [x] API docs: Swagger at `/api/docs/`, plus an exported `schema.yml`
- [x] User guides for visitor, researcher, admin (the director uses the super-admin role), plus installation: `docs/livrables/guide-*.md`
- [x] Test report: `docs/livrables/rapport-tests.md`, with `docs/EVALUATION.md` (Part 3 metrics)
- [x] Demo (Annex G scenario) and slides
