# Part 3 — search engine evaluation (§31)

Status: **lexical (level 1), semantic and hybrid (level 2) measured**. Per §31.4, each component was added and measured one at a time, starting from the lexical baseline. Default mode: **hybrid**.

## How to reproduce

```bash
docker compose exec api python manage.py seed            # axes, members
docker compose exec api python manage.py seed_documents  # 15 generated PDFs, processed and published
cd backend && uv run python ../eval/run_eval.py --details
cd backend && uv run python ../eval/run_eval.py --min-sim 0.80   # threshold calibration
```

`run_eval.py` runs every query in-process through `apps.documents.search.search()` with admin visibility, so every corpus document can be judged. It prints markdown tables.

## Test set

| File | Content |
|---|---|
| `eval/corpus.csv` | 15 **generated** PDFs: 11 EN, 4 FR, 1 thesis, mixed visibility. Built by `backend/apps/documents/demo_corpus.py`, with invented content that mirrors the Annex H topics. |
| `eval/queries.csv` | 36 queries. Breakdown: 18 exact, 9 cross-lingual (FR→EN and EN→FR), 2 synonym/paraphrase, 3 natural-language, 4 acronym. Annex H queries 1–10 are included as q01–q10. |
| `eval/qrels.csv` | Graded relevance: 2 = very relevant, 1 = relevant. One annotator: the developer. |

**Limits.**
- The spec asks for ≥ 100 real lab documents and 2 annotators (§31.1–31.2). Real manuscripts are not allowed in the repo, so this run uses a small synthetic corpus. Re-run the harness on the protected test corpus once it exists.
- Most queries have one relevant document, so **P@10 cannot exceed 0.1–0.2**. With this corpus P@10 is not comparable to the 0.60 threshold. nDCG@10 is the meaningful number here.

## Results (lexical, 2026-11-30)

Each configuration adds one component (feature flags in settings: `SEARCH_RELAXED_FALLBACK`, `SEARCH_FUZZY_FALLBACK`). The baseline already includes stop-word removal and accent folding.

| Configuration | nDCG@10 | P@10 | nDCG@10 EN (n=20) | nDCG@10 FR (n=16) |
|---|---|---|---|---|
| `lexical-AND`: BM25, implicit AND, field boosts | 0.508 | 0.053 | 0.674 | 0.302 |
| `+OR-fallback`: OR when no document has every term | 0.766 | 0.086 | 0.874 | 0.630 |
| `+fuzzy`: edit distance 1–2 when still empty (default) | **0.849** | 0.094 | 0.874 | 0.818 |

nDCG@10 by query category:

| Category | AND | +OR | +fuzzy |
|---|---|---|---|
| exact (18) | 0.795 | 0.931 | 0.931 |
| cross-lingual (9) | 0.000 | 0.444 | 0.778 |
| natural language (3) | 0.333 | 1.000 | 1.000 |
| synonym (2) | 0.000 | 0.398 | 0.398 |
| acronym (4) | 0.750 | 0.750 | 0.750 |

Response time measured in-process: median 16 ms, p95 23 ms (15 docs, laptop).

Both fallbacks improve the metrics, so both stay on. The UI tells the user when a fallback was used ("résultats contenant une partie des termes", "résultats approchés").

## Results (semantic and hybrid, 2026-12-01)

Model: `intfloat/multilingual-e5-small` (384 dimensions), run locally on CPU in the worker and the API. No document text leaves the server (§23, "traitement local"). Passages (200–300 words) and a title + abstract vector per document are stored in pgvector columns. A document matches semantically through its best passage or its document vector, if the cosine similarity is ≥ `SEARCH_SEMANTIC_MIN_SIM` (0.82). Hybrid = reciprocal rank fusion (k = 60) of the BM25 ranking (with both fallbacks) and the semantic ranking.

| Configuration | nDCG@10 | P@10 | nDCG@10 EN (n=20) | nDCG@10 FR (n=16) |
|---|---|---|---|---|
| `+fuzzy` (lexical, previous default) | 0.849 | 0.094 | 0.874 | 0.818 |
| `semantic` alone | 0.924 | 0.111 | 0.950 | 0.891 |
| `hybrid` (new default) | **0.929** | 0.114 | 0.950 | 0.903 |

| Category | +fuzzy | semantic | hybrid |
|---|---|---|---|
| exact (18) | 0.931 | 0.990 | 0.990 |
| cross-lingual (9) | 0.778 | 0.889 | **0.937** |
| natural language (3) | 1.000 | 1.000 | 1.000 |
| synonym (2) | 0.398 | 0.714 | 0.592 |
| acronym (4) | 0.750 | 0.750 | 0.750 |

Response time in-process, query embedding included: median 19 ms, p95 39 ms (15 docs, laptop CPU). The first query after a restart also loads the model (about 2 s).

**Threshold calibration.**

| `SEARCH_SEMANTIC_MIN_SIM` | 0.78 | 0.80 | **0.82** | 0.84 | 0.86 |
|---|---|---|---|---|---|
| semantic nDCG@10 | 0.982 | 0.974 | 0.924 | 0.841 | 0.781 |
| hybrid nDCG@10 | 0.958 | 0.951 | 0.929 | 0.910 | 0.904 |

Lower thresholds score higher here only because a 15-document corpus rewards returning almost everything. e5 similarities are compressed: the off-topic query *recette de couscous au poulet* reaches 0.818 on unrelated papers, so 0.80 would return 4 irrelevant documents. 0.82 is the lowest value that returns nothing for off-topic queries (*football match results*: max 0.771). **Caveat:** the threshold was tuned on the same 36 queries that are reported, which overfits. Re-calibrate on the real lab corpus.

