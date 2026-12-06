"""Search evaluation harness (§31): nDCG@10 and P@10 per mode, per query language, per category.

Needs the demo corpus in the database (`python manage.py seed_documents`). Run from backend/:

    uv run python ../eval/run_eval.py            # prints a markdown table
    uv run python ../eval/run_eval.py --details  # plus per-query rows for error analysis

Queries run with admin visibility, so every corpus document can be judged. P@10 counts
relevance >= 1 over 10 slots.
"""

import argparse
import csv
import math
import os
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.test import override_settings  # noqa: E402

from apps.documents.demo_corpus import CORPUS, demo_doi  # noqa: E402
from apps.documents.models import Document  # noqa: E402
from apps.documents.search import search  # noqa: E402

# Configurations measured one component at a time (§31.4): (search mode, settings overrides).
MODES = {
    "lexical-AND": ("lexical", {"SEARCH_RELAXED_FALLBACK": False, "SEARCH_FUZZY_FALLBACK": False}),
    "+OR-fallback": ("lexical", {"SEARCH_RELAXED_FALLBACK": True, "SEARCH_FUZZY_FALLBACK": False}),
    "+fuzzy": ("lexical", {}),
    "semantic": ("semantic", {}),
    "hybrid": ("hybrid", {}),
}
K = 10
EVALUATOR = SimpleNamespace(is_authenticated=True, is_admin=True)


def read(name):
    with (HERE / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ndcg(ranked: list[str], rels: dict[str, int]) -> float:
    dcg = sum((2 ** rels.get(d, 0) - 1) / math.log2(i + 2) for i, d in enumerate(ranked[:K]))
    ideal = sorted(rels.values(), reverse=True)[:K]
    idcg = sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(ideal))
    return dcg / idcg if idcg else 0.0


def precision(ranked: list[str], rels: dict[str, int]) -> float:
    return sum(1 for d in ranked[:K] if rels.get(d, 0) > 0) / K


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--min-sim", type=float, default=None,
                        help="Override SEARCH_SEMANTIC_MIN_SIM (threshold calibration).")
    args = parser.parse_args()

    queries = read("queries.csv")
    qrels = defaultdict(dict)
    for row in read("qrels.csv"):
        qrels[row["query_id"]][row["doc_key"]] = int(row["relevance"])
    by_doi = {demo_doi(e[0]): e[0] for e in CORPUS}
    key_by_id = {d.id: by_doi[d.doi] for d in Document.objects.filter(doi__in=list(by_doi))}
    if not key_by_id:
        sys.exit("No demo corpus found: run `python manage.py seed_documents` first.")

    rows = []
    parser_min = args.min_sim
    for mode, (search_mode, flags) in MODES.items():
        if parser_min is not None:
            flags = {**flags, "SEARCH_SEMANTIC_MIN_SIM": parser_min}
        for q in queries:
            with override_settings(**flags):
                res = search(EVALUATOR, q["query"], params={}, page_size=K, log=False,
                             mode=search_mode)
            ranked = [key_by_id.get(r["document"].id, "?") for r in res["results"]]
            rels = qrels[q["id"]]
            rows.append({**q, "mode": mode, "ndcg": ndcg(ranked, rels),
                         "p10": precision(ranked, rels), "ms": res["duree_ms"],
                         "top3": ", ".join(ranked[:3]) or "—", "expected": ", ".join(rels)})

    def table(group_key):
        groups = defaultdict(list)
        for r in rows:
            groups[(r["mode"], r[group_key] if group_key else "all")].append(r)
        out = [f"| mode | {group_key or 'set'} | n | nDCG@10 | P@10 |", "|---|---|---|---|---|"]
        order = list(MODES)
        for (mode, g), rs in sorted(groups.items(), key=lambda kv: (order.index(kv[0][0]), kv[0][1])):
            n = len(rs)
            out.append(f"| {mode} | {g} | {n} | {sum(r['ndcg'] for r in rs) / n:.3f} | "
                       f"{sum(r['p10'] for r in rs) / n:.3f} |")
        return "\n".join(out)

    print(table(None), "\n")
    print(table("lang"), "\n")
    print(table("category"), "\n")
    times = sorted(r["ms"] for r in rows)
    print(f"Response time (in-process): median {times[len(times) // 2]} ms, "
          f"p95 {times[int(len(times) * 0.95) - 1]} ms\n")
    if args.details:
        print("| id | query | nDCG@10 | top 3 | expected |\n|---|---|---|---|---|")
        for r in rows[-len(queries):]:  # last configuration
            print(f"| {r['id']} | {r['query']} | {r['ndcg']:.2f} | {r['top3']} | {r['expected']} |")


if __name__ == "__main__":
    main()
