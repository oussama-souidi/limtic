"""Questions and answers over the public corpus (§26.7, RS-28, optional level 3).

The answer is written only from retrieved passages, cites them as [n] (document and page),
and the service refuses when no passage is close enough. The model runs locally (Ollama, see
the `llm` compose profile): no document text leaves the server. When the model is not
reachable, the endpoint still returns the passages themselves ("extraits" mode).

Corpus: published documents whose visibility is PUBLIC, whoever asks. PUBLIC_RESUME full text,
internal, private and embargoed documents never reach the prompt.
"""

import json
import logging
import re
import urllib.error
import urllib.request

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.db import connection

from . import embeddings
from .access import search_scope
from .models import Document, Visibilite
from .pipeline import detect_language

log = logging.getLogger(__name__)

WARNING = "Réponse générée automatiquement : vérifier dans les sources."
REFUSAL = ("Aucun passage des documents publics ne répond assez précisément à cette question. "
           "Reformulez-la ou utilisez la recherche.")
# Said in the question's own language: a French rule after an English question pulls the
# answer into French.
LANG_RULE = {
    "fr": "Réponds en français. Termine chaque phrase par le numéro de sa source, par exemple [1].",
    "en": "Answer in English. End every sentence with the number of its source, for example [1].",
}
CITATION_RE = re.compile(r"\[(\d+)\]")
SYSTEM_PROMPT = (
    "Tu réponds aux questions sur les travaux d'un laboratoire de recherche. "
    "Utilise UNIQUEMENT les sources numérotées fournies. Après chaque affirmation, cite la "
    "source entre crochets, par exemple [1] ou [2]. Si les sources ne permettent pas de "
    "répondre, réponds exactement : JE NE SAIS PAS. Réponds dans la langue de la question, "
    "en 3 à 6 phrases, sans inventer de faits."
)


def public_levels() -> list[str]:
    """Narrowed from the shared visibility rules: the visitor scope, minus résumé-only."""
    levels, _ = search_scope(AnonymousUser())
    return [lv for lv in levels if lv == Visibilite.PUBLIC]


def retrieve(question: str, k: int | None = None) -> list[dict]:
    """Closest passages of public documents above the similarity threshold, best first."""
    if not embeddings.enabled():
        return []
    k = k or settings.QA_SOURCES
    vec = embeddings.to_sql(embeddings.embed([question], kind="query")[0])
    sql = """
        SELECT p.id, p.document_id, p.page_debut, p.texte, 1 - (p.embedding <=> %s::vector) AS sim
        FROM documents_passage p
        JOIN documents_document d ON d.id = p.document_id
        WHERE p.embedding IS NOT NULL AND d.statut = %s AND d.visibilite = ANY(%s)
          AND 1 - (p.embedding <=> %s::vector) >= %s
        ORDER BY sim DESC, p.id
        LIMIT %s"""
    with connection.cursor() as cur:
        cur.execute(sql, [vec, Document.Statut.PUBLIE, public_levels(), vec,
                          settings.QA_MIN_SIM, k])
        rows = cur.fetchall()
    titles = dict(Document.objects.filter(id__in={r[1] for r in rows}).values_list("id", "titre"))
    return [{"n": i + 1, "passage_id": pid, "document_id": did, "titre": titles.get(did, ""),
             "page": page, "texte": texte, "similarite": round(float(sim), 3)}
            for i, (pid, did, page, texte, sim) in enumerate(rows)]


def build_prompt(question: str, sources: list[dict]) -> str:
    blocks = [f"[{s['n']}] {s['titre']} (p. {s['page']})\n{s['texte']}" for s in sources]
    # Small local models follow the citation rule better when it comes right after the question.
    return ("Sources :\n\n" + "\n\n".join(blocks) + f"\n\nQuestion : {question}\n\n"
            + LANG_RULE.get(detect_language(question), LANG_RULE["fr"]))


def generate(prompt: str) -> str | None:
    """Ask the local model. None when it is not configured or not reachable."""
    if not settings.LLM_URL:
        return None
    body = json.dumps({
        "model": settings.LLM_MODEL, "stream": False,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": prompt}],
        "options": {"temperature": 0.1, "num_predict": settings.LLM_MAX_TOKENS},
    }).encode()
    req = urllib.request.Request(f"{settings.LLM_URL.rstrip('/')}/api/chat", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=settings.LLM_TIMEOUT) as res:
            return json.load(res)["message"]["content"].strip()
    except (OSError, urllib.error.URLError, KeyError, ValueError):
        log.warning("Local LLM unavailable at %s", settings.LLM_URL, exc_info=True)
        return None


def _public_source(s: dict) -> dict:
    texte = s["texte"]
    return {k: s[k] for k in ("n", "document_id", "titre", "page", "similarite")} | {
        "extrait": texte[:400] + ("…" if len(texte) > 400 else "")}


def answer(question: str) -> dict:
    """{statut: reponse | extraits | refus, reponse, sources, avertissement}."""
    sources = retrieve(question)
    if not sources:
        return {"statut": "refus", "reponse": REFUSAL, "sources": [], "avertissement": ""}
    text = generate(build_prompt(question, sources))
    cited = {int(n) for n in CITATION_RE.findall(text or "")} & {s["n"] for s in sources}
    if text and "JE NE SAIS PAS" in text.upper():
        return {"statut": "refus", "reponse": REFUSAL, "sources": [], "avertissement": ""}
    if text and cited:
        # Drop citation markers that point to no retrieved source.
        text = CITATION_RE.sub(lambda m: m.group(0) if int(m.group(1)) in cited else "", text)
        used = [_public_source(s) for s in sources if s["n"] in cited]
        return {"statut": "reponse", "reponse": text, "sources": used, "avertissement": WARNING}
    # No model, or an answer without a valid citation: show the passages themselves.
    return {"statut": "extraits", "reponse": "", "sources": [_public_source(s) for s in sources],
            "avertissement": ""}
