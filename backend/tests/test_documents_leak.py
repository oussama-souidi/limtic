"""Leak test (§23.3): private and internal documents never reach an anonymous visitor, through
any read path — results, counts, facets, snippets, suggestions, themes, similar, detail, file."""

import json

import pytest

from apps.documents.models import DocumentAxe, DocumentFichier, DocumentMotCle
from apps.lab.models import AxeRecherche
from apps.publications.models import MotCle

from .doc_factories import make_doc, make_user

pytestmark = pytest.mark.django_db
SECRET = "xylophonique"
RESUME_ONLY = "quokkasecret"


@pytest.fixture
def corpus():
    axe = AxeRecherche.objects.create(intitule="Axe secret")
    mot = MotCle.objects.create(libelle=f"{SECRET} keyword")
    public = make_doc("Public paper on graphs", texte="graphs everywhere", mots="graphs")
    resume_only = make_doc("Abstract-only paper on graphs", visibilite="PUBLIC_RESUME",
                           texte=f"graphs and the {RESUME_ONLY} body", resume="An abstract.")
    hidden = [
        make_doc(f"{SECRET} private graphs", texte=f"{SECRET} graphs", visibilite="PRIVE",
                 annee=1999, type="THESE", langue="ar", mots=f"{SECRET} keyword"),
        make_doc(f"{SECRET} internal graphs", texte=f"{SECRET} graphs", visibilite="INTERNE",
                 annee=1999, type="THESE", langue="ar", mots=f"{SECRET} keyword"),
        make_doc(f"{SECRET} draft graphs", texte=f"{SECRET} graphs", visibilite="PUBLIC",
                 statut="A_VERIFIER", annee=1999, type="THESE", langue="ar"),
    ]
    DocumentMotCle.objects.create(document=public, mot_cle=MotCle.objects.create(libelle="graphs"))
    for d in [public, *hidden]:
        if d is not public:
            DocumentMotCle.objects.create(document=d, mot_cle=mot)
        DocumentAxe.objects.create(document=d, axe=axe, valide=True)
        DocumentFichier.objects.create(document=d, chemin=f"x/{d.id}.pdf", taille_octets=1,
                                       sha256="0" * 64)
    return public, resume_only, hidden


@pytest.mark.parametrize("mode", ["lexical", "semantic", "hybrid"])
def test_anonymous_never_sees_hidden_documents(api, corpus, mode):
    public, resume_only, hidden = corpus
    leaks = []

    def check(label, res, status=200):
        if res.status_code != status:
            leaks.append(f"{label}: HTTP {res.status_code}")
        body = res.content.decode().lower()
        for token in (SECRET, RESUME_ONLY):
            if token in body:
                leaks.append(f"{label}: contains {token}")
        return res

    s = check("search", api.get("/api/search/", {"mode": mode, "q": "graphs"})).json()
    if s["count"] != 2:
        leaks.append(f"search count {s['count']}")
    facets = json.dumps(s["facettes"])
    for v in ('"1999"', '"THESE"', '"ar"'):
        if v in facets:
            leaks.append(f"facet value {v}")
    if s["facettes"]["axe"] and s["facettes"]["axe"][0]["nombre"] != 1:
        leaks.append("axe facet count")
    check("search secret", api.get("/api/search/", {"mode": mode, "q": SECRET}))
    check("search resume-only token", api.get("/api/search/", {"mode": mode, "q": RESUME_ONLY}))
    check("search fuzzy", api.get("/api/search/", {"mode": mode, "q": SECRET[:-1] + "x"}))
    check("search empty", api.get("/api/search/", {"mode": mode, "q": ""}))
    check("search filters", api.get("/api/search/", {"mode": mode, "q": "", "annee": "1999", "type": "THESE"}))
    check("suggest", api.get("/api/search/suggest/", {"q": SECRET[:5]}))
    check("did you mean", api.get("/api/search/suggest/", {"q": SECRET[:-1] + "x"}))
    themes = check("themes", api.get("/api/themes/")).json()
    if themes["axes"][0]["nombre"] != 1:
        leaks.append("themes axe count")
    if any(m["nombre"] != 1 for m in themes["mots_cles"]):
        leaks.append("themes keyword count")
    check("list", api.get("/api/documents/"))
    check("similar", api.get(f"/api/documents/{public.id}/similar/"))
    for d in hidden:
        check(f"detail {d.id}", api.get(f"/api/documents/{d.id}/"), 404)
        check(f"file {d.id}", api.get(f"/api/documents/{d.id}/file/"), 404)
        check(f"similar {d.id}", api.get(f"/api/documents/{d.id}/similar/"), 404)
    check("resume-only file", api.get(f"/api/documents/{resume_only.id}/file/"), 403)
    assert leaks == []


@pytest.mark.parametrize("mode", ["lexical", "hybrid"])
def test_member_sees_internal_but_not_private(api, corpus, mode):
    api.force_authenticate(make_user("MEMBRE"))
    res = api.get("/api/search/", {"q": SECRET, "mode": mode}).json()
    titles = {r["document"]["titre"] for r in res["results"]}
    assert f"{SECRET} internal graphs" in titles
    assert not titles & {f"{SECRET} private graphs", f"{SECRET} draft graphs"}


def test_admin_and_owner_see_private(api, corpus):
    _, _, hidden = corpus
    owner = make_user("CHERCHEUR")
    hidden[0].cree_par = owner
    hidden[0].save()
    api.force_authenticate(owner)
    titles = {r["document"]["titre"] for r in api.get("/api/search/", {"q": SECRET}).json()[
        "results"]}
    assert titles == {f"{SECRET} private graphs", f"{SECRET} internal graphs"}
    assert api.get(f"/api/documents/{hidden[2].id}/").status_code == 404
    api.force_authenticate(make_user("ADMIN"))
    res = api.get("/api/search/", {"q": SECRET}).json()
    assert res["count"] == 2  # drafts are never in the index, even for admins
