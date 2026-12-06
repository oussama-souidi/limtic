# Dev B — Part 3 (document search engine) + events and contact (Part 1 §3.8, §3.9)

Branch: `feat/b-recherche` (from `main`). Deadline: day 7.
Priorities follow the spec: **M** (must) first, **S** (should) when M is done. Skip **C**.

Before starting, read `CLAUDE.md`, `docs/PLAN.md`, and spec chapters 22–34. **File ownership** is in `docs/TASKS-A.md`. Stay in your own apps and routes. In shared files, only touch the lines marked `Dev B`.

The rule from §31.4 is a gate: ship the **lexical baseline and measure it** before adding any NLP component, then measure each component as you add it.

## Day 1 — Documents app, upload, storage, job queue (RS-01, RS-02, RS-07, RS-11)

- [x] Create `backend/apps/documents` and add it at the `Dev B` lines in `settings.py` and `urls.py`. Add uv dependencies: `pymupdf`, `python-magic` (or a manual `%PDF-` magic-byte check), `lingua-language-detector`.
- [x] **M** Models (§28):
  - `Document`: type, title, language, year, visibility, embargo end date, status, author abstract, auto abstract, abstract origin, page count, rights attestation with date, pipeline version, created by and when, published at.
    - `publication = OneToOneField("publications.Publication", null=True, related_name="document")`.
    - `encadrement = ForeignKey("lab.Encadrement", null=True)` for theses and master's dissertations.
  - `DocumentFichier`: versions, sha256, size, path under `PRIVATE_ROOT`, current flag.
  - `DocumentAuteur`: member or external author, plus role.
  - `DocumentMotCle` (reuse `publications.MotCle`), `DocumentAxe` (score, validated), `Passage` (order, start and end pages, language, text, `embedding vector(768)` added later), `TraitementJob` (step, status, attempts, message, timestamps), `RequeteLog`.
- [x] **M** Visibility enum: `PUBLIC`, `PUBLIC_RESUME`, `INTERNE`, `PRIVE`. The default is `PRIVE`.
  - One function `visible_documents(user)` returns the queryset filter.
  - **Every** read path uses it: list, detail, search, facets, suggestions, similar documents, file download.
- [x] **M** Upload `POST /api/documents/` (multipart):
  - up to 20 files at once;
  - checks the `%PDF-` magic bytes, not the extension;
  - max size 100 MB, set in settings;
  - computes SHA-256, then warns on duplicates by hash, DOI or normalised title;
  - stores outside the web root;
  - creates a `TraitementJob`.
  - Researchers upload their own documents with status *À vérifier*; admins can upload anything.
- [x] **M** Job queue in Postgres, with no Redis:
  - Add a management command `process_jobs` that loops on `SELECT … FOR UPDATE SKIP LOCKED` over pending jobs.
  - Retry 3 times, then resume at the failed step.
  - Add a `worker` service in `docker-compose.yml` under the `Dev B` comment. It uses the same image as `api` with command `python manage.py process_jobs`.
- [x] **M** File download `GET /api/documents/{id}/file/`.
  - It checks visibility. `PUBLIC_RESUME` → 403.
  - It returns `apps.core.files.signed_url(path, filename=...)`. The foundation's `/api/files/<token>/` serves the file for 10 minutes. Don't write another file-serving view.
- [x] **M** Audit (§30.2): call `apps.core.audit.audit(user, action, document)` on upload, publish, withdraw, visibility change and download.
- [x] **M** End-of-embargo job: switch documents to their planned visibility when the date is reached. The worker checks this on each loop.

## Day 2 — Extraction pipeline (RS-03, RS-04, RS-05, RS-18)

- [x] **M** Text extraction per page with PyMuPDF, keeping the page number.
  - Clean up: repeated headers, footers and page numbers; de-hyphenation; Unicode NFKC normalisation.
  - Read two-column pages using PyMuPDF block sorting.
  - Detect the bibliography section and store it separately.
- [x] **M** Metadata:
  - title: largest text on page 1;
  - authors: the lines after the title, matched to `Membre` by normalised name;
  - year and DOI: regex `10\.\d{4,9}/\S+`;
  - author keywords: the "Keywords" / "Mots-clés" / "Index Terms" section.
  - Each field gets a confidence value (green, orange, red).
- [x] **M** Author abstract in FR and EN: look for "Résumé" / "Abstract" in the first pages (3 pages for articles, 15 for theses), up to the next heading.
- [x] **M** Language detection per document and per passage.
- [x] **S** Passages of 200–300 words with 15–20% overlap that never cross a section boundary. Each passage keeps its start and end pages.
- [x] Status flow `TELEVERSE → EN_TRAITEMENT → A_VERIFIER | ECHEC`, with a clear error message for protected, corrupt or unreadable PDFs. Notify the uploader by e-mail when processing finishes (check Mailpit).
- [x] Tests with 5–6 small public-domain PDFs in `backend/tests/fixtures/pdfs/` (six CC BY 4.0 arXiv papers, credits in its README). arXiv papers are OK; **no** lab manuscripts.

## Day 3 — Lexical index and search API (RS-08, RS-09, RS-12)

- [x] **M** `pg_search` BM25 index through a raw SQL migration.
  - Do a **30-minute spike first** with the docs of the installed version (`pg_search` 0.27.1 on PG18).
  - The spike confirms: field boosts (title ×3, keywords ×2.5, abstract ×2, authors ×2, text ×1, bibliography ×0.2), OR/NOT, phrases, prefix, fuzzy matching, snippets, facet counts.
  - If something is missing, write down the deviation in the eval report. Don't switch engines.
