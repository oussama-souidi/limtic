"""Pipeline on real PDFs: six arXiv papers under CC BY 4.0 (see fixtures/pdfs/README.md)."""
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.documents import pipeline
from apps.documents.models import Document

from .doc_factories import make_user

pytestmark = pytest.mark.django_db(transaction=True)

PDFS = Path(__file__).parent / "fixtures" / "pdfs"

# file id -> (title, first author, pages); title None = not on page 1.
EXPECTED = {
    "2402.18756": ("How Much Annotation is Needed to Compare Summarization Models?",
                   "Chantal Shaib", 9),
    "2402.18824": ("Batch size invariant Adam", "Xi Wang", 19),
    "2402.19107": (("Rahmani Sort: A Novel Variant of Insertion Sort Algorithm with O(nlogn) "
                    "Complexity"), "Mohammad Khalid Imam Rahmani", 18),
    "2402.19120": ("A Naive Approach for Automatic Line-level Code Completion",
                   "Shamima Naznin", 6),
    "2402.19133": (("Evaluating Webcam-based Gaze Data as an Alternative for Human Rationale "
                    "Annotations"), "Stephanie Brandl", 12),
    "2402.19279": (None, None, 27),
}


@pytest.fixture(autouse=True)
def _private(settings, tmp_path):
    settings.PRIVATE_ROOT = tmp_path


@pytest.fixture
def api(api):
    api.force_authenticate(make_user("ADMIN"))
    return api


def run(api, arxiv_id) -> Document:
    content = (PDFS / f"arxiv-{arxiv_id}.pdf").read_bytes()
    f = SimpleUploadedFile(f"{arxiv_id}.pdf", content, content_type="application/pdf")
    res = api.post("/api/documents/", {"fichiers": [f], "type": "ARTICLE"}, format="multipart")
    assert res.status_code == 201, res.content
    while pipeline.process_one():
        pass
    return Document.objects.get()


@pytest.mark.parametrize("arxiv_id", sorted(EXPECTED))
def test_real_paper_goes_through_pipeline(api, arxiv_id):
    titre, auteur, pages = EXPECTED[arxiv_id]
    doc = run(api, arxiv_id)
    assert doc.statut == "A_VERIFIER", doc.message_erreur
    assert doc.nb_pages == pages and doc.langue == "en"
    assert doc.resume_auteur_en and doc.passages.count() > 10
    # The rotated arXiv margin stamp must never be taken for the title.
    assert "arXiv:" not in doc.titre
    if titre:
        assert doc.titre == titre
        assert doc.auteurs.order_by("ordre").first().nom_externe == auteur
    else:
        assert doc.confiance["titre"] != "vert"


def test_keywords_and_doi_from_real_papers(api):
    doc = run(api, "2402.19107")
    assert "Insertion sort" in {m.mot_cle.libelle for m in doc.mots_cles.all()}
    Document.objects.all().delete()
    assert run(api, "2402.19279").doi == "10.1061/JPEODX.PVENG-1401"
