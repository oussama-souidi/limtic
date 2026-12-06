"""Expert finder: members ranked by their closest searchable document, never by private ones."""
import pytest

from .doc_factories import make_doc, make_membre, make_user

pytestmark = pytest.mark.django_db

TEXT = "federated learning protects medical records across hospitals"


def experts(api, q=TEXT):
    return api.get("/api/search/experts/", {"q": q}).json()


def test_ranks_authors_of_close_documents(api):
    amira, karim = make_membre("Amira", "Bensalah"), make_membre("Karim", "Trabelsi")
    make_doc(TEXT, texte=TEXT, auteurs=[amira, "External Person"])
    make_doc("Image segmentation with transformers", texte="image segmentation transformers",
             auteurs=[karim])
    body = experts(api)
    assert body[0]["membre"]["slug"] == amira.slug
    assert body[0]["documents"][0]["titre"] == TEXT and body[0]["nb_documents"] == 1


def test_private_document_never_reveals_its_author(api):
    """Blocking: a visitor must not learn a member's topic from a non-public document."""
    secret = make_membre("Secret", "Author")
    for vis in ("PRIVE", "INTERNE"):
        make_doc(f"zebrafishmarker {vis} {TEXT}", texte=TEXT, visibilite=vis, auteurs=[secret])
    make_doc(f"zebrafishmarker draft {TEXT}", texte=TEXT, statut="A_VERIFIER", auteurs=[secret])
    control = make_membre("Public", "Author")  # proves the query does match this topic
    make_doc(f"zebrafishmarker public {TEXT}", texte=TEXT, auteurs=[control])
    found = [e["membre"]["slug"] for e in experts(api, f"zebrafishmarker {TEXT}")]
    assert found == [control.slug]


def test_member_sees_internal_but_inactive_members_are_hidden(api):
    from apps.lab.models import Membre

    author = make_membre("Inside", "Author")
    gone = make_membre("Former", "Member")
    gone.statut = Membre.Statut.PARTI
    gone.save()
    make_doc(TEXT, texte=TEXT, visibilite="INTERNE", auteurs=[author])
    make_doc(TEXT + " again", texte=TEXT, auteurs=[gone])
    make_user("MEMBRE", "m@t.local")
    api.login(email="m@t.local", password="pw-123456789")
    assert [e["membre"]["slug"] for e in experts(api)] == [author.slug]


def test_near_duplicate_flagged_only_among_visible_documents(api):
    me = make_membre("Uploader", "Me")
    user = make_user("CHERCHEUR", "c@t.local", membre=me)
    mine = make_doc("Graph neural networks for drug discovery", texte=TEXT, statut="A_VERIFIER",
                    auteurs=[me], resume="graph neural networks drug discovery molecules")
    twin = make_doc("Graph neural networks for drug discovery (preprint)", texte=TEXT,
                    resume="graph neural networks drug discovery molecules")
    hidden = make_doc("Graph neural networks for drug discovery v2", texte=TEXT,
                      visibilite="PRIVE", resume="graph neural networks drug discovery molecules")
    make_doc("Volcano forecasting", texte="volcano eruption iceland", resume="lava seismic")
    api.login(email=user.email, password="pw-123456789")
    found = {d["id"]: d["motif"] for d in
             api.get(f"/api/documents/{mine.id}/edition/").json()["doublons"]}
    assert found == {twin.id: "contenu"} and hidden.id not in found


def test_duplicates_of_any_kind_never_show_a_hidden_title(api):
    """Same file, same DOI or same title: a private document of someone else stays hidden."""
    from apps.documents.models import DocumentFichier

    me = make_membre("Uploader", "Me")
    user = make_user("CHERCHEUR", "c2@t.local", membre=me)
    mine = make_doc("Unique zebrafish study", statut="A_VERIFIER", auteurs=[me])
    mine.doi = "10.5555/same"
    mine.save()
    secret = make_doc("Unique zebrafish study", visibilite="PRIVE")
    secret.doi = "10.5555/same"
    secret.save()
    visible = make_doc("Unique zebrafish study")
    for d in (mine, secret, visible):
        DocumentFichier.objects.create(document=d, chemin=f"{d.id}.pdf", taille_octets=1,
                                       sha256="a" * 64)
    api.force_authenticate(user)
    found = {d["id"] for d in api.get(f"/api/documents/{mine.id}/edition/").json()["doublons"]}
    assert found == {visible.id}
