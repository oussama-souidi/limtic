# LIMTIC — Site web du laboratoire

Website and working platform of **LIMTIC** (Laboratoire de recherche en Informatique, Modélisation et Traitement de l'Information et de la Connaissance), Institut Supérieur d'Informatique, Université de Tunis El Manar.

It covers the three parts of the *Cahier des charges LIMTIC v3.0*:

| Part | What it does |
|---|---|
| **1. Public site and back-office** | Presents the lab (members, research axes, publications, events, director's word, statistics). Members keep their own records up to date in `/espace`; admins validate them. |
| **2. Annual activity report** | Runs the yearly campaign: researchers enter their records, admins validate, the director closes the campaign. The official report (DOCX, PDF, XLSX) is then generated from validated data instead of being retyped. |
| **3. Document search engine** | Researchers upload PDFs. They are processed locally (text, metadata, passages, vectors) and searched by keywords, by meaning, or both. Documents have four visibility levels, results explain why they match, and a local model answers cited questions. |

The UI and data are in French. Code identifiers follow the spec's French domain names (`Membre`, `Publication`, `annee`); comments and docs are in English.

---

## Contents

- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [Actors and roles](#actors-and-roles)
- [Use cases](#use-cases)
- [Main workflows](#main-workflows)
- [Domain model](#domain-model)
- [Search engine and local AI](#search-engine-and-local-ai)
- [Security](#security)
- [API](#api)
- [Run it](#run-it)
- [Develop](#develop)
- [Tests and quality](#tests-and-quality)
- [Repository layout](#repository-layout)
- [Documentation](#documentation)
- [Rules](#rules)

---

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| Frontend | **Next.js 16.4** (App Router), **React 19.3**, **TypeScript 5** | Public pages are server-rendered (SEO, speed); `/espace` uses Client Components |
| UI | **Tailwind CSS 4.3**, **shadcn/ui** on **Base UI**, lucide-react, sonner, next-themes, TipTap (rich text) | One design system with tokens; light and dark modes |
| Client validation | **zod 4** | Mirrors server rules; errors shown under each field |
| API client | **openapi-fetch** + types from **openapi-typescript** | The front and back share one generated contract |
| Backend | **Django 6.1** + **Django REST Framework 3.18**, django-filter, **drf-spectacular** (OpenAPI 3) | Auth, sessions, CSRF, migrations, admin and password reset come built in. Python is needed for the NLP anyway |
| App server | **gunicorn** (2 workers × 4 threads), whitenoise | The embedding model is preloaded in each worker |
| Database | **PostgreSQL 18** via **ParadeDB 0.27.1** with `pg_search` (BM25) and `pgvector` | Data, full-text ranking and vectors in one engine, so there is no external search index to sync |
| Job queue | Postgres table + `SELECT … FOR UPDATE SKIP LOCKED` (`worker` service) | No Redis or broker needed |
| PDF processing | **PyMuPDF**, **lingua** (language detection) | Text per page, metadata, bibliography |
| Embeddings | **sentence-transformers** + **torch** (CPU), model `intfloat/multilingual-e5-small` | Runs locally and offline; FR/EN cross-lingual |
| Local language model | **Ollama** running `qwen2.5:1.5b-instruct` (optional `llm` profile) | Cited Q&A, metadata suggestions, draft of the report summary |
| Report generation | **python-docx**, **openpyxl**, **Gotenberg 8** (LibreOffice, DOCX → PDF) | Word template kept identical in the PDF |
| Security libs | **cryptography** (Fernet for the CIN and secrets), **segno** (2FA QR code) | |
| Reverse proxy | **Caddy 2** | Single entry point, zstd/gzip, serves public media |
| Dev e-mail | **Mailpit** | Catches every e-mail the app sends |
| Packaging | **Docker Compose**, **uv** (Python), **npm** | One command runs the whole stack |

---

## Architecture

### Services

```mermaid
flowchart LR
    B["Browser"] -->|"HTTP :80"| P["proxy<br/>Caddy 2"]
    P -->|"/api/*, /django-admin/*, /static/*"| A["api<br/>Django 6 + DRF<br/>(gunicorn)"]
    P -->|"/media/* (read-only)"| M[("volume media")]
    P -->|"everything else"| W["web<br/>Next.js 16 (SSR)"]
    W -->|"server-side fetch<br/>http://api:8000"| A
    A --> D[("db<br/>ParadeDB · Postgres 18<br/>pg_search + pgvector")]
    K["worker<br/>same image as api<br/>process_jobs"] --> D
    A -->|"SMTP"| L["mail<br/>Mailpit"]
    K -->|"SMTP"| L
    A -->|"DOCX → PDF"| G["gotenberg 8"]
    A -->|"Q&A, suggestions"| O["llm<br/>Ollama (optional)"]
    A --- PR[("volume private")]
    K --- PR
    A --- M
```

| Service | Image / build | Role | Exposed |
|---|---|---|---|
| `proxy` | `caddy:2-alpine` | Entry point and routing; serves `/media` directly | `${HTTP_PORT:-80}` |
| `web` | `./frontend` | Next.js: public Server Components, `/espace` Client Components | internal (3000) |
| `api` | `./backend` | REST API, sessions, Django admin, Swagger; runs migrations at start | internal (8000), health-checked on `/api/stats/` |
| `worker` | `./backend` (same image) | `manage.py process_jobs`: document pipeline, lifts expired embargoes | none |
| `db` | `paradedb/paradedb:0.27.1-pg18` | Relational data, BM25 index, vectors, job table | `127.0.0.1:5433` only |
| `gotenberg` | `gotenberg/gotenberg:8` | Converts the annual report from DOCX to PDF | internal |
| `mail` | `axllent/mailpit:v1.29` | Development SMTP + web UI | `127.0.0.1:8025` only |
| `llm` | `ollama/ollama` (profile `llm`) | Local language model; never exposed | internal |

Volumes:
- `pgdata`: the database.
- `media`: public images; mounted **read-only** in Caddy.
- `private`: PDFs and generated reports; mounted only in `api` and `worker`, never in Caddy.
- `ollama`: model weights.

### Request paths

| Request | Path |
|---|---|
| Public page (e.g. `/chercheurs`) | Browser → Caddy → `web` (Server Component) → `http://api:8000/api/...` → HTML rendered server-side |
| Back-office action (e.g. validate a record) | Browser (`/espace`) → `browserApi` (adds `X-CSRFToken`) → Caddy → `api` |
| Public image | Browser → Caddy → `media` volume (no Django involved) |
| Private file (PDF, report) | Permission-checked DRF view → signed link `/api/files/<token>/`, valid 10 min and only for the requesting user → `PrivateFileView` |
| Uploaded document | `api` stores the PDF and queues a `TraitementJob` → `worker` processes it |

The site and the API share one origin (both go through Caddy), so there is no CORS. Authentication is a session cookie; no token is kept in `localStorage`.

### Frontend structure

- **Public pages** (`app/*`) are async Server Components that fetch with `api` from `lib/api/server.ts`.
- **Back-office** (`app/espace/*`) is a Client Component shell (`components/espace/shell.tsx`):
  - it uses `browserApi` from `lib/api/browser.ts`;
  - its sidebar is grouped *Mon espace · Laboratoire · Campagne · Administration* and filtered by role.
- **Strings** live in `messages/fr/<area>.ts` and are read through `t.<area>`.
- **Colours** come from tokens in `app/globals.css`. The design world is "the lab catalogue": ruled records, call numbers, LIMTIC green guide tabs, square corners (see `DESIGN.md`).
- **Layout width**: public pages are capped at 72rem for reading; `/espace` widens to 96rem for tables and the PDF verifier.

---

## Actors and roles

Application roles come from `User.Role` (`backend/apps/accounts/models.py`). Each role inherits the rights of the one before it.

| Actor | `role` | Inherits | Who |
|---|---|---|---|
| **Visiteur** (visitor) | anonymous | — | Students, partner institutions, evaluators, other researchers |
| **Membre** (member) | `MEMBRE` | Visiteur | Authenticated lab member without a research profile |
| **Chercheur** (researcher) | `CHERCHEUR` | Membre | Faculty researchers, PhD and master's students with an account linked to their `Membre` record |
| **Administrateur** (admin) | `ADMIN` | Chercheur | Lab staff who validate content and run day-to-day management |
| **Super-administrateur** | `SUPER_ADMIN` | Administrateur | The lab director: campaigns, final report, accounts, settings |

There is no separate "Directeur" role. The director uses `SUPER_ADMIN`; `Membre.est_directeur` only drives display (director's page, head of structure in the report).

System actors:

| Actor | Role |
|---|---|
| **Worker** | Processes uploaded PDFs (extraction → metadata → passages → vectors) and lifts expired embargoes |
| **Local language model (Ollama)** | Writes cited answers, proposes metadata from a document's first page, drafts the report summary |
| **SMTP server** | Invitations, password resets, processing notices, campaign reminders, contact messages |
| **Gotenberg** | Converts the generated DOCX report to PDF |
| **Crossref** (external, read-only) | Pre-fills a publication from its DOI. Only the DOI is sent |

### Permission matrix

Authorization is enforced in Django (`apps/accounts/permissions.py`); the frontend only hides entries.

| Capability | Visiteur | Membre | Chercheur | Admin | Super-admin |
|---|:-:|:-:|:-:|:-:|:-:|
| Public pages, validated publications, BibTeX/CSV export, statistics, RSS, iCal | ✓ | ✓ | ✓ | ✓ | ✓ |
| Search and Q&A over published `PUBLIC` / `PUBLIC_RESUME` documents | ✓ | ✓ | ✓ | ✓ | ✓ |
| Published `INTERNE` documents | | ✓ | ✓ | ✓ | ✓ |
| Change own password, two-step login (TOTP + recovery codes) | | ✓ | ✓ | ✓ | ✓ |
| Own profile, publications, supervisions, activity records (F10–F12, F17) | | | ✓ | ✓ | ✓ |
| Upload PDFs, correct own unpublished documents | | | ✓ | ✓ | ✓ |
| Download own activity record (no CIN) | | | ✓ | ✓ | ✓ |
| Validate / reject publications and records (one-by-one or in bulk) | | | | ✓ | ✓ |
| Manage members (incl. encrypted CIN, CSV import), axes, events, messages | | | | ✓ | ✓ |
| Publish / withdraw documents, see all documents | | | | ✓ | ✓ |
| Invite and manage **researcher and member** accounts | | | | ✓ | ✓ |
| Report summary, checks, preview, versions **without** CIN | | | | ✓ | ✓ |
| Manage **all** accounts and roles, site settings, audit log | | | | | ✓ |
| Campaigns and their stages, F1, F2, F18, mapping tables, templates | | | | | ✓ |
| Generate the final report, version **with** CIN | | | | | ✓ |

---

## Use cases

The full UML diagram (PlantUML, with `<<include>>` / `<<extend>>`) is in [`docs/livrables/diagrammes/cas-utilisation.puml`](docs/livrables/diagrammes/cas-utilisation.puml). The diagrams below show the same model in Mermaid, so GitHub can render it.

### Overview

```mermaid
flowchart LR
    V(["👤 Visiteur"])
    MB(["👤 Membre"])
    CH(["👤 Chercheur"])
    AD(["👤 Administrateur"])
    SA(["👤 Super-administrateur"])
    MB -. hérite .-> V
    CH -. hérite .-> MB
    AD -. hérite .-> CH
    SA -. hérite .-> AD

    subgraph P1["Partie 1 — Site public et back-office"]
        U1["Consulter accueil, membres, axes,<br/>publications, événements, statistiques"]
        U2["Exporter les publications<br/>(BibTeX, CSV)"]
        U3["Envoyer un message de contact"]
        U4["S'authentifier, changer son mot de passe,<br/>activer la double authentification"]
        U5["Modifier son profil"]
        U6["Saisir et soumettre ses publications<br/>(import DOI) et encadrements"]
        U7["Valider / rejeter les publications"]
        U8["Gérer membres, axes, événements, messages,<br/>comptes chercheurs"]
        U9["Gérer tous les comptes, paramètres,<br/>journal d'audit"]
    end

    subgraph P2["Partie 2 — Rapport d'activité"]
        R1["Saisir ses fiches d'activité<br/>(brevets, habilitations, projets…)"]
        R2["Valider / rejeter les fiches"]
        R3["Suivre la complétude et les contrôles"]
        R4["Créer une campagne, changer son étape,<br/>clôturer / rouvrir"]
        R5["Générer le rapport DOCX / PDF / XLSX<br/>(avec ou sans CIN)"]
    end

    subgraph P3["Partie 3 — Recherche documentaire"]
        D1["Rechercher (lexical, sémantique, hybride)<br/>+ « Pourquoi ce résultat ? »"]
        D2["Poser une question<br/>(réponse citée)"]
        D3["Consulter les documents internes"]
        D4["Déposer des PDF, vérifier<br/>les métadonnées extraites"]
        D5["Publier / retirer un document,<br/>gérer visibilité et embargo"]
    end

    V --- U1 & U2 & U3 & D1 & D2
    MB --- U4 & D3
    CH --- U5 & U6 & R1 & D4
    AD --- U7 & U8 & R2 & R3 & D5
    SA --- U9 & R4 & R5
```

### System actors

```mermaid
flowchart LR
    W(["⚙ Worker"])
    L(["⚙ Modèle local (Ollama)"])
    S(["⚙ Serveur SMTP"])
    G(["⚙ Gotenberg"])
    X(["⚙ Crossref"])

    E1["Extraire texte, métadonnées,<br/>passages et vecteurs"]
    E2["Lever les embargos échus"]
    E3["Rédiger une réponse citée,<br/>proposer des métadonnées,<br/>esquisser le bilan F2"]
    E4["Notifier par courriel<br/>(invitation, échec, rappel, contact)"]
    E5["Convertir le rapport DOCX en PDF"]
    E6["Pré-remplir une publication<br/>depuis son DOI"]

    W --- E1 & E2
    L --- E3
    S --- E4
    G --- E5
    X --- E6
    E1 -. include .-> E4
```

### Use cases by actor

| Actor | Main use cases | Screens |
|---|---|---|
| Visiteur | Browse the home feed, agenda and counters. Look up members (grouped by category), axes, publications (filters, Q1–Q4 / CORE ranks, detail page), events (iCal), statistics. Search documents, ask a question, contact the lab | `/`, `/chercheurs`, `/axes`, `/publications`, `/publications/[id]`, `/evenements`, `/statistiques`, `/recherche`, `/documents/[id]`, `/questions`, `/thematiques`, `/directeur`, `/contact` |
| Membre | Everything above, plus internal documents (stamped *Interne*). Manage own password and 2FA | `/espace`, `/espace/profil` |
| Chercheur | Personal dashboard (to-do, own figures, open campaign). Profile, publications (draft → submitted, DOI import, "La corriger"), supervisions, activity records, PDF upload and metadata review | `/espace/publications`, `/espace/encadrements`, `/espace/mes-fiches`, `/espace/documents` |
| Administrateur | One queue for publications, documents and records awaiting work, with bulk validation. Members, axes, events, messages. Researcher and member accounts. Campaign follow-up (completeness, checks linked to fixes) | `/espace/membres`, `/espace/axes`, `/espace/evenements`, `/espace/messages`, `/espace/comptes`, `/espace/rapports` |
| Super-administrateur | Campaign stages (préparation → saisie → revue → clôture), F1/F2/F18, final report with or without CIN, all accounts, site settings (incl. Q&A switch), audit log | `/espace/rapports/[annee]`, `/espace/parametres`, `/espace/journal` |

---

## Main workflows

### Publication moderation (Part 1)

```mermaid
stateDiagram-v2
    [*] --> BROUILLON: researcher creates (or imports a DOI)
    BROUILLON --> SOUMIS: « Enregistrer et soumettre »
    SOUMIS --> VALIDE: admin validates (single or bulk)
    SOUMIS --> BROUILLON: admin rejects with a reason
    VALIDE --> BROUILLON: author « La corriger » (refused while the year's campaign is in review)
    VALIDE --> VERROUILLE: campaign closed
    VERROUILLE --> VALIDE: campaign reopened
    note right of VALIDE: public on the site (VALIDE and VERROUILLE)
```

An admin's own entry goes straight to `VALIDE`. Researchers edit only drafts; a locked record can't be changed by anyone.

### Document pipeline (Part 3)

```mermaid
stateDiagram-v2
    [*] --> TELEVERSE: upload (PDF only, ≤ 100 MB, ≤ 20 files, SHA-256 duplicate check)
    TELEVERSE --> EN_TRAITEMENT: worker picks the job
    EN_TRAITEMENT --> A_VERIFIER: EXTRACTION → METADONNEES → PASSAGES → VECTEURS
    EN_TRAITEMENT --> ECHEC: extraction error or 3rd failure (e-mail to uploader)
    A_VERIFIER --> PUBLIE: admin publishes (visibility, optional embargo)
    PUBLIE --> RETIRE: withdrawn (leaves the index, record kept)
    RETIRE --> PUBLIE
    ECHEC --> EN_TRAITEMENT: reprocess
```

Visibility levels:

| Level | Who sees what |
|---|---|
| `PUBLIC` | Everyone sees everything |
| `PUBLIC_RESUME` | Abstract only; the file and passages are never shown |
| `INTERNE` | Signed-in members |
| `PRIVE` | Embargo; lifted automatically at its end date |

### Annual report campaign (Part 2)

```mermaid
stateDiagram-v2
    [*] --> PREPARATION: super-admin creates the year's campaign
    PREPARATION --> SAISIE_OUVERTE: open entry (only one active campaign at a time)
    SAISIE_OUVERTE --> PREPARATION
    SAISIE_OUVERTE --> REVUE: entry closed, fix blocking checks
    REVUE --> SAISIE_OUVERTE
    REVUE --> CLOTUREE: no blocking check left → validated records locked
    CLOTUREE --> REVUE: reopen (audited, unlocks)
    CLOTUREE --> [*]: final report generated (DOCX, PDF, XLSX, signed download)
```

Checks before generation include:
- **F1**: identity of the structure.
- **F2**: summary, with figures checked against the computed counts.
- **CIN, institution, A/B corps**: per member.
- **F7**: internal author and indexation per publication.
- **Pending records**, duplicates, **F18**: budget.
- **F13**: theses.

Each check links to the page where it is fixed. The `rappels_campagne` command e-mails researchers 14, 7 and 1 days before the deadline.

### Hybrid search (Part 3)

```mermaid
sequenceDiagram
    actor U as User
    participant W as web /recherche
    participant A as api SearchView
    participant DB as db (pg_search + pgvector)
    U->>W: query + mode (hybrid by default)
    W->>A: GET /api/search/?q=…&mode=hybrid
    A->>A: parse query (AND, OR, -, "phrase", trunc*, auteur:, annee:…)
    A->>A: search_scope(user): allowed levels + own documents
    A->>DB: BM25 with the visibility filter in the same SQL
    A->>DB: cosine similarity on passages and documents, same scope
    A->>A: RRF fusion (k = 60), weak meaning-only hits listed last
    A->>DB: facets, snippets, query log (no user, no IP)
    A-->>W: ranked results + « Pourquoi ce résultat ? » + nearby experts
```

---

## Domain model

| App | Main entities |
|---|---|
| `accounts` | `User` (e-mail login, `role`, optional link to `Membre`, TOTP secret encrypted, hashed recovery codes) |
| `core` | `AuditLog` (append-only, enforced by a Postgres trigger), `SiteSettings`, shared helpers (`audit()`, `signed_url()`, `llm.chat()`), dashboard |
| `lab` | `Membre` (category, grade, encrypted CIN + HMAC for uniqueness), `Etablissement`, `AxeRecherche`, `Encadrement` (thesis / master's, supervisors, defence) |
| `publications` | `Publication` (type, venue, rank, indexation, workflow status), `PublicationAuteur` (ordered, internal member or external name), `Venue`, `MotCle` |
| `events` | `Evenement` (sanitised rich text), `Photo`, `Intervenant` |
| `contact` | `ContactMessage` (honeypot, rate-limited) |
| `documents` | `Document` (type, visibility, embargo, status, extraction confidence), `DocumentFichier` (versioned PDFs), `DocumentAuteur`, `Passage` (text chunks + vector), `DocumentAxe`, `DocumentMotCle`, `TraitementJob`, `RequeteLog` |
| `reports` | `Campagne`, `StructureIdentite` (F1), `ResumeActivites` (F2), `LigneBudget` (F18), records `Brevet` (F10), `ObtentionVegetale` (F11), `Habilitation` (F12), `Convention` (F16), `Projet` (F17), `TableCorrespondance`, `GabaritRapport`, `RapportGenere`, `TelechargementRapport` |

```mermaid
erDiagram
    USER |o--o| MEMBRE : "is linked to"
    MEMBRE }o--o{ AXE_RECHERCHE : "belongs to"
    MEMBRE }o--|| ETABLISSEMENT : "works at"
    ENCADREMENT }o--|| MEMBRE : "student"
    ENCADREMENT }o--o{ MEMBRE : "supervisors"
    PUBLICATION ||--|{ PUBLICATION_AUTEUR : "ordered authors"
    PUBLICATION_AUTEUR }o--o| MEMBRE : "internal author"
    PUBLICATION }o--o| VENUE : "published in"
    DOCUMENT ||--|{ PASSAGE : "split into"
    DOCUMENT ||--o{ DOCUMENT_AUTEUR : "authors"
    DOCUMENT }o--o| PUBLICATION : "full text of"
    CAMPAGNE ||--o{ RAPPORT_GENERE : "versions"
    USER ||--o{ AUDIT_LOG : "actions"
```

Class diagrams, sequence diagrams and the full data dictionary are in [`docs/livrables/rapport-conception.md`](docs/livrables/rapport-conception.md).

---

## Search engine and local AI

| Feature | How |
|---|---|
| Lexical search | `pg_search` BM25 with per-field weights, accent folding, stop words. Falls back to OR, then to fuzzy matching. Supports operators and `auteur:` / `annee:` / `type:` / `axe:` / `langue:` fields |
| Semantic search | `multilingual-e5-small` vectors of passages and of title + abstract in `pgvector`, cosine ≥ `SEARCH_SEMANTIC_MIN_SIM` (0.82) |
| Hybrid (default) | Reciprocal rank fusion. Meaning-only hits below `SEARCH_HYBRID_EXTRA_MIN_SIM` (0.84) are kept but listed after word matches |
| Explanations | "Pourquoi ce résultat ?" shows matched terms, lexical/semantic ranks, similarity and score shares |
| Facets, similar documents, "Vouliez-vous dire", thematic map | Computed within the user's visibility scope |
| Expert finder | Researchers ranked by their closest document. A private document never reveals its author |
| Near-duplicates | Embedding similarity, shown only for documents the reviewer can see |
| Enrichment | Extractive summary, keywords, suggested axes (`apps/documents/enrichment.py`) |
| Cited Q&A (`/questions`) | Retrieves passages of `PUBLIC` documents only, then the local model answers with `[n]` citations. Without a model, the passages are shown as they are |
| Metadata suggestions | The model reads page 1. Values not written on the page are dropped; only differing values are shown for review |
| Report summary draft | The model drafts F2; the draft is kept only if its figures match the computed counts |

Every NLP step runs locally: no document text leaves the server. Feature flags: `EMBEDDINGS_ENABLED`, `AUTO_SUMMARY_ENABLED`, `AUTO_KEYWORDS_ENABLED`, `AXE_SUGGESTION_ENABLED`, and `qa_active` in the site settings.

Evaluation (synthetic corpus of 15 PDFs, 36 queries, graded relevance), hybrid mode: **nDCG@10 = 0.929**. Method and limits are in [`docs/EVALUATION.md`](docs/EVALUATION.md); reproduce with `eval/run_eval.py`.

---

## Security

| Area | Measure |
|---|---|
| Authentication | Django sessions only (`HttpOnly`, `SameSite=Lax`, 8 h) + CSRF token on every write. Optional TOTP two-step login with QR code and 8 one-time recovery codes. Lost phone: `manage.py desactiver_2fa <email>`. The Django admin login cannot bypass 2FA |
| Passwords | Django validators and hashing. Self-service change for every role; reset by e-mail link |
| Rate limits | Login, password reset, 2FA, password change: 10/min. Contact: 5/min + honeypot. DOI import and metadata suggestions throttled |
| CIN (national ID) | Fernet-encrypted (`CIN_ENCRYPTION_KEY`) + HMAC for uniqueness. Set only via `Membre.set_cin()`, never in public serializers, masked in admin and the audit log. Reports **with** CIN are encrypted on disk and limited to the super-admin |
| Private files | Outside Caddy's reach. Served by a Django view after a permission check, via a signed link valid 10 minutes and bound to the requesting user |
| Document visibility | One rule set (`apps/documents/access.py`), applied inside the same SQL as BM25 ranking and vector search |
| Ownership | A researcher sees only what they created or authored. An account with no linked member record matches nothing by author (`own_publications_q`) |
| Audit | Critical actions logged through `audit()`; a Postgres trigger makes `core_auditlog` append-only |
| Uploads | PDF signature check, size and count limits, path traversal refused. Rich text sanitised by a tag allowlist |
| Secrets | `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `CIN_ENCRYPTION_KEY` are required from `.env` (git-ignored). `db` and `mail` listen on `127.0.0.1` only |

---

## API

Swagger UI: http://localhost/api/docs/ · OpenAPI schema: `/api/schema/` (committed as `backend/schema.yml`).

| Prefix | Content |
|---|---|
| `/api/auth/` | `csrf`, `login`, `logout`, `me`, `mot-de-passe` (change), `2fa/configurer`, `2fa/activer`, `2fa/desactiver`, `password-reset` |
| `/api/membres/`, `/api/axes/`, `/api/etablissements/`, `/api/publications/`, `/api/venues/`, `/api/evenements/` | Public read endpoints (BibTeX/CSV export, iCal) |
| `/api/stats/`, `/api/statistiques/`, `/api/actualites/` (+ `rss/`), `/api/directeur/`, `/api/parametres/` | Home counters, statistics, news feed, director, public settings |
| `/api/gestion/` | Back-office: `tableau-de-bord`, `membres`, `encadrements`, `axes`, `etablissements`, `comptes`, `publications` (`soumettre`, `valider`, `rejeter`, `corriger`, `doi`), `venues`, `journal`, `moi/membre`, settings |
| `/api/documents/`, `/api/search/` (`suggest`, `experts`, `ask`), `/api/themes/` | Part 3: upload, review, publish, search, Q&A |
| `/api/report/` | Part 2: `campagnes` (+ `statut`), `identite`, `<annee>/resume`, `budget`, `summary`, `checks`, `preview`, `completude`, `generate`, `versions`, `fiches/*`, `files/<id>/download`, `me/activity` |
| `/api/contact/` | Contact form (public POST) and messages (admin) |
| `/api/files/<token>/` | Signed private-file download |

Types for the frontend are generated: run `make schema` after any serializer or URL change.

---

## Run it

Requirements: Docker with Compose. Nothing else is needed.

```bash
cp .env.example .env
docker compose up -d --build
make seed            # or: docker compose exec api python manage.py seed
```

The first build downloads the embedding model (about 500 MB) into the image; after that the containers run offline.

Optional local language model (Q&A, suggestions, summary draft):

```bash
docker compose --profile llm up -d
```

```bash
docker compose exec llm ollama pull qwen2.5:1.5b-instruct
```

| URL | What |
|---|---|
| http://localhost | Site (public + `/espace` back-office) |
| http://localhost/api/docs/ | Swagger UI |
| http://localhost/django-admin/ | Django admin (raw data, super-admin only) |
| http://localhost:8025 | Mailpit (e-mails sent by the app) |

Demo accounts (fake data, dev only), all with the password `SEED_PASSWORD` from `.env`:
- `admin@limtic.local`: super-admin.
- `chercheur@limtic.local`: researcher.

Admin and member accounts can be invited from `/espace/comptes`.

Environment variables (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `HTTP_PORT` | `80` | Host port of Caddy |
| `SITE_URL` | `http://localhost` | Public URL used in e-mail links |
| `GOTENBERG_URL` | set by Compose | DOCX → PDF; empty skips PDF generation |
| `LLM_URL` | `http://llm:11434` | Ollama endpoint |
| `EMBEDDINGS_ENABLED` | `true` | Turn semantic search on or off |
| `EMBEDDING_MODEL` | `intfloat/multilingual-e5-small` | Baked into the image. After changing it: `docker compose up -d --build`, then `manage.py reindex_vectors --all` |
| `SEARCH_DEFAULT_MODE` | `hybrid` | `hybrid`, `lexical` or `semantic` |
| `SEARCH_SEMANTIC_MIN_SIM` | `0.82` | Semantic threshold (calibrated in `eval/`) |
| `SEARCH_HYBRID_EXTRA_MIN_SIM` | `0.84` | Below this, meaning-only hits are listed as related results |

Reset everything (this deletes the database and uploaded files):
1. Run `docker compose down -v`.
2. Run `docker compose up -d --build`.
3. Run `make seed`.

---

## Develop

Backend with hot reload, outside Docker:

```bash
docker compose up -d db
cd backend
uv sync
POSTGRES_PORT=5433 POSTGRES_PASSWORD=limtic-dev-db \
  CIN_ENCRYPTION_KEY=ZGV2LW9ubHkta2V5LWNoYW5nZS1tZS0zMi1ieXRlcyE= DJANGO_DEBUG=true \
  uv run python manage.py runserver
```

Frontend with hot reload:

```bash
cd frontend
npm install
API_INTERNAL_URL=http://localhost:8000 npm run dev
```

Browser calls to `/api` need the same origin. The simplest setup keeps the whole stack in Docker and rebuilds the service you changed:

```bash
docker compose up -d --build web
```

Next.js 16 differs from older versions: read `frontend/AGENTS.md` and `frontend/node_modules/next/dist/docs/` before writing Next code.

Useful commands:

| Command | Does |
|---|---|
| `make up` / `make down` / `make logs` | Start, stop, follow logs |
| `make seed` | Fake members, axes, publications, events, demo PDFs and accounts |
| `make reset` | Wipe the database and re-seed |
| `make schema` | Regenerate `backend/schema.yml` and `frontend/lib/api/schema.d.ts` |
| `docker compose exec api python manage.py rappels_campagne` | Send report-deadline reminders (run daily, e.g. from cron) |
| `docker compose exec api python manage.py reindex_vectors --all` | Rebuild vectors after a model change |
| `docker compose exec api python manage.py desactiver_2fa <email>` | Turn off two-step login for a user who lost their phone |

---

## Tests and quality

| Command | Does |
|---|---|
| `make test-back` | pytest: 134 tests (needs `docker compose up -d db`). Embeddings use a deterministic `hash` model, so no download |
| `make test-front` | ESLint + `tsc` + production build |
| `cd backend && uv run python ../eval/run_eval.py` | Search metrics (nDCG@10, P@10) per mode, language and query type |

The test report is in [`docs/livrables/rapport-tests.md`](docs/livrables/rapport-tests.md). The UX review of the four roles at 1920×1080, with each fix, is in [`docs/UX-REVIEW.md`](docs/UX-REVIEW.md).

---

## Repository layout

```
backend/                 Django project (uv)
  config/                settings, urls, gestion_urls, pagination, gunicorn
  apps/core              audit log, signed private files, site settings, dashboard, LLM client
  apps/accounts          User (roles), session auth, TOTP 2FA, password change/reset, accounts admin
  apps/lab               Membre, Etablissement, AxeRecherche, Encadrement, news feed, statistics, seed
  apps/publications      Publication, PublicationAuteur, Venue, MotCle, Crossref DOI import, exports
  apps/events            Evenement, Photo, Intervenant, iCal
  apps/contact           ContactMessage
  apps/documents         Part 3: upload, pipeline, enrichment, search, experts, Q&A, access rules
  apps/reports           Part 2: campaigns, forms, rules/checks, DOCX/PDF/XLSX generation, reminders
  tests/                 pytest suite
  schema.yml             generated OpenAPI contract
frontend/                Next.js app
  app/                   routes: public pages, /connexion, /espace back-office, not-found
  components/site        public building blocks (records, nav, charts, tabs in the URL)
  components/espace      back-office shell, sidebar (nav.ts), forms, tables, report tabs
  components/documents   search, results, facets, Q&A, upload
  components/ui          shadcn/ui (Base UI) primitives
  messages/fr            every UI string, one file per area
  lib/api                typed clients: server.ts (Server Components), browser.ts (Client Components)
infra/caddy/             reverse-proxy config
eval/                    search evaluation corpus, queries, judgments, harness
docs/                    plan, task lists, evaluation, UX review, deliverables
  livrables/             design report, user guides, install guide, test report, diagrams, slides
```

---

## Documentation

Deliverables, in French:

| File | Content |
|---|---|
| [`docs/livrables/rapport-conception.md`](docs/livrables/rapport-conception.md) | Architecture, UML (use cases, classes, sequences), data dictionary, security design, screenshots |
| [`docs/livrables/diagrammes/cas-utilisation.puml`](docs/livrables/diagrammes/cas-utilisation.puml) | Use-case diagram (PlantUML) |
| [`docs/livrables/guide-installation.md`](docs/livrables/guide-installation.md) | Installation guide |
| [`docs/livrables/guide-visiteur.md`](docs/livrables/guide-visiteur.md) | Visitor guide |
| [`docs/livrables/guide-chercheur.md`](docs/livrables/guide-chercheur.md) | Researcher guide |
| [`docs/livrables/guide-administrateur.md`](docs/livrables/guide-administrateur.md) | Admin guide |
| [`docs/livrables/rapport-tests.md`](docs/livrables/rapport-tests.md) | Test report |
| [`docs/EVALUATION.md`](docs/EVALUATION.md) | Search evaluation |
| [`PRODUCT.md`](PRODUCT.md), [`DESIGN.md`](DESIGN.md) | Product context and design system |

---

## Rules

- **Never commit real personal data.** The 2025 activity report contains CIN numbers. Test data must be fake or anonymised.
- **No secrets in git.** Use `.env`, which is git-ignored.
- **UI strings go in `frontend/messages/fr/*`.** Colours come from tokens in `app/globals.css` only, never as hex in components.
- **After changing a serializer or endpoint, run `make schema`.** Commit the regenerated files.
- **Authorization lives in Django, not the frontend.** Every write endpoint needs an explicit permission class. The default lets anyone read and only admins write.
