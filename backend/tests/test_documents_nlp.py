"""Semantic and hybrid search, vector "similar", and the vector-step enrichments (§26.3–26.6).
Runs with the deterministic "hash" embedder (conftest), so no model is downloaded."""

import pytest

from apps.documents.enrichment import candidate_phrases, step_vectors
from apps.documents.models import Document, DocumentAxe, Passage
from apps.lab.models import AxeRecherche

from .doc_factories import make_doc

pytestmark = pytest.mark.django_db


def search(api, q, mode, **params):
    res = api.get("/api/search/", {"q": q, "mode": mode, **params})
    assert res.status_code == 200, res.content
    return res.json()


def test_hybrid_adds_semantic_hits_and_explains_them(api, settings):
    settings.SEARCH_HYBRID_EXTRA_MIN_SIM = settings.SEARCH_SEMANTIC_MIN_SIM  # fusion, no extra bar
    lexical = make_doc("Cloud resource allocation", texte="cloud resource allocation agents")
    semantic = make_doc("Mobile agents", texte="allocation of resources with mobile agents cloud")
    res = search(api, "resource allocation cloud", "hybrid")
    ids = [r["document"]["id"] for r in res["results"]]
    assert res["mode"] == "hybrid" and ids[0] == lexical.id and semantic.id in ids
    why = res["results"][0]["pourquoi"]
    assert why["rang_lexical"] == 1 and why["similarite"] is not None
    assert abs(why["part_lexicale"] + why["part_semantique"] - 1) < 0.01
    assert "cloud" in why["termes"]
    assert search(api, "resource allocation cloud", "lexical")["results"][0]["pourquoi"][
        "rang_semantique"] is None


def test_hybrid_lists_weak_meaning_only_hits_after_word_matches(api, settings):
    lexical = make_doc("Cloud resource allocation", texte="cloud resource allocation agents")
    other = make_doc("Mobile agents", texte="allocation of resources with mobile agents cloud")
    settings.SEARCH_HYBRID_EXTRA_MIN_SIM = 0.999
    res = search(api, "resource allocation cloud", "hybrid")["results"]
    flags = {r["document"]["id"]: r["apparente"] for r in res}
    assert flags[lexical.id] is False and res[0]["document"]["id"] == lexical.id
    if other.id in flags and not flags[other.id]:  # matched by words too
        return
    assert all(r["apparente"] for r in res[[r["document"]["id"] for r in res].index(other.id):])


def test_semantic_respects_not_and_threshold(api, settings):
    a = make_doc("Graph coloring", texte="graph coloring heuristics graph")
    b = make_doc("Graph neural", texte="graph neural networks graph")
    assert {r["document"]["id"] for r in search(api, "graph -neural", "semantic")["results"]} == {a.id}
    settings.SEARCH_SEMANTIC_MIN_SIM = 0.99
    assert search(api, "graph", "semantic")["count"] == 0
    assert b.id  # both exist; the threshold alone emptied the list


def test_semantic_hit_shows_passage_but_never_for_resume_only(api):
    full = make_doc("Doc A", texte="watermarking video frames robust watermarking", page=4)
    resume = make_doc("Doc B", texte="watermarking video frames robust watermarking body",
                      visibilite="PUBLIC_RESUME", resume="Short public abstract.")
    res = {r["document"]["id"]: r for r in search(api, "robust video watermark", "semantic")[
        "results"]}
    assert res[full.id]["extrait"]["page"] == 4
    assert "body" not in (res[resume.id]["extrait"] or {}).get("texte", "")


def test_similar_uses_vectors_and_visibility(api):
    src = make_doc("Chaotic image encryption", texte="x", resume="chaotic maps image encryption")
    near = make_doc("Image encryption with chaos", texte="x", resume="chaotic image encryption")
    make_doc("Chaotic image encryption private", texte="x", visibilite="PRIVE",
             resume="chaotic maps image encryption")
    far = make_doc("Soil moisture sensing", texte="x", resume="agriculture sensors soil")
    ids = [d["id"] for d in api.get(f"/api/documents/{src.id}/similar/").json()]
    assert ids[0] == near.id and set(ids) == {near.id, far.id}


def test_vector_step_fills_summary_keywords_and_axis_suggestion():
    axe = AxeRecherche.objects.create(intitule="Sécurité",
                                      description_pour_classement="image encryption chaotic maps")
    AxeRecherche.objects.create(intitule="Agriculture", description_pour_classement="soil crops")
    sentences = ("Chaotic maps give a fast image encryption scheme for small devices today. "
                 "The image encryption scheme resists differential attacks on small devices. "
                 "We evaluate the chaotic maps on a standard image encryption benchmark set. ")
    doc = make_doc("Untitled", texte=sentences * 3)
    Passage.objects.filter(document=doc).update(texte=sentences)
    step_vectors(doc)
    doc.refresh_from_db()
    assert doc.origine_resume == Document.OrigineResume.AUTO and 0 < len(doc.resume_auto.split()) <= 250
    keywords = set(doc.mots_cles.values_list("mot_cle__libelle", flat=True))
    assert any("encryption" in k for k in keywords)
    suggestion = DocumentAxe.objects.get(document=doc, axe=axe)
    assert suggestion.valide is False  # an admin confirms it


def test_candidate_phrases_skip_stopwords():
    phrases = candidate_phrases("the image encryption of the image encryption scheme")
    assert "image encryption" in phrases and not any(p.startswith("the") for p in phrases)


def test_search_falls_back_to_lexical_when_nlp_off(api, settings):
    settings.EMBEDDINGS_ENABLED = False
    make_doc("Cloud resource allocation", texte="cloud")
    assert search(api, "cloud", "hybrid")["mode"] == "lexical"


def test_closest_passage_when_no_word_matches(api, monkeypatch):
    """A purely semantic hit (no shared word) still gets an excerpt with its page."""
    from apps.documents import search as engine

    doc = make_doc("Doc A", texte="allocation dynamique des ressources", page=7)
    passage = Passage.objects.get(document=doc)
    monkeypatch.setattr(engine, "_semantic", lambda *a: [(doc.id, 0.9, passage.id)])
    hit = search(api, "cloud scheduling", "semantic")["results"][0]
    assert hit["extrait"] == {"texte": "allocation dynamique des ressources", "page": 7,
                              "source": "passage"}


def test_verification_edit_refreshes_document_vector(api):
    from .doc_factories import make_user

    src = make_doc("Soil moisture sensing", texte="x", resume="soil sensors")
    near = make_doc("Chaotic image encryption", texte="x", resume="chaotic image encryption")
    make_doc("Crop yield", texte="x", resume="soil crops yield")
    api.force_authenticate(make_user("ADMIN"))
    assert api.get(f"/api/documents/{src.id}/similar/").json()[0]["id"] != near.id
    res = api.patch(f"/api/documents/{src.id}/", {"titre": "Chaotic image encryption",
                                                  "resume_auteur_en": "chaotic image encryption"},
                    format="json")
    assert res.status_code == 200, res.content
    assert api.get(f"/api/documents/{src.id}/similar/").json()[0]["id"] == near.id
