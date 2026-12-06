from datetime import timedelta

import pytest
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.core.models import AuditLog
from apps.documents import pipeline
from apps.documents.extraction import normalize, split_passages
from apps.documents.models import Document, DocumentFichier, TraitementJob

from .doc_factories import make_doc, make_membre, make_user, paper

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def _private(settings, tmp_path):
    settings.PRIVATE_ROOT = tmp_path


def upload(api, *files, **data):
    return api.post("/api/documents/", {"fichiers": list(files), **data}, format="multipart")


def pdf_file(name="paper.pdf", content=None):
    return SimpleUploadedFile(name, content or paper(), content_type="application/pdf")


def drain():
    while pipeline.process_one():
        pass


def test_upload_requires_staff_role(api):
    assert upload(api, pdf_file()).status_code == 403
    api.force_authenticate(make_user("MEMBRE"))
    assert upload(api, pdf_file()).status_code == 403


def test_upload_checks_magic_bytes_and_size(api, settings):
    api.force_authenticate(make_user("CHERCHEUR"))
    res = upload(api, SimpleUploadedFile("fake.pdf", b"hello world"))
    assert res.status_code == 400 and "PDF" in res.json()["erreurs"][0]
    settings.DOCUMENT_MAX_UPLOAD_SIZE = 10
    assert upload(api, pdf_file()).status_code == 400


def test_full_pipeline_extracts_text_metadata_and_passages(api):
    membre = make_membre("Amira", "Bensalah")
    user = make_user("CHERCHEUR", membre=membre)
    api.force_authenticate(user)
    content = paper()
    res = upload(api, pdf_file(content=content), pdf_file("same.pdf", content))
    assert res.status_code == 201, res.content
    assert len(res.json()["documents"]) == 2 and "identique" in res.json()["avertissements"][0]
    doc = Document.objects.order_by("id").first()
    assert doc.visibilite == "PRIVE" and doc.fichier_courant.sha256
    assert AuditLog.objects.filter(action="upload").count() == 2

    drain()
    doc.refresh_from_db()
    assert doc.statut == "A_VERIFIER", doc.message_erreur
    assert doc.titre == "Lightweight Image Encryption for Constrained IoT Devices"
    assert doc.doi == "10.5555/limtic.demo.001" and doc.annee == 2024
    assert doc.langue == "en" and doc.nb_pages >= 3
    assert "chaotic image encryption" in doc.resume_auteur_en
    assert "chiffrement d'images" in doc.resume_auteur_fr
    assert doc.origine_resume == "AUTEUR"
    assert {m.mot_cle.libelle for m in doc.mots_cles.all()} == {
        "image encryption", "IoT", "chaotic maps"}
    auteurs = list(doc.auteurs.all())
    assert auteurs[0].membre == membre and auteurs[1].nom_externe == "John Smith"
    assert doc.confiance["auteurs"] == "vert" and doc.confiance["titre"] == "vert"
    # Bibliography is stored apart, headers and page numbers are removed.
    assert "zebrafish" in doc.bibliographie and "zebrafish" not in doc.texte
    assert "Journal of Synthetic Research" not in doc.texte
    passages = list(doc.passages.all())
    assert len(passages) > 3 and all(p.page_debut <= p.page_fin for p in passages)
    assert {p.langue for p in passages} >= {"en", "fr"}
    assert doc.version_pipeline == pipeline.PIPELINE_VERSION
    assert [j.etape for j in doc.jobs.all()] == ["EXTRACTION", "METADONNEES", "PASSAGES", "VECTEURS"]
    assert any("prêt" in m.subject for m in mail.outbox)


def test_two_column_reading_order(api):
    api.force_authenticate(make_user("ADMIN"))
    upload(api, pdf_file(content=paper(two_columns=True, sections=[
        ("Alpha", "alphaword " * 300), ("Beta", "betaword " * 300)])))
    drain()
    texte = Document.objects.get().texte
    assert texte.index("alphaword") < texte.index("betaword")
    assert texte.rindex("alphaword") < texte.index("betaword")


def test_protected_and_corrupt_pdfs_fail_with_clear_message(api):
    api.force_authenticate(make_user("ADMIN"))
    upload(api, pdf_file("locked.pdf", _locked()))
    upload(api, pdf_file("broken.pdf", paper()[:400]))
    drain()
    locked, broken = Document.objects.order_by("id")
    assert locked.statut == broken.statut == "ECHEC"
    assert "mot de passe" in locked.message_erreur
    assert "corrompu" in broken.message_erreur
    assert any("Échec" in m.subject for m in mail.outbox)


