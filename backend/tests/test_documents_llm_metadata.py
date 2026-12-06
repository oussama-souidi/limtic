"""Metadata suggestions from the local model: values must be on page 1, nothing saved."""
import json

import pytest

from apps.core import llm

from .doc_factories import make_doc, make_membre, make_user

pytestmark = pytest.mark.django_db

PAGE = ("Lightweight Chaotic Encryption for IoT Images\nAmira Bensalah, John Smith\n"
        "ISI, Tunis, 2023. doi:10.5555/demo.42\nAbstract. We propose a scheme.")


@pytest.fixture
def staff(api):
    api.force_authenticate(make_user("ADMIN", "a@t.local"))
    return api


def suggest(api, doc, reply, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda system, user, max_tokens=None: reply)
    return api.post(f"/api/documents/{doc.id}/suggestion-metadonnees/").json()


def test_values_found_on_the_page_are_kept(staff, monkeypatch):
    amira = make_membre("Amira", "Bensalah")
    doc = make_doc("", texte=PAGE, statut="A_VERIFIER")
    doc.pages = [PAGE]
    doc.save()
    reply = "Here: " + json.dumps({
        "titre": "Lightweight  Chaotic Encryption for IoT Images",
        "auteurs": ["Amira Bensalah", "John Smith", "Invented Person"],
        "annee": 2023, "doi": "10.5555/demo.42"})
    body = suggest(staff, doc, reply, monkeypatch)
    assert body["disponible"] and body["titre"] == "Lightweight Chaotic Encryption for IoT Images"
    assert body["auteurs"] == [{"nom": "Amira Bensalah", "membre": amira.id},
                               {"nom": "John Smith", "membre": None}]
    assert body["annee"] == 2023 and body["doi"] == "10.5555/demo.42"
    doc.refresh_from_db()
    assert doc.titre == "" and not doc.auteurs.exists()  # suggestions only


def test_invented_values_are_dropped(staff, monkeypatch):
    doc = make_doc("", texte=PAGE, statut="A_VERIFIER")
    doc.pages = [PAGE]
    doc.save()
    reply = json.dumps({"titre": "A Totally Different Title", "auteurs": ["Nobody Here"],
                        "annee": 2019, "doi": "10.1234/fake"})
    body = suggest(staff, doc, reply, monkeypatch)
    assert body == {"disponible": True, "titre": "", "auteurs": [], "annee": None, "doi": ""}


@pytest.mark.parametrize("reply", [None, "not json at all"])
def test_no_model_or_garbage(staff, monkeypatch, reply):
    doc = make_doc("", texte=PAGE, statut="A_VERIFIER")
    body = suggest(staff, doc, reply, monkeypatch)
    assert body["disponible"] is (reply is not None) and body["titre"] == ""


def test_only_editors_may_ask(api, monkeypatch):
    doc = make_doc("", texte=PAGE, statut="A_VERIFIER")
    monkeypatch.setattr(llm, "chat", lambda *a, **k: pytest.fail("model must not be called"))
    assert api.post(f"/api/documents/{doc.id}/suggestion-metadonnees/").status_code in (403, 404)


def test_model_calls_are_rate_limited(staff, monkeypatch):
    doc = make_doc("", texte=PAGE, statut="A_VERIFIER")
    monkeypatch.setattr(llm, "chat", lambda *a, **k: None)
    codes = [staff.post(f"/api/documents/{doc.id}/suggestion-metadonnees/").status_code
             for _ in range(7)]
    assert codes[:6] == [200] * 6 and codes[6] == 429
