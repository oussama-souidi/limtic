"""Abstract drafted from a document's own text: numbers checked against the source, extractive
fallback without a model, nothing saved, same rights as editing the document."""
import pytest

from apps.core import llm
from apps.publications.models import Publication

from .doc_factories import make_doc, make_user

pytestmark = pytest.mark.django_db

TEXT = ("We segment brain gliomas in multimodal MRI volumes with a 3D U-Net. "
        "The network is trained with a combined Dice and focal loss on the BraTS benchmark. "
        "On the validation set the whole-tumour Dice score reaches 0.89 for 125 patients. "
        "Errors remain on small enhancing regions near the ventricles of the brain.")


@pytest.fixture
def staff(api):
    api.force_authenticate(make_user("ADMIN", "a@t.local"))
    return api


def draft(api, doc, reply, monkeypatch, langue="fr"):
    monkeypatch.setattr(llm, "chat", lambda system, user, max_tokens=None: reply)
    return api.post(f"/api/documents/{doc.id}/resume-genere/", {"langue": langue}, format="json")


def test_model_draft_keeps_only_sentences_with_known_numbers(staff, monkeypatch):
    doc = make_doc("Glioma", texte=TEXT, statut="A_VERIFIER")
    reply = ("Résumé : Ce travail segmente les gliomes en IRM avec un U-Net 3D. "
             "Le score de Dice atteint 0.89 sur 125 patients. "
             "La méthode est 40 % plus rapide que l'état de l'art.")  # 40 is invented
    body = draft(staff, doc, reply, monkeypatch).json()
    assert body["source"] == "modele" and body["langue"] == "fr"
    assert "0.89" in body["texte"] and "40" not in body["texte"]
    assert not body["texte"].startswith("Résumé")
    doc.refresh_from_db()
    assert doc.resume_auteur_fr == ""  # a draft, never saved


def test_without_a_model_the_summary_is_extractive(staff, monkeypatch):
    doc = make_doc("Glioma", texte=TEXT, statut="A_VERIFIER")
    body = draft(staff, doc, None, monkeypatch).json()
    assert body["source"] == "extractif" and body["texte"]
    assert all(s.strip() in TEXT for s in body["texte"].split(". ") if s.strip())
    assert body["langue"] == "en"  # extractive sentences keep the document's language


def test_only_people_who_may_edit_the_document_can_ask(api, monkeypatch):
    doc = make_doc("Glioma", texte=TEXT, statut="A_VERIFIER")
    api.force_authenticate(make_user("CHERCHEUR", "c@t.local"))
    assert draft(api, doc, "Texte.", monkeypatch).status_code in (403, 404)


def test_publication_uses_its_linked_document(staff, monkeypatch):
    pub = Publication.objects.create(titre="Glioma", type="RAPPORT", annee=2024,
                                     institution="ISI")
    url = f"/api/gestion/publications/{pub.id}/resume-genere/"
    assert staff.post(url, {}, format="json").status_code == 404  # nothing linked yet
    assert staff.get(f"/api/gestion/publications/{pub.id}/").json()["document"] is None
    doc = make_doc("Glioma", texte=TEXT)
    doc.publication = pub
    doc.save()
    assert staff.get(f"/api/gestion/publications/{pub.id}/").json()["document"] == doc.id
    monkeypatch.setattr(llm, "chat", lambda *a, **k: None)
    body = staff.post(url, {"langue": "en"}, format="json").json()
    assert body["source"] == "extractif" and body["texte"]
