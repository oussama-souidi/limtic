"""Vector step of the pipeline (§25.5–25.7, §26.3): passage and document vectors, then three
enrichments built on the same local model — no extra NLP dependency:

- extractive summary (sentences closest to the document centroid), only when there is no
  author abstract; labelled "Résumé automatique (extractif)";
- keywords (KeyBERT-style: frequent n-grams ranked by similarity to the document), only when
  the author gave none;
- research-axis suggestions (similarity to `AxeRecherche.description_pour_classement`), stored
  unvalidated: an admin confirms them on the verification screen.
"""

import re
from collections import Counter

from django.conf import settings
from django.db import connection

from . import embeddings
from .models import Document, DocumentAxe, DocumentMotCle
from .search import STOPWORDS

SUMMARY_MAX_WORDS = 250
SUMMARY_MAX_SENTENCES = 6
KEYWORDS = 6
AXES = 2
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])")
EXTRA_STOPWORDS = {
    "this", "that", "these", "those", "our", "their", "its", "has", "have", "been", "was", "were",
    "which", "also", "such", "using", "used", "use", "based", "between", "into", "than", "then",
    "there", "they", "both", "each", "more", "most", "not", "but", "all", "any", "only", "paper",
    "proposed", "approach", "results", "show", "cette", "sont", "nous", "être", "plus", "entre",
    "ainsi", "afin", "dont", "comme", "selon", "elles", "ils", "travail", "page", "figure", "table",
    "section", "chapitre", "université", "university",
}
STOP = STOPWORDS | EXTRA_STOPWORDS


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def _mean(vectors: list[list[float]]) -> list[float]:
    n = len(vectors)
    mean = [sum(col) / n for col in zip(*vectors)]
    norm = sum(v * v for v in mean) ** 0.5 or 1.0
    return [v / norm for v in mean]


def _store(table: str, rows: list[tuple[int, list[float]]]):
    with connection.cursor() as cur:
        cur.executemany(f"UPDATE {table} SET embedding = %s::vector WHERE id = %s",
                        [(embeddings.to_sql(v), pk) for pk, v in rows])


def extractive_summary(text: str, centroid: list[float]) -> str:
    sentences = [s.strip() for s in SENTENCE_RE.split(text) if 8 <= len(s.split()) <= 60]
    sentences = list(dict.fromkeys(sentences))[:200]
    if not sentences:
        return ""
    vectors = embeddings.embed(sentences)
    ranked = sorted(range(len(sentences)), key=lambda i: -_dot(vectors[i], centroid))
    chosen, words = [], 0
    for i in ranked:
        n = len(sentences[i].split())
        if words + n > SUMMARY_MAX_WORDS:
            continue
        chosen.append(i)
        words += n
        if len(chosen) == SUMMARY_MAX_SENTENCES:
            break
    return " ".join(sentences[i] for i in sorted(chosen))  # original order reads better


def candidate_phrases(text: str) -> list[str]:
    """1–3-word phrases without stop words at their edges, seen at least twice."""
    words = re.findall(r"[^\W\d_][\w-]{2,}", text.lower())
    counts = Counter()
    for n in (1, 2, 3):
        for i in range(len(words) - n + 1):
            gram = words[i:i + n]
            if gram[0] in STOP or gram[-1] in STOP or any(len(w) < 3 for w in gram):
                continue
            counts[" ".join(gram)] += 1
    return [p for p, c in counts.most_common(60) if c >= 2]


def extract_keywords(text: str, doc_vector: list[float]) -> list[tuple[str, float]]:
    candidates = candidate_phrases(text)
    if not candidates:
        return []
    vectors = embeddings.embed(candidates)
    scored = sorted(zip(candidates, (_dot(v, doc_vector) for v in vectors)), key=lambda t: -t[1])
    picked: list[tuple[str, float]] = []
    for phrase, score in scored:
        # Skip a phrase contained in (or containing) one already picked: "cloud" vs "cloud computing".
        if any(phrase in p or p in phrase for p, _ in picked):
            continue
        picked.append((phrase, round(score, 4)))
        if len(picked) == KEYWORDS:
            break
    return picked


