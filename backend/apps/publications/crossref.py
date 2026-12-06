"""Publication draft from a DOI, read from Crossref's public metadata API.

Only the DOI leaves the server. The User-Agent stays generic on purpose: no personal e-mail in
it, even though Crossref's "polite pool" asks for one. The result is a draft for the form; the
researcher checks it and saves it through the normal validation.
"""

import html
import json
import logging
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

from apps.lab.models import Membre

from .models import Publication, Venue

log = logging.getLogger(__name__)

USER_AGENT = "LIMTIC-lab-platform/1.0 (university research lab website)"
TYPES = {
    "journal-article": "JOURNAL", "proceedings-article": "CONF_INT", "book-chapter": "CHAPITRE",
    "book": "OUVRAGE", "monograph": "OUVRAGE", "edited-book": "OUVRAGE", "report": "RAPPORT",
}
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")


class DoiError(Exception):
    """Message is shown to the user."""


def clean_doi(raw: str) -> str:
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", raw.strip(), flags=re.IGNORECASE)
    if not DOI_RE.match(doi):
        raise DoiError("Format DOI attendu : 10.xxxx/…")
    return doi


def fetch(doi: str) -> dict:
    url = f"{settings.CROSSREF_URL.rstrip('/')}/works/{urllib.parse.quote(doi, safe='/')}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=settings.CROSSREF_TIMEOUT) as res:
            return json.load(res)["message"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise DoiError("DOI inconnu de Crossref.") from e
        log.warning("Crossref HTTP %s for %s", e.code, doi)
        raise DoiError("Crossref ne répond pas correctement. Réessayez plus tard.") from e
    except (OSError, KeyError, ValueError) as e:
        log.warning("Crossref unreachable for %s", doi, exc_info=True)
        raise DoiError("Crossref est injoignable. Saisissez la publication à la main.") from e


def _fold(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower().strip()


def _first(values) -> str:
    return (values or [""])[0] or ""


def _match_member(given: str, family: str, membres) -> Membre | None:
    """Same family name and same first initial: enough in a lab of a few dozen people."""
    fam, init = _fold(family), _fold(given)[:1]
    hits = [m for m in membres if _fold(m.nom) == fam and (not init or _fold(m.prenom)[:1] == init)]
    return hits[0] if len(hits) == 1 else None


def draft(doi: str) -> dict:
    from .gestion import normalise_titre

    msg = fetch(doi)
    titre = re.sub(r"\s+", " ", html.unescape(_first(msg.get("title")))).strip()
    date = (msg.get("published-print") or msg.get("published-online") or msg.get("issued") or {})
    annee = (date.get("date-parts") or [[None]])[0][0]
    venue_nom = _first(msg.get("container-title"))
    issns = msg.get("ISSN") or []
    venue = (Venue.objects.filter(issn__in=issns).first() if issns else None) or (
        Venue.objects.filter(nom__iexact=venue_nom).first() if venue_nom else None)
    membres = list(Membre.objects.all())
    auteurs = []
    for a in msg.get("author") or []:
        given, family = a.get("given", ""), a.get("family", "") or a.get("name", "")
        m = _match_member(given, family, membres)
        auteurs.append({"membre": m.pk, "nom_externe": ""} if m else
                       {"membre": None, "nom_externe": f"{given} {family}".strip()})
    resume = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", msg.get("abstract", ""))).strip()
    type_ = TYPES.get(msg.get("type", ""), "JOURNAL")
    norm = normalise_titre(titre) if titre else ""
    doublon = Publication.objects.filter(doi__iexact=doi).values_list("id", flat=True).first()
    if not doublon and titre:
        doublon = next((p for p, t in Publication.objects.filter(titre__icontains=titre[:20])
                        .values_list("id", "titre") if normalise_titre(t) == norm), None)
    return {
        "doi": doi, "titre": titre[:700], "annee": annee, "type": type_,
        "resume": html.unescape(resume), "url": msg.get("URL", ""),
        "volume": msg.get("volume", "")[:30], "numero": msg.get("issue", "")[:30],
        "pages": msg.get("page", "")[:30], "editeur": msg.get("publisher", "")[:255],
        "titre_ouvrage": venue_nom[:500] if type_ == "CHAPITRE" else "",
        "isbn": _first(msg.get("ISBN"))[:20], "venue": venue.pk if venue else None,
        "venue_nom": venue_nom, "issn": _first(issns), "auteurs": auteurs,
        "doublon": doublon,
    }
