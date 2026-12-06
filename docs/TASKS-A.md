# Dev A — Part 1 (site + back-office) and Part 2 (annual activity report)

Branch: `feat/a-site-rapport` (from `main`). Deadline: day 7.
Priorities follow the spec: **M** (must) first, **S** (should) only if time allows. Skip **C**.

Before starting, read `CLAUDE.md` and `docs/PLAN.md`. The foundation already provides:
- the models `Membre`, `Encadrement`, `AxeRecherche`, `Etablissement`, `Publication`, `PublicationAuteur`, `Venue`, `MotCle` and `Evenement`;
- read-only APIs;
- session auth;
- the public home, researchers list and profile, and publications pages;
- the `/espace` shell.

## File ownership (both devs: respect this to merge without conflicts)

| Area | Owner |
|---|---|
| `backend/apps/accounts`, `apps/lab`, `apps/publications`, new `apps/reports` | **A** |
| `backend/apps/core` (audit log, signed private files) | Shared foundation: **use** it, don't fork it; A may add the settings model here |
| `backend/apps/events`, new `apps/documents`, new `apps/contact` | **B** |
| `frontend/app/{page.tsx, chercheurs, publications, axes, directeur, espace/(membres, publications, axes, comptes, rapports, parametres, ...)}` | **A** |
| `frontend/app/{evenements, recherche, documents, thematiques, contact, espace/(documents, evenements, messages, lexique)}` | **B** |
| `frontend/messages/fr/{common,public,espace,reports}.ts`, `components/espace/nav-a.ts` | **A** |
| `frontend/messages/fr/{documents,events,contact}.ts`, `components/espace/nav-b.ts` | **B** |
| `components/site/*`, `components/ui/*` | Shared: **add** new files freely; edit existing ones only for bug fixes and say so in the PR |
| `config/settings.py`, `config/urls.py`, `docker-compose.yml`, `components/site/nav-links.ts`, `messages/fr/index.ts` | Shared: touch **only** the lines marked `Dev A` / `Dev B` |
| `backend/schema.yml`, `frontend/lib/api/schema.d.ts` | Generated: on merge conflict, don't resolve by hand. Take either side, then run `make schema` |

---

## Day 1 — Members, accounts, auth (Part 1 §3.3–3.5, §4.1–4.3.2)

- [x] **M** Admin write API for `Membre`. Add a separate `MembreAdminSerializer` that includes `cin` (write via `set_cin`, read masked to `****4567`). Change `MembreViewSet` to a ModelViewSet whose writes are admin-only. Support photo upload with type checks: image only, max 5 MB, re-encoded with Pillow.
- [x] **M** `Encadrement` CRUD (thesis and master enrolments).
  - Chercheurs can create and edit enrolments they supervise; admins can edit any.
  - When status changes to `SOUTENU`, keep a hook ready for Part 2 (F13/F14 auto-creation, day 5).
- [x] **M** Researcher self-service: `PATCH /api/me/membre/` edits your own profile (bio, links, photo, office, phone). It must not change category, grade or CIN.
- [x] **M** Account management (super-admin): list, create (invite), set role, link to `Membre`, activate or deactivate.
  - Invites send a set-password e-mail through Django's `PasswordResetTokenGenerator`. Check it lands in Mailpit.
  - Deactivating an account kills its access immediately, because `is_active` is checked on every request.
- [x] **M** Password reset flow: `POST /api/auth/password-reset/` and `/confirm/`, plus pages `/mot-de-passe-oublie` and `/reinitialiser`.
- [x] **S** CSV import and export of members (§4.3.2). Import reports errors line by line.
- [x] Tests: CIN never appears in public endpoints, a chercheur can't edit another member, and invite plus reset works.

## Day 2 — Publications, axes, director (Part 1 §3.2, §3.6, §3.7, §4.3.3, §4.3.5)

- [x] **M** Publication write serializer:
  - nested ordered authors (member or external);
  - venue picker with create-on-the-fly;
  - keyword list;
  - axes;
  - type-specific fields, validated per type (journal needs a venue, chapter needs `titre_ouvrage` and `editeur`, and so on).
