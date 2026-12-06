"""DOI import: Crossref metadata becomes a form draft; nothing is saved, no real network."""
import io
import json
import urllib.error

import pytest

from apps.publications import crossref
from apps.publications.models import Publication, Venue

from .test_gestion import chercheur_api, membre  # noqa: F401

pytestmark = pytest.mark.django_db

WORK = {
    "type": "journal-article", "title": ["Graph  neural networks for &amp; medication"],
    "published-print": {"date-parts": [[2024, 3]]}, "container-title": ["Neural Computing"],
    "ISSN": ["0941-0643"], "volume": "36", "issue": "4", "page": "101-120",
    "publisher": "Springer", "URL": "https://doi.org/10.1007/xyz",
    "abstract": "<jats:p>We recommend <jats:italic>drugs</jats:italic>.</jats:p>",
    "author": [{"given": "Ali", "family": "Chercheur"}, {"given": "Jane", "family": "Doe"}],
}


@pytest.fixture
def crossref_ok(monkeypatch):
    sent = []

    def fake_urlopen(req, timeout):
        sent.append(req)
        return io.BytesIO(json.dumps({"message": WORK}).encode())

    monkeypatch.setattr(crossref.urllib.request, "urlopen", fake_urlopen)
    return sent


def test_draft_from_doi(chercheur_api, crossref_ok):  # noqa: F811
    venue = Venue.objects.create(type="JOURNAL", nom="NCA", issn="0941-0643")
    r = chercheur_api.get("/api/gestion/publications/doi/", {"doi": "https://doi.org/10.1007/xyz"})
    assert r.status_code == 200, r.content
    d = r.json()
    assert d["titre"] == "Graph neural networks for & medication" and d["annee"] == 2024
    assert d["type"] == "JOURNAL" and d["venue"] == venue.id and d["pages"] == "101-120"
    assert d["resume"] == "We recommend drugs ."
    assert d["auteurs"] == [{"membre": chercheur_api.membre.id, "nom_externe": ""},
                            {"membre": None, "nom_externe": "Jane Doe"}]
    assert d["doublon"] is None and not Publication.objects.exists()
    req = crossref_ok[0]
    assert req.full_url.endswith("/works/10.1007/xyz")
    assert "@" not in req.get_header("User-agent")  # no personal e-mail sent out


def test_existing_doi_is_reported(chercheur_api, crossref_ok):  # noqa: F811
    pub = Publication.objects.create(type="JOURNAL", titre="Old", annee=2024, doi="10.1007/xyz")
    assert chercheur_api.get("/api/gestion/publications/doi/",
                             {"doi": "10.1007/xyz"}).json()["doublon"] == pub.id


@pytest.mark.parametrize("error, message", [
    (urllib.error.HTTPError("u", 404, "Not found", {}, None), "inconnu"),
    (OSError("down"), "injoignable"),
])
def test_errors_become_field_messages(chercheur_api, monkeypatch, error, message):  # noqa: F811
    def boom(req, timeout):
        raise error

    monkeypatch.setattr(crossref.urllib.request, "urlopen", boom)
    r = chercheur_api.get("/api/gestion/publications/doi/", {"doi": "10.1007/xyz"})
    assert r.status_code == 400 and message in str(r.json()["doi"])


def test_bad_format_and_anonymous(api, chercheur_api):  # noqa: F811
    assert chercheur_api.get("/api/gestion/publications/doi/", {"doi": "abc"}).status_code == 400
    assert api.get("/api/gestion/publications/doi/", {"doi": "10.1/x"}).status_code == 403