def suggest_axes(doc: Document, doc_vector: list[float]):
    from apps.lab.models import AxeRecherche

    axes = [a for a in AxeRecherche.objects.filter(actif=True)
            if (a.description_pour_classement or a.description or a.intitule).strip()]
    if not axes or doc.axes.filter(valide=True).exists():
        return
    texts = [a.description_pour_classement or a.description or a.intitule for a in axes]
    scored = sorted(zip(axes, (_dot(v, doc_vector) for v in embeddings.embed(texts))),
                    key=lambda t: -t[1])
    minimum = getattr(settings, "AXE_SUGGESTION_MIN_SIM", 0.0)
    for axe, score in scored[:AXES]:
        if score >= minimum:
            DocumentAxe.objects.update_or_create(document=doc, axe=axe,
                                                 defaults={"score": round(score, 4)})


def refresh_document_vector(doc: Document):
    """Re-embed title + abstract after a human edit (verification screen)."""
    if embeddings.enabled() and doc.passages.exists():
        _doc_vector(doc, centroid=[])


def _doc_vector(doc: Document, centroid: list[float]) -> list[float]:
    """Title + abstract: what "similar documents" compares (§26.6)."""
    head = " ".join(filter(None, [doc.titre, doc.resume_auteur_en or doc.resume_auteur_fr
                                  or doc.resume_auto]))
    vector = embeddings.embed([head])[0] if head.strip() else centroid
    if vector:
        _store("documents_document", [(doc.pk, vector)])
    return vector


def store_vectors(doc: Document) -> list[float] | None:
    """Embed every passage and the document; returns the passage centroid."""
    passages = list(doc.passages.only("id", "texte"))
    if not passages:
        return None
    vectors = embeddings.embed([p.texte for p in passages])
    _store("documents_passage", [(p.id, v) for p, v in zip(passages, vectors)])
    centroid = _mean(vectors)
    _doc_vector(doc, centroid)
    return centroid


def step_vectors(doc: Document):
    from apps.publications.models import MotCle

    if not embeddings.enabled():
        return
    centroid = store_vectors(doc)
    if centroid is None:
        return
    doc_vector = None
    has_author_abstract = bool(doc.resume_auteur_fr or doc.resume_auteur_en)
    if not has_author_abstract and getattr(settings, "AUTO_SUMMARY_ENABLED", True):
        doc.resume_auto = extractive_summary(doc.texte, centroid)
        doc.origine_resume = (Document.OrigineResume.AUTO if doc.resume_auto
                              else Document.OrigineResume.AUCUN)
        doc.save(update_fields=["resume_auto", "origine_resume"])
        doc_vector = _doc_vector(doc, centroid)  # now includes the summary
    if doc_vector is None:
        with connection.cursor() as cur:
            cur.execute("SELECT embedding::text FROM documents_document WHERE id = %s", [doc.pk])
            doc_vector = [float(x) for x in cur.fetchone()[0].strip("[]").split(",")]

    auto_kw = getattr(settings, "AUTO_KEYWORDS_ENABLED", True)
    if auto_kw and not doc.mots_cles.exclude(origine=DocumentMotCle.Origine.AUTO).exists():
        doc.mots_cles.filter(origine=DocumentMotCle.Origine.AUTO).delete()
        for phrase, score in extract_keywords(doc.texte, centroid):
            mot = MotCle.objects.filter(libelle__iexact=phrase).first() \
                or MotCle.objects.create(libelle=phrase[:120])
            DocumentMotCle.objects.get_or_create(
                document=doc, mot_cle=mot,
                defaults={"origine": DocumentMotCle.Origine.AUTO, "score": score})
        doc.refresh_search_fields()
    if getattr(settings, "AXE_SUGGESTION_ENABLED", True):
        suggest_axes(doc, doc_vector)