- [x] **M** Workflow brouillon → soumis → validé:
  - A chercheur creates and edits their own publications while in `BROUILLON` and submits them.
  - An admin validates or rejects. A rejection requires `motif_rejet` and sends the record back to `BROUILLON`.
  - The public API only shows `VALIDE`, which is already in place.
- [x] **M** Duplicate check on DOI and on normalised title.
- [x] **M** Export the list as BibTeX and CSV: `GET /api/publications/export.bib` and `.csv`, using the same filters as the list.
- [x] **M** Axes CRUD and member assignment. Public `/axes` and `/axes/[slug]` pages show description, leads, members, projects and publications.
- [x] **M** Director page `/directeur`, built from the `Membre` with `est_directeur=True`: photo, message, links, recent publications and axes. Edit it from the back-office, with a rich-text editor (Tiptap) for `mot_du_directeur`.
- [x] **M** Lists of doctoral and master students: `/chercheurs?categorie=DOCTORANT` already works. Add the filters by supervisor and by year, which the API already supports.
- [x] Uncomment `/axes` in `components/site/nav-links.ts`.

## Day 3 — Back-office UI for days 1–2

- [x] A reusable `DataTable` with server pagination, sort and search. Build it from `components/ui/table` plus URL state.
- [x] Forms with `zod` and a `FormField` component (label, help text, error). Validate on both client and server. *(Done without react-hook-form: the forms stay uncontrolled. `lib/validate.ts` mirrors the server's cross-field rules, and its errors use the same `FieldErrors` shape as DRF.)*
- [x] Use a `ConfirmDialog` for deletes, never `confirm()`. Use sonner toasts.
- [x] Back-office pages: `/espace/membres`, `/espace/publications` (with a validation queue tab for admins), `/espace/axes`, `/espace/comptes`, `/espace/profil` (researcher self-edit), `/espace/mes-publications`.
- [x] Register these pages in `components/espace/nav-a.ts` with the right roles.
- [x] PDF upload on a publication is **not** yours: Dev B's Document module handles the files. Show a link to it when it exists.

## Day 4 — Audit, dashboard, settings, Part 2 models

- [x] **M** Audit log coverage, §4.1. `AuditLog` and `apps.core.audit.audit()` already exist and mask CIN and passwords.
  - Add a small DRF mixin that calls `audit()` on create, update and delete, and use it on all your viewsets.
  - Also call it on login, role changes, validate and reject.
  - Add an API list plus a viewer page `/espace/journal` for super-admins.
- [x] **M** Dashboard on `/espace`:
  - real counts by type;
  - pending validations for admins;
  - upcoming events;
  - the last 10 audit entries;
  - a researcher's own drafts and rejected records.
- [x] **M** Site settings, a singleton model (§4.3.6): lab name, logo, SEO title and description, contact address and phone. The SMTP host comes from env, and the settings page only displays it.
- [x] **M** Part 2 models (`apps/reports`), §20.1:
  - `Campagne`, `StructureIdentite` (F1), `TexteRapport` (F2), `LigneBudget` (F18, 10 fixed rubrics);
  - `Brevet` (F10), `ObtentionVegetale` (F11), `Habilitation` (F12), `Convention` (F16), `Projet` (F17);
  - `TableCorrespondance` (grade→corps, indexation→impactée, type convention→rubrique) seeded with the §15.4 values;
  - `GabaritRapport`, `RapportGenere` (with `sha256` and `avec_cin`), `TelechargementRapport`.
  - Reuse what exists: F3–F6 are `Membre`/`Encadrement`, F7–F9 are `Publication` (types JOURNAL/CONF/OUVRAGE/CHAPITRE), F13/F14 are `Encadrement` with status SOUTENU (plus a thesis title field if needed), and F15 is `Evenement.organise_par_labo`.
- [x] **M** Common workflow fields on the new F-models (§14.1). Reuse `WorkflowStatut` from `apps/publications/models.py`.

## Day 5 — Part 2 rules: summary, checks, preview (§15, §16)

- [x] **M** Campaign lifecycle: `PREPARATION → SAISIE_OUVERTE → REVUE → CLOTUREE`. Opening, closing and reopening are super-admin only and audit-logged. Closing locks the year's records (`VERROUILLE`).
- [x] **M** `GET /api/report/{year}/summary`: every number in the summary table is computed from validated records using the §15.1 rules. Never typed by hand.
- [x] **M** `GET /api/report/{year}/checks`: blocking checks and warnings exactly as listed in §15.3. This includes "F2 text quotes a different number than computed" and the duplicate DOI or normalised-title check.
- [x] **M** `GET /api/report/{year}/preview`: all sections, in the order the template defines.
- [x] **S** Auto-reuse (§15.5): a doctorant moving to `SOUTENU` creates a pre-filled thesis record; axes fill F2's research themes; the director fills F1's lab head.
- [x] UI:
  - `/espace/rapports/campagnes`, plus forms for F1, F2, F10–F12, F16–F18 (F2 has a live 500-character counter);
  - `/espace/rapports/{year}/controles` (errors and warnings);
  - `/espace/rapports/{year}/apercu`.

## Day 6 — Part 2 generation and download (§17)

- [x] **M** *(Done with python-docx, built in code from the JSON gabarit, not docxtpl.)* DOCX generation with `docxtpl`, from a template you build in Word that copies the 2025 report layout. Save it as `backend/apps/reports/templates/rapport_2025.docx`; `.gitignore` only ignores `.docx` files at the repo root.
  - numbering generated from section order;
  - table headers repeated on every page;
  - no truncation;
  - total lines such as "Nombre total des enseignants-chercheurs corps A : n".
- [x] **M** A watermark "PROVISOIRE – NON VALIDÉ" on drafts. Final versions only once all blocking checks pass and the campaign is closed.
- [x] **S** PDF through Gotenberg: add the `gotenberg/gotenberg` service under your marked line in compose and convert the generated DOCX. One Excel/CSV file per table with `openpyxl`, and a ZIP of everything.
- [x] **M** "Rapports" page with the versions list (year, vN, draft or final, date, author, size, SHA-256).
  - Store the files under `PRIVATE_ROOT`. Download through a **signed 10-minute link**: your permission-checked endpoint returns `apps.core.files.signed_url(path, filename=...)`. `/api/files/<token>/` already serves it and rejects expired or forged tokens.
  - A 403 when the role isn't allowed: only director and super-admin get the version with CIN; admins get the version without CIN.
  - The download history is logged (`TelechargementRapport` + `audit(user, "download", rapport, diff={"format": ...})`).
  - The file name is `LIMTIC_Rapport_activite_{année}_v{n}_{provisoire|final}.docx`.
- [x] **M** CIN at rest: with-CIN files are stored encrypted (Fernet) and decrypted when served. The SHA-256 is computed on the plaintext.
- [x] **S** CSV import of 2025 data (§17.8) with a line-by-line report. Build an **anonymised** CSV with fake names and fake CINs that reproduces the Annex E totals (12 / 30 / 27 / 15 / 15 …) and keep it in `backend/apps/reports/fixtures/`. Annex E acceptance test: import, then the summary equals the expected values.

## Day 7 — Merge and finish

- [x] Rebase on `main` once Dev B has merged, or merge first if you're ready earlier. Run `make schema`, `make test-back` and `make test-front`.
- [x] `docker compose down -v && docker compose up -d --build && make seed`, then click through every page as visitor, chercheur and admin. *(2026-12-06: 33 public pages, 6 chercheur and 13 admin pages, plus one detail page per list. Found and fixed: a published document linked a chercheur to a locked verification page that stayed on "Chargement…".)*
- [x] Extend `seed` with demo Part 2 data: an open 2026 campaign, a few patents, conventions, projects and budget lines.
- [x] Update README with any new commands and env vars.
