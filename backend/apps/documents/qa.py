"""Questions and answers over the public corpus (§26.7, RS-28, optional level 3).

The answer is written only from retrieved passages, cites them as [n] (document and page),
and the service refuses when no passage is close enough. The model runs locally (Ollama, see
the `llm` compose profile): no document text leaves the server. When the model is not
reachable, the endpoint still returns the passages themselves ("extraits" mode).

Corpus: published documents whose visibility is PUBLIC, whoever asks. PUBLIC_RESUME full text,
internal, private and embargoed documents never reach the prompt.
"""

import re

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.db import connection

from apps.core import llm

from . import embeddings
from .access import search_scope
from .models import Document, Visibilite
from .pipeline import detect_language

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
    "en 3 à 6 phrases, sans inventer de faits. Recopie les termes techniques et les sigles "
    "tels qu'ils sont écrits dans les sources (MRI, U-Net, BERT…) : ne les traduis pas. "
    "S'il y a des questions précédentes, elles servent seulement à comprendre la nouvelle "
    "question (par exemple « et pour l'IRM ? ») : réponds à la nouvelle question avec les "
    "faits des sources uniquement."
)
# Conversation memory: how many earlier questions are given to the model.
HISTORY_TURNS = 3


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


def _history_block(historique: list[dict]) -> str:
    """Earlier questions only. They resolve "it" / "et pour…" in a follow-up; earlier answers
    are left out because a small model copies their facts into an unrelated new answer."""
    lines = [f"- {turn['question']}" for turn in historique[-HISTORY_TURNS:]]
    return ("Questions précédentes de la conversation (pour comprendre la nouvelle question, "
            "pas comme source) :\n" + "\n".join(lines) + "\n\n") if lines else ""


def build_prompt(question: str, sources: list[dict], historique: list[dict] | None = None) -> str:
    blocks = [f"[{s['n']}] {s['titre']} (p. {s['page']})\n{s['texte']}" for s in sources]
    # Small local models follow the citation rule better when it comes right after the question.
    return (_history_block(historique or []) + "Sources :\n\n" + "\n\n".join(blocks)
            + f"\n\nQuestion : {question}\n\n"
            + LANG_RULE.get(detect_language(question), LANG_RULE["fr"]))


def retrieval_query(question: str, historique: list[dict]) -> str:
    """A follow-up ("et pour l'IRM ?") says little alone: search with the previous question too."""
    if not historique:
        return question
    return f"{historique[-1]['question']} {question}"


def generate(prompt: str) -> str | None:
    """Ask the local model. None when it is not configured or not reachable."""
    return llm.chat(SYSTEM_PROMPT, prompt)


def _public_source(s: dict) -> dict:
    texte = s["texte"]
    return {k: s[k] for k in ("n", "document_id", "titre", "page", "similarite")} | {
        "extrait": texte[:400] + ("…" if len(texte) > 400 else "")}


def answer(question: str, historique: list[dict] | None = None) -> dict:
    """{statut: reponse | extraits | refus, reponse, sources, avertissement}.
    `historique`: earlier {question, reponse} exchanges of the same conversation, oldest first."""
    historique = historique or []
    sources = retrieve(question)
    if historique:
        # A follow-up may say little alone ("et la perte ?"), a new topic may be diluted by the
        # previous question: search both ways and keep the closest passages overall.
        merged = {s["passage_id"]: s for s in sources}
        for s in retrieve(retrieval_query(question, historique)):
            if s["passage_id"] not in merged or s["similarite"] > merged[s["passage_id"]]["similarite"]:
                merged[s["passage_id"]] = s
        best = sorted(merged.values(), key=lambda s: -s["similarite"])[:settings.QA_SOURCES]
        sources = [s | {"n": i + 1} for i, s in enumerate(best)]
    if not sources:
        return {"statut": "refus", "reponse": REFUSAL, "sources": [], "avertissement": ""}
    text = generate(build_prompt(question, sources, historique))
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