- [x] **M** `GET /api/search?q=&type=&annee=&axe=&langue=&page=&sort=`:
  - field syntax `auteur:` `annee:` `type:` `axe:` `langue:` parsed in Python into filters, with escaping;
  - facets with counts, **computed after the visibility filter**;
  - highlighted snippet with page number;
  - server-side pagination at 10, 20 or 50.
  - For `PUBLIC_RESUME` documents the snippet may only come from the abstract, never from passages.
- [x] **M** `GET /api/themes`: axes plus keyword themes, with document counts and recent documents.
- [x] **M** **Leak test**, which must pass at 0: a private or internal document never appears for an anonymous user, in results, facets, counts, suggestions, similar documents or snippets.
- [x] **S** `GET /api/search/suggest?q=`: autocomplete on titles, keywords and authors in under 200 ms, plus "Vouliez-vous dire".
- [x] Log anonymous queries without identity or IP (`RequeteLog`).

## Day 4 — Search UI and document back-office (RS-06, RS-09, RS-10, RS-12)

- [x] **M** `/recherche`:
  - search bar with a mode selector (lexical / semantic / hybrid; semantic is disabled until day 5);
  - collapsible facets (a sheet on mobile);
  - results with highlighted snippet, page number and badges;
  - result count and response time;
  - suggestions when nothing matches;
  - shareable URL (query, mode and filters in `searchParams`).
- [x] **M** `/documents/[id]`:
  - metadata, abstract with its origin label and a tab per language;
  - clickable keywords and axes;
  - PDF download if visibility allows, BibTeX, a citation to copy;
  - a link to the publication or thesis record.
- [x] **M** `/thematiques`.
- [x] **M** Back-office `/espace/documents`: list with filters (status, type, year, uploader), multi-file drag-and-drop upload with progress, and processing status.
- [x] **M** **Verification screen** `/espace/documents/[id]/verifier`:
  - the PDF on the left (`<iframe>` of the signed URL is fine);
  - editable fields on the right, each with a confidence colour;
  - abstract per language, keywords add/remove, suggested axes with checkboxes;
  - visibility, embargo date and the rights attestation checkbox;
  - buttons Save draft, Publish (admins) and Reprocess.
- [x] Register these pages in `components/espace/nav-b.ts`. Uncomment `/recherche` in `components/site/nav-links.ts`.

## Day 5 — NLP level 2, measured one component at a time (RS-15…RS-21)

- [x] **S** Embeddings: `sentence-transformers` with `intfloat/multilingual-e5-base` (768 dimensions), running only in the worker. *Done with `multilingual-e5-small` (384 dims, configurable via `EMBEDDING_MODEL`); the API also loads it to embed queries.*
  - Cache the model in a named volume.
  - Use the `query: ` and `passage: ` prefixes.
  - Store passage vectors in pgvector with an HNSW cosine index.
- [x] **S** Semantic search, then hybrid search with RRF (k = 60) in Python over the BM25 and vector rankings, with a minimum similarity threshold.
- [x] **S** "Pourquoi ce résultat ?": matched terms, the closest passage, and each component's share of the score.
- [x] **S** Similar documents: top 5 by title+abstract vectors, respecting visibility.
- [x] **S** Automatic keywords with KeyBERT or YAKE (5–10); extractive summary when there is no author abstract (TextRank via `sumy`, labelled "Résumé automatique (extractif)"); axis suggestion by cosine similarity to `AxeRecherche.description_pour_classement`.
- [x] Keep a feature flag per component in settings, so a component that doesn't improve the metrics can be switched off.

## Day 6 — Evaluation, events, contact

- [x] **M** Evaluation harness (RS-13, §31), in `eval/`:
  - `corpus.csv`, which lists public PDFs only;
  - `queries.csv`, at least 30 queries covering exact terms, synonyms, natural-language questions, FR→EN and acronyms (start from Annex H);
  - `qrels.csv` with relevance 0/1/2;
  - `run_eval.py`, which outputs nDCG@10 and P@10 per mode and per language, plus a markdown table for the report.
- [x] **M** Events (§3.8, §4.3.4):
  - admin CRUD with a Tiptap description;
  - multi-photo upload with captions and drag-to-reorder;
  - speakers;
  - programme as rich text or PDF.
  - Public `/evenements` (upcoming and past) and `/evenements/[slug]` (gallery). Status comes from the dates, which is already in the model.
- [x] **M** Contact (§3.9), in a new `apps/contact`:
  - form with name, e-mail, subject and message;
  - spam protection: honeypot field plus DRF throttle scope `contact`;
  - stores a `ContactMessage` and e-mails the lab;
  - back-office `/espace/messages` with a read/unread state.
  - Public `/contact`: address, phone, OpenStreetMap embed, social links.
- [x] Put your strings in `messages/fr/events.ts` and `contact.ts`. They're already registered in `messages/fr/index.ts`, so don't edit that file.
- [x] Uncomment `/evenements` and `/contact` in `nav-links.ts`.

## Day 7 — Merge and finish

- [x] Merge or rebase on `main`, run `make schema`, `make test-back` and `make test-front`.
- [x] `docker compose down -v && docker compose up -d --build && make seed`. Add the demo PDFs to the seed (`seed_documents` command) so search works on a fresh clone.
- [x] Walk through the end-to-end scenario from Annex G (results in `docs/livrables/rapport-tests.md` §8).
- [x] Write `docs/EVALUATION.md` with metrics per component, per language, and an error analysis.
