import pytest

from apps.documents.search import explain_candidates_sql, parse_query

from .doc_factories import make_doc, make_membre, make_user

pytestmark = pytest.mark.django_db


def search(api, q="", **params):
    res = api.get("/api/search/", {"q": q, **params})
    assert res.status_code == 200, res.content
    return res.json()


def test_parse_query_operators():
    pq = parse_query('deep OR neural "image encryption" -gan SAUF cnn segm* annee:2020-2022 '
                     'auteur:Bensalah type:these')
    assert [[c.value for c in g] for g in pq.groups] == [
        ["deep", "neural"], ["image encryption"], ["segm"]]
    assert [c.kind for c in pq.positive] == ["term", "term", "phrase", "prefix"]
    assert [c.value for c in pq.negated] == ["gan", "cnn"]
    assert pq.filters == {"annee": "2020-2022", "auteur": "Bensalah", "type": "these"}
    assert parse_query('"unclosed (paren').positive[0].value == "unclosed (paren"


def test_rows_in_test_transaction_are_searchable(api):
    make_doc("Zebrafish embryo segmentation")
    assert search(api, "zebrafish")["count"] == 1


def test_bm25_scan_is_used():
    make_doc("Glioma segmentation")
    assert "ParadeDB" in explain_candidates_sql(None, "glioma OR segmentation -x")


def test_field_boosts_title_beats_body(api):
    body = make_doc("Unrelated title", texte="a transformer is mentioned once in this long body text")
    title = make_doc("Transformer networks for video watermarking", texte="other words")
    ids = [r["document"]["id"] for r in search(api, "transformer")["results"]]
    assert ids == [title.id, body.id]


def test_operators_phrase_prefix_not_and_filters(api):
    a = make_doc("Chaotic image encryption", texte="chaotic maps for image encryption",
                 annee=2021, langue="en")
    b = make_doc("Image segmentation", texte="encryption is not the topic here", annee=2023,
                 type="THESE", langue="fr")

    def ids(q, **p):
        return {r["document"]["id"] for r in search(api, q, **p)["results"]}

    assert ids("image encryption") == {a.id, b.id}  # implicit AND across fields
    assert ids('"image encryption"') == {a.id}
    assert ids("encryption -segmentation") == {a.id}
    assert ids("segment*") == {b.id}
    assert ids("chaotic OR segmentation") == {a.id, b.id}
    assert ids("image annee:2022-2024") == {b.id}
    assert ids("image", type="THESE") == {b.id}
    assert ids("image langue:en") == {a.id}


def test_accent_folding_and_typo_tolerance(api):
    make_doc("Système de recommandation médicale")
    assert search(api, "systeme medicale")["count"] == 1
    res = search(api, "recomandation")
    assert res["count"] == 1 and res["fuzzy"] is True


def test_snippet_has_page_and_highlight(api):
    make_doc("A study", texte="we describe the zebrafish pipeline in detail", page=7)
    hit = search(api, "zebrafish")["results"][0]
    assert hit["extrait"]["page"] == 7
    assert "<mark>zebrafish</mark>" in hit["extrait"]["texte"]


def test_snippet_escapes_html(api):
    make_doc("<script>alert(1)</script> zebrafish", texte="<b>zebrafish</b>")
    hit = search(api, "zebrafish")["results"][0]
    assert "<script>" not in hit["titre_html"] and "<b>" not in hit["extrait"]["texte"]


def test_facets_and_pagination(api):
    m = make_membre()
    for i in range(12):
        make_doc(f"Deep learning study {i}", annee=2020 + i % 3, auteurs=[m])
    res = search(api, "deep", page_size=10, page=2)
    assert res["count"] == 12 and len(res["results"]) == 2
    assert sum(f["nombre"] for f in res["facettes"]["annee"]) == 12
    assert res["facettes"]["auteur"][0] == {"valeur": m.slug, "libelle": "Amira Bensalah",
                                           "nombre": 12}


def test_query_log_has_no_identity(api):
    from apps.documents.models import RequeteLog

    search(api, "anything")
    log = RequeteLog.objects.get()
    assert log.texte == "anything" and not hasattr(log, "user")


def test_suggest_and_did_you_mean(api):
    make_doc("Federated learning for healthcare", mots="federated learning")
    res = api.get("/api/search/suggest/", {"q": "feder"}).json()
    assert any(s["libelle"].startswith("Federated") for s in res["suggestions"])
    res = api.get("/api/search/suggest/", {"q": "federatd"}).json()
    assert res["vouliez_vous_dire"] == "federated"


def test_themes_counts(api):
    from apps.documents.models import DocumentAxe
    from apps.lab.models import AxeRecherche

    axe = AxeRecherche.objects.create(intitule="Intelligence artificielle")
    d = make_doc("Explainable AI")
    DocumentAxe.objects.create(document=d, axe=axe, valide=True)
    themes = api.get("/api/themes/").json()
    assert themes["axes"][0]["nombre"] == 1 and themes["axes"][0]["recents"][0]["id"] == d.id


def test_member_sees_internal(api):
    make_doc("Internal zebrafish report", visibilite="INTERNE")
    assert search(api, "zebrafish")["count"] == 0
    api.force_authenticate(make_user("MEMBRE"))
    assert search(api, "zebrafish")["count"] == 1


def test_stopwords_and_or_fallback(api):
    a = make_doc("Segmentation of gliomas")
    b = make_doc("Image encryption")
    res = search(api, "segmentation de gliomas")  # "de" is a stop word
    assert res["count"] == 1 and res["relaxed"] is False
    res = search(api, "segmentation encryption")  # no document has both terms
    assert res["relaxed"] is True
    assert {r["document"]["id"] for r in res["results"]} == {a.id, b.id}
