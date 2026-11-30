# Part 3 — search engine evaluation (§31)

Status: **lexical baseline (level 1) measured**. Semantic and hybrid search (Day 5) are not built yet, so their rows are empty. Per §31.4, each NLP component must be added and measured one at a time, starting from this baseline.

## How to reproduce

```bash
docker compose exec api python manage.py seed            # axes, members
docker compose exec api python manage.py seed_documents  # 15 generated PDFs, processed and published
cd backend && uv run python ../eval/run_eval.py --details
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

## Confidentiality

`backend/tests/test_documents_leak.py` is a blocking test, and it reports **0 leaks**. It puts a unique token in private, internal and draft documents, and in the body of a "résumé seul" document. It then checks every anonymous read path for that token: search results, counts, facets, snippets, fuzzy search, suggestions and "Vouliez-vous dire", themes, list, similar documents, detail and file download.

Visibility is filtered in SQL inside the BM25 query, before ranking and facets. `statut` and `visibilite` are indexed as literal fields, so the filter is pushed into the index.

## Error analysis (final configuration)

| Query | Problem | Cause | Planned fix |
|---|---|---|---|
| q09 *résumé automatique de textes* | summarization paper not found | FR query, EN document, no shared word | semantic search (e5 multilingual), lexicon synonyms |
| q21 *arabic speech recognition* | no result | EN query, FR document | same |
| q28 *apprentissage fédéré données médicales* | wrong documents | the OR fallback matches the common word "données" in other FR documents | semantic search; IDF already ranks them low |
| q32 *XAI* | no result | the acronym is absent from the text ("explainable AI") | thematic lexicon of acronyms (§25.5) |
| q01 *segmentation de gliomes* | glioma ranked 2nd | no stemming: "gliomes" ≠ "glioma", so only "segmentation" matches | per-language stemming (see deviations) |

## Deviations from the spec

- **No stemming or lemmatisation (§26.1).** The BM25 fields use `pdb.simple('ascii_folding=true')`: lowercase plus accent removal. A pg_search tokenizer has one stemmer per field, and the corpus mixes FR and EN. Per-language columns, or a second aliased field with a stemmer, would be the next step.
- **Facet counts** use SQL `GROUP BY` on the visible result set instead of `pdb.agg`. Both work on pg_search 0.27.1, and both are computed after the visibility filter. The ORM version is simpler to join with axes and authors.
- **Truncation (`segm*`)** uses `paradedb.regex` on each field. The query-string parser (`pdb.parse`) is never given user text: in the spike, `titre:imag*` silently matched nothing and an unbalanced parenthesis raised an error.
- **Facet cap.** Facets and ranking consider the top 1000 BM25 hits (`MAX_CANDIDATES`), which is enough for a lab corpus.
- **"Similar documents"** is a lexical stand-in: shared keywords and axes, filtered by visibility. The vector version is Day 5.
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
