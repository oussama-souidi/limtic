"""Metadata suggestions from the local model, for PDFs the regex extraction reads badly.

On demand from the verification screen; nothing is saved. The model reads the first page only
and runs on this server (Ollama), so even private documents never leave it. Every suggested
value must appear in the page text, or it is dropped: the model may pick, never invent.
"""

import json
import re

from apps.core import llm
from apps.lab.models import Membre

from .extraction import DOI_RE, fold, match_names
from .models import Document

PAGE_CHARS = 3000
SYSTEM = (
    "You extract bibliographic metadata from the first page of a scientific document. Answer "
    "with JSON only, no comment: {\"titre\": string, \"auteurs\": [string], \"annee\": number "
    "or null, \"doi\": string}. Copy the values exactly as written on the page. Use \"\" or "
    "null when a value is not on the page."
)


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", fold(text)).strip()


def _json(reply: str) -> dict:
    match = re.search(r"\{.*\}", reply or "", flags=re.DOTALL)
    try:
        data = json.loads(match.group(0)) if match else {}
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def suggest(doc: Document) -> dict:
    """{disponible, titre, auteurs: [{nom, membre}], annee, doi}. disponible=False: no model."""
    page = (doc.pages or [doc.texte or ""])[0][:PAGE_CHARS]
    empty = {"disponible": False, "titre": "", "auteurs": [], "annee": None, "doi": ""}
    if not page.strip():
        return empty
    reply = llm.chat(SYSTEM, page, max_tokens=300)
    if reply is None:
        return empty
    data, text = _json(reply), _squash(page)

    def on_page(value) -> str:
        value = re.sub(r"\s+", " ", str(value or "")).strip()
        return value if len(value) > 2 and _squash(value) in text else ""

    names = [n for n in (on_page(a) for a in (data.get("auteurs") or [])[:20]
                         if isinstance(a, str)) if n]
    matched = match_names(names, Membre.objects.only("id", "nom", "prenom"))
    annee = str(data.get("annee") or "")
    doi = on_page(data.get("doi"))
    return {
        "disponible": True,
        "titre": on_page(data.get("titre"))[:700],
        "auteurs": [{"nom": n, "membre": m.pk if m else None} for n, m in matched],
        "annee": int(annee) if re.fullmatch(r"(19|20)\d\d", annee) and annee in page else None,
        "doi": doi if DOI_RE.search(doi) else "",
    }