**Decision.** Hybrid is the default (`SEARCH_DEFAULT_MODE`). It beats lexical on every category except acronyms, where it ties, and it keeps exact matches at the top. The visitor can pick *lexical*, *sémantique* or *hybride* on `/recherche`. Each component has a flag in settings: `EMBEDDINGS_ENABLED`, `SEARCH_DEFAULT_MODE`, `AUTO_SUMMARY_ENABLED`, `AUTO_KEYWORDS_ENABLED`, `AXE_SUGGESTION_ENABLED`. With `EMBEDDINGS_ENABLED=false`, everything falls back to lexical.

**Enrichments built on the same model** (no extra dependency):
- extractive summary: the sentences closest to the document centroid, at most 6 sentences and 250 words, and only when there is no author abstract. Labelled "Résumé automatique (extractif)".
- keywords: n-grams seen at least twice, ranked by similarity to the document (KeyBERT method), 6 per document, only when the author gave none.
- axis suggestion: similarity to `AxeRecherche.description_pour_classement`, at most 2 axes above 0.80. They are stored unvalidated, and an admin confirms them on the verification screen.

These enrichments are not measured by the harness: they need human judgement on real documents.

## Confidentiality

`backend/tests/test_documents_leak.py` is a blocking test, and it reports **0 leaks**. It puts a unique token in private, internal and draft documents, and in the body of a "résumé seul" document. It then checks every anonymous read path for that token: search results, counts, facets, snippets, fuzzy search, suggestions and "Vouliez-vous dire", themes, list, similar documents, detail and file download. The search checks run in all three modes: lexical, semantic and hybrid.

The semantic query uses the same SQL visibility filter as BM25, in its own statement. For "résumé seul" documents, the closest passage is never shown as an excerpt, only the abstract.

Visibility is filtered in SQL inside the BM25 query, before ranking and facets. `statut` and `visibilite` are indexed as literal fields, so the filter is pushed into the index.

## Error analysis (lexical configuration, before semantic search)

| Query | Problem | Cause | Planned fix |
|---|---|---|---|
| q09 *résumé automatique de textes* | summarization paper not found | FR query, EN document, no shared word | semantic search (e5 multilingual), lexicon synonyms |
| q21 *arabic speech recognition* | no result | EN query, FR document | same |
| q28 *apprentissage fédéré données médicales* | wrong documents | the OR fallback matches the common word "données" in other FR documents | semantic search; IDF already ranks them low |
| q32 *XAI* | no result | the acronym is absent from the text ("explainable AI") | thematic lexicon of acronyms (§25.5) |
| q01 *segmentation de gliomes* | glioma ranked 2nd | no stemming: "gliomes" ≠ "glioma", so only "segmentation" matches | per-language stemming (see deviations) |

**Still weak with hybrid:** q32 *XAI* (0.00: the acronym appears nowhere, and the embedding model does not expand it either. Needs the acronym lexicon). q09 *résumé automatique de textes* (0.39) and q28 *apprentissage fédéré données médicales* (0.43): lexical noise on common French words pulls hybrid below semantic alone. Down-weighting fallback lexical hits in the fusion (weights 0.5 and 0.25) was measured and changed nothing (0.929): the summarization paper is also ranked low by the semantic side. Not kept.

## Deviations from the spec

- **No stemming or lemmatisation (§26.1).** The BM25 fields use `pdb.simple('ascii_folding=true')`: lowercase plus accent removal. A pg_search tokenizer has one stemmer per field, and the corpus mixes FR and EN. Per-language columns, or a second aliased field with a stemmer, would be the next step.
- **Facet counts** use SQL `GROUP BY` on the visible result set instead of `pdb.agg`. Both work on pg_search 0.27.1, and both are computed after the visibility filter. The ORM version is simpler to join with axes and authors.
- **Truncation (`segm*`)** uses `paradedb.regex` on each field. The query-string parser (`pdb.parse`) is never given user text: in the spike, `titre:imag*` silently matched nothing and an unbalanced parenthesis raised an error.
- **Facet cap.** Facets and ranking consider the top 1000 BM25 hits (`MAX_CANDIDATES`), which is enough for a lab corpus.
- **"Similar documents"** uses the title + abstract vectors, filtered by visibility. It falls back to shared keywords and axes when vectors are off or missing.
- **No HNSW index.** The `embedding` columns are dimensionless, so the model can be changed without a migration. An exact scan is fast below about 100k passages. After changing the model, run `python manage.py reindex_vectors --all`.
- **OCR (RS-14)** is out of scope. A scanned PDF fails with an explicit "Aucun texte extractible (PDF scanné ?)" message.

## pg_search 0.27.1 spike (summary)

| Feature | Confirmed syntax |
|---|---|
| Field boosts | `paradedb.boost(3, paradedb.match('titre', %s))` |
| AND / OR / NOT | `paradedb.boolean(must => ARRAY[...], should => ..., must_not => ...)` |
| Exact phrase | `paradedb.phrase('texte', %s)` |
| Prefix | `paradedb.regex('titre', 'segm.*')` |
| Fuzzy | `paradedb.match('titre', %s, distance => 1)` |
| Snippets | `pdb.snippet(texte, start_tag => …, end_tag => …)` (HTML-escaped output) |
| Score | `pdb.score(id)` |
| Facets | `pdb.agg('{"terms":{"field":"langue"}}')` works; not used (see above) |
| Filter pushdown | literal fields (`visibilite::pdb.literal`): the EXPLAIN plan shows `term_set` inside the Tantivy query |

`key_field` is deprecated since 0.26 and is a no-op. A pytest asserts that the step-1 query shape (BM25 tree + visibility filter) plans as a `ParadeDB` custom scan.