def _locked():
    from apps.documents.demo_pdfs import Paper, build_pdf

    return build_pdf(Paper(titre="Locked", auteurs=["A B"]), password="secret")


def test_transient_failure_retries_then_resumes_at_failed_step(api, monkeypatch):
    api.force_authenticate(make_user("ADMIN"))
    upload(api, pdf_file())
    calls = {"n": 0}

    def boom(doc):
        calls["n"] += 1
        raise RuntimeError("db hiccup")

    monkeypatch.setitem(pipeline.RUNNERS, TraitementJob.Etape.METADONNEES, boom)
    for _ in range(5):
        drain()
        TraitementJob.objects.update(pas_avant=timezone.now())
    doc = Document.objects.get()
    assert calls["n"] == 3 and doc.statut == "ECHEC"
    assert pipeline.resume_step(doc) == "METADONNEES"

    monkeypatch.undo()
    res = api.post(f"/api/documents/{doc.id}/reprocess/")
    assert res.status_code == 200
    drain()
    doc.refresh_from_db()
    assert doc.statut == "A_VERIFIER"
    assert TraitementJob.objects.filter(etape="EXTRACTION").count() == 1  # not redone


def test_embargo_lifts_automatically():
    doc = make_doc("Thesis", visibilite="PRIVE")
    doc.visibilite_apres_embargo = "INTERNE"
    doc.date_fin_embargo = timezone.localdate() - timedelta(days=1)
    doc.save()
    assert pipeline.lift_embargoes() == 1
    doc.refresh_from_db()
    assert doc.visibilite == "INTERNE" and doc.date_fin_embargo is None


def test_verification_edit_publish_withdraw_and_download(api):
    owner = make_user("CHERCHEUR")
    doc = make_doc("Draft", statut="A_VERIFIER", visibilite="PRIVE", cree_par=owner)
    doc.attestation_droits = False
    doc.save()
    DocumentFichier.objects.create(document=doc, chemin="d.pdf", taille_octets=1, sha256="0" * 64)
    api.force_authenticate(owner)
    assert api.get(f"/api/documents/{doc.id}/edition/").status_code == 200
    res = api.patch(f"/api/documents/{doc.id}/", {"visibilite": "PUBLIC"}, format="json")
    assert res.status_code == 400  # rights attestation required
    res = api.patch(f"/api/documents/{doc.id}/", {
        "titre": "Final title", "visibilite": "PUBLIC", "attestation_droits": True,
        "mots_cles_saisis": ["graphs", "GNN"], "auteurs_saisis": [{"nom_externe": "Ext Person"}],
    }, format="json")
    assert res.status_code == 200, res.content
    # The response is what the verification screen redraws from: it must not be stale.
    assert {m["libelle"] if isinstance(m, dict) else m for m in res.json()["mots_cles"]} == {"graphs", "GNN"}
    doc.refresh_from_db()
    assert doc.attestation_le and doc.mots_cles_texte in ("graphs ; GNN", "GNN ; graphs")
    assert doc.auteurs_texte == "Ext Person"
    assert api.post(f"/api/documents/{doc.id}/publish/").status_code == 403

    admin = make_user("ADMIN")
    api.force_authenticate(admin)
    assert api.post(f"/api/documents/{doc.id}/publish/").status_code == 200
    api.force_authenticate(None)
    assert api.get("/api/search/", {"q": "final"}).json()["count"] == 1
    url = api.get(f"/api/documents/{doc.id}/file/").json()["url"]
    assert url.startswith("/api/files/")
    assert AuditLog.objects.filter(action__in=["publish", "download", "visibility"]).count() == 3

    api.force_authenticate(owner)
    assert api.patch(f"/api/documents/{doc.id}/", {"titre": "x"}, format="json").status_code == 403
    api.force_authenticate(admin)
    assert api.delete(f"/api/documents/{doc.id}/").status_code == 204
    api.force_authenticate(None)
    assert api.get("/api/search/", {"q": "final"}).json()["count"] == 0


def test_helpers():
    assert normalize("encryp-\ntion ﬁle") == "encryption file"
    passages = split_passages(["1. Intro\n" + "a " * 400, "2. Method\n" + "b " * 100])
    assert [p["section"] for p in passages] == ["1. Intro", "1. Intro", "2. Method"]
    assert passages[1]["texte"].split()[0] == "a" and passages[2]["page_debut"] == 2
