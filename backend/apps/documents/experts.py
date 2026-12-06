"""Expert finder: lab members ranked by how close their documents are to a topic.

Each published document has one vector (title + abstract, see `enrichment._doc_vector`). A
member's score is their best document's similarity, so one strong match beats many weak ones.
Only documents the requester may search count: a private document never reveals its author's
topic to a visitor. No LLM involved.
"""

from django.conf import settings
from django.db import connection

from apps.lab.models import Membre

from . import embeddings
from .access import search_scope
from .models import Document

LIMIT, DOCS_PER_MEMBER = 8, 3


def find_experts(user, topic: str) -> list[dict]:
    if not embeddings.enabled() or not topic.strip():
        return []
    levels, own = search_scope(user)
    vec = embeddings.to_sql(embeddings.embed([topic], kind="query")[0])
    sql = """
        SELECT a.membre_id, d.id, 1 - (d.embedding <=> %s::vector) AS sim
        FROM documents_document d
        JOIN documents_documentauteur a ON a.document_id = d.id
        JOIN lab_membre m ON m.id = a.membre_id
        WHERE d.embedding IS NOT NULL AND d.statut = %s
          AND (d.visibilite = ANY(%s) OR d.id = ANY(%s))
          AND m.statut = %s
          AND 1 - (d.embedding <=> %s::vector) >= %s
        ORDER BY sim DESC, d.id"""
    with connection.cursor() as cur:
        cur.execute(sql, [vec, Document.Statut.PUBLIE, levels, own, Membre.Statut.ACTIF, vec,
                          settings.SEARCH_SEMANTIC_MIN_SIM])
        rows = cur.fetchall()
    per_member: dict[int, list[tuple[int, float]]] = {}
    for membre_id, doc_id, sim in rows:  # already best first
        per_member.setdefault(membre_id, []).append((doc_id, float(sim)))
    ranked = sorted(per_member.items(), key=lambda kv: (-kv[1][0][1], -len(kv[1]), kv[0]))[:LIMIT]
    membres = Membre.objects.in_bulk([m for m, _ in ranked])
    doc_ids = {d for _, docs in ranked for d, _ in docs[:DOCS_PER_MEMBER]}
    titles = dict(Document.objects.filter(id__in=doc_ids).values_list("id", "titre"))
    return [{"membre": membres[m], "score": round(docs[0][1], 3), "nb_documents": len(docs),
             "documents": [{"id": d, "titre": titles[d], "similarite": round(s, 3)}
                           for d, s in docs[:DOCS_PER_MEMBER]]}
            for m, docs in ranked]
