"""Abstract drafted from a document's own text, on demand (verification screen, publication form).

Nothing is saved: the caller shows the draft and the user decides. The local model (Ollama) runs
on this server, so even private documents never leave it. Its draft is checked against the source:
any sentence with a number that is not in the document is dropped, because a wrong figure in an
abstract is worse than a shorter abstract. Without a model, or when too little survives, the
summary is extractive (the document's most central sentences, unchanged).
"""

import re

from apps.core import llm

from . import embeddings
from .enrichment import SENTENCE_RE, _mean, extractive_summary
from .models import Document

SOURCE_CHARS = 6000  # what a 1.5B model reads reliably: the opening pages and the conclusion
MIN_SENTENCES = 2
NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")

SYSTEM = {
    "fr": ("Tu rédiges le résumé d'un document scientifique à partir de son texte. Écris 4 à 6 "
           "phrases en français : le problème traité, la méthode, les données, les résultats. "
           "N'utilise que des faits présents dans le texte, sans en inventer, et recopie les "
           "chiffres exactement. Recopie les termes techniques et les sigles tels qu'ils sont "
           "écrits (MRI, U-Net, BERT…). Pas de titre, pas de liste, pas de phrase d'introduction."),
    "en": ("You write the abstract of a scientific document from its text. Write 4 to 6 "
           "sentences in English: the problem, the method, the data, the results. Use only "
           "facts stated in the text, never invent any, and copy numbers exactly. No title, no "
           "list, no introductory sentence."),
}


def source_text(doc: Document) -> str:
    """Opening pages plus the last page (conclusion), whitespace squashed, bounded."""
    pages = [p for p in (doc.pages or []) if p and p.strip()] or [doc.texte or ""]
    head = " ".join(pages[:-1] if len(pages) > 1 else pages)
    tail = pages[-1] if len(pages) > 1 else ""
    text = re.sub(r"\s+", " ", head)[: SOURCE_CHARS - 1500] + " " + re.sub(r"\s+", " ", tail)[:1500]
    return text.strip()


def _numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in NUMBER_RE.findall(text)}


def checked(draft: str, source: str) -> str:
    """Keep the sentences whose numbers all appear in the source."""
    known = _numbers(source)
    draft = re.sub(r"^\s*(résumé|abstract|summary)\s*:?\s*", "", draft or "", flags=re.IGNORECASE)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", draft)) if s.strip()]
    kept = [s for s in sentences if _numbers(s) <= known and not s.startswith(("-", "*", "#"))]
    return " ".join(kept)


def _extractive(doc: Document) -> str:
    if doc.resume_auto:
        return doc.resume_auto
    if not embeddings.enabled():
        sentences = [s.strip() for s in SENTENCE_RE.split(doc.texte or "") if len(s.split()) >= 8]
        return " ".join(sentences[:4])
    passages = [p.texte for p in doc.passages.only("texte")[:60]]
    if not passages:
        return ""
    return extractive_summary(doc.texte or "", _mean(embeddings.embed(passages)))


def summarize(doc: Document, langue: str = "fr") -> dict:
    """{texte, source: modele | extractif | aucun, langue}. Not saved."""
    langue = langue if langue in SYSTEM else "fr"
    source = source_text(doc)
    if not source:
        return {"texte": "", "source": "aucun", "langue": langue}
    reply = llm.chat(SYSTEM[langue], source, max_tokens=400)
    if reply:
        text = checked(reply, source)
        if len(re.findall(r"[.!?](?:\s|$)", text)) >= MIN_SENTENCES:
            return {"texte": text, "source": "modele", "langue": langue}
    text = _extractive(doc)
    # Extractive sentences stay in the document's own language.
    return {"texte": text, "source": "extractif" if text else "aucun",
            "langue": doc.langue or langue}
