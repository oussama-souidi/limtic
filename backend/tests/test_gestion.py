import pytest
from django.core import mail

from apps.accounts.models import User
from apps.core.models import AuditLog
from apps.lab.models import Membre
from apps.publications.models import Publication

pytestmark = pytest.mark.django_db


def login(api, email, password="s3cret-pass!"):
    api.get("/api/auth/csrf/")
    api.post("/api/auth/login/", {"email": email, "password": password},
             HTTP_X_CSRFTOKEN=api.cookies["csrftoken"].value)
    api.credentials(HTTP_X_CSRFTOKEN=api.cookies["csrftoken"].value)
    return api


def membre(nom="Ben", categorie="ENSEIGNANT_CHERCHEUR", **kw):
    return Membre.objects.create(nom=nom, prenom="Ali", categorie=categorie, **kw)


def client_():
    from rest_framework.test import APIClient

    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def admin():
    User.objects.create_user("a@x.tn", "s3cret-pass!", role=User.Role.SUPER_ADMIN)
    return login(client_(), "a@x.tn")


@pytest.fixture
def chercheur_api():
    m = membre("Chercheur")
    User.objects.create_user("c@x.tn", "s3cret-pass!", role=User.Role.CHERCHEUR, membre=m)
    api = login(client_(), "c@x.tn")
    api.membre = m
    return api


def test_admin_creates_member_with_cin_masked_and_audited(admin):
    r = admin.post("/api/gestion/membres/", {
        "nom": "Trabelsi", "prenom": "Sana", "categorie": "DOCTORANT", "cin": "12345678",
    }, format="json")
    assert r.status_code == 201, r.json()
    assert r.json()["cin_masque"] == "****5678" and "cin" not in r.json()
    assert Membre.objects.get(nom="Trabelsi").cin == "12345678"
    log = AuditLog.objects.get(action="create", entity="lab.Membre")
    assert log.diff["cin"] == "***"
    dup = admin.post("/api/gestion/membres/", {
        "nom": "X", "prenom": "Y", "categorie": "DOCTORANT", "cin": "12345678"}, format="json")
    assert dup.status_code == 400 and "cin" in dup.json()


def test_researcher_cannot_use_member_admin(chercheur_api):
    assert chercheur_api.get("/api/gestion/membres/").status_code == 403


def test_researcher_edits_own_profile_but_not_grade(chercheur_api):
    r = chercheur_api.patch("/api/gestion/moi/membre/",
                            {"biographie": "Nouvelle bio", "grade": "PES"}, format="json")
    assert r.status_code == 200
    chercheur_api.membre.refresh_from_db()
    assert chercheur_api.membre.biographie == "Nouvelle bio" and chercheur_api.membre.grade == ""


def test_member_csv_import_reports_each_line(admin):
    from django.core.files.uploadedfile import SimpleUploadedFile

    csv = "nom;prenom;categorie;cin\nA;B;DOCTORANT;11112222\nC;D;BAD;\nE;F;MASTERIEN;11112222\n"
    r = admin.post("/api/gestion/membres/import/",
                   {"fichier": SimpleUploadedFile("m.csv", csv.encode())}, format="multipart")
    statuts = [x["statut"] for x in r.json()["lignes"]]
    assert r.json()["importees"] == 1 and statuts == ["importee", "rejetee", "doublon"]


def test_invite_and_password_reset(admin, client):
    r = admin.post("/api/gestion/comptes/", {"email": "new@x.tn", "role": "CHERCHEUR"},
                   format="json")
    assert r.status_code == 201 and len(mail.outbox) == 1
    link = next(w for w in mail.outbox[0].body.split() if "reinitialiser" in w)
    uid, token = link.split("uid=")[1].split("&token=")
    ok = client.post("/api/auth/password-reset/confirm/",
                     {"uid": uid, "token": token, "password": "Un-Mot-De-Passe-Long-42"},
                     content_type="application/json")
    assert ok.status_code == 204
    assert User.objects.get(email="new@x.tn").check_password("Un-Mot-De-Passe-Long-42")
    again = client.post("/api/auth/password-reset/confirm/",
                        {"uid": uid, "token": token, "password": "Autre-Mot-De-Passe-99"},
                        content_type="application/json")
    assert again.status_code == 400  # token single-use


def test_deactivated_account_loses_access_immediately(admin):
    u = User.objects.create_user("d@x.tn", "s3cret-pass!", role=User.Role.ADMIN)
    other = login(client_(), "d@x.tn")
    assert other.get("/api/auth/me/").status_code == 200
    admin.patch(f"/api/gestion/comptes/{u.pk}/", {"is_active": False}, format="json")
    assert other.get("/api/auth/me/").status_code == 403


def pub_payload(m, **kw):
    return {"type": "JOURNAL", "titre": "Deep glioma segmentation", "annee": 2025,
            "venue": None, "auteurs": [{"membre": m.pk}, {"nom_externe": "John Doe"}], **kw}


def test_publication_workflow(chercheur_api, admin):
    from apps.publications.models import Venue

    v = Venue.objects.create(type="JOURNAL", nom="J. Imaging")
    m = chercheur_api.membre
    bad = chercheur_api.post("/api/gestion/publications/", pub_payload(m), format="json")
    assert "venue" in bad.json()
    r = chercheur_api.post("/api/gestion/publications/", pub_payload(m, venue=v.pk,
                           mots_cles=["Deep Learning"]), format="json")
    assert r.status_code == 201, r.json()
    pid = r.json()["id"]
    assert [a["ordre"] for a in r.json()["auteurs_detail"]] == [1, 2]
    chercheur_api.post(f"/api/gestion/publications/{pid}/soumettre/")
    assert Publication.objects.get(pk=pid).statut == "SOUMIS"
    # submitted → researcher can no longer edit; not public yet
    assert chercheur_api.patch(f"/api/gestion/publications/{pid}/", {"annee": 2024},
                               format="json").status_code == 403
    assert chercheur_api.post(f"/api/gestion/publications/{pid}/valider/").status_code == 403
    rej = admin.post(f"/api/gestion/publications/{pid}/rejeter/", {"motif": ""}, format="json")
    assert rej.status_code == 400
    admin.post(f"/api/gestion/publications/{pid}/rejeter/", {"motif": "DOI manquant"},
               format="json")
    p = Publication.objects.get(pk=pid)
    assert p.statut == "BROUILLON" and p.motif_rejet == "DOI manquant"
    admin.post(f"/api/gestion/publications/{pid}/valider/")
    assert Publication.objects.get(pk=pid).statut == "VALIDE"
    # The author reopens it to fix a mistake; it needs validating again.
    assert chercheur_api.post(f"/api/gestion/publications/{pid}/corriger/").status_code == 200
    assert Publication.objects.get(pk=pid).statut == "BROUILLON"
    admin.post(f"/api/gestion/publications/{pid}/valider/")
    dup = chercheur_api.post("/api/gestion/publications/",
                             pub_payload(m, venue=v.pk, titre="Deep  Glioma segmentation!"),
                             format="json")
    assert "titre" in dup.json()


def test_publication_needs_internal_author(chercheur_api):
    r = chercheur_api.post("/api/gestion/publications/", {
        "type": "RAPPORT", "titre": "T", "annee": 2024, "institution": "ISI",
        "auteurs": [{"nom_externe": "X"}]}, format="json")
    assert "auteurs" in r.json()


def test_bibtex_and_csv_export(api):
    m = membre()
    p = Publication.objects.create(type="JOURNAL", titre="On {braces}", annee=2024,
                                   statut="VALIDE", doi="10.1/x")
    p.auteurs.create(ordre=1, membre=m)
    bib = api.get("/api/publications/export/bibtex/").content.decode()
    assert "@article{" in bib and r"On \{braces\}" in bib and "doi = {10.1/x}" in bib
    assert "On {braces}" in api.get("/api/publications/export/csv/").content.decode()


def test_director_and_axe_detail(api):
    from apps.lab.models import AxeRecherche

    d = membre("Dir", est_directeur=True)
    axe = AxeRecherche.objects.create(intitule="IA")
    d.axes.add(axe)
    assert api.get("/api/directeur/").json()["slug"] == d.slug
    assert api.get(f"/api/axes/{axe.slug}/").json()["membres"][0]["slug"] == d.slug


def test_settings_page_shows_smtp_server(api, settings):
    settings.MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend",
                                    "OPTIONS": {"host": "mail", "port": 1025}}}
    api.force_authenticate(User.objects.create_user("root@t.local", "x", role="SUPER_ADMIN"))
    res = api.get("/api/gestion/parametres/")
    assert res.status_code == 200 and res.json()["smtp_host"] == "mail:1025"
    assert "smtp_host" not in api.get("/api/parametres/").json()  # server detail stays private


def test_thesis_past_three_years_is_flagged(admin, chercheur_api):
    from django.utils import timezone

    from apps.lab.models import Encadrement

    today = timezone.localdate()
    started = today.year - (3 if today.month >= 9 else 4)  # now in the 4th year
    late = Encadrement.objects.create(etudiant=membre("Late", "DOCTORANT"), type="THESE",
                                      sujet="Graphs", annee_premiere_inscription=started)
    late.encadrants.add(chercheur_api.membre)
    on_time = Encadrement.objects.create(etudiant=membre("New", "DOCTORANT"), type="THESE",
                                         sujet="Vision", annee_premiere_inscription=today.year)
    assert late.annee_en_cours == 4 and late.depassement and not on_time.depassement
    flagged = admin.get("/api/gestion/tableau-de-bord/").json()["theses_en_depassement"]
    assert [i["id"] for i in flagged] == [late.id] and flagged[0]["statut"] == "4"
    mine = chercheur_api.get("/api/gestion/tableau-de-bord/").json()["theses_en_depassement"]
    assert [i["id"] for i in mine] == [late.id]
    row = admin.get(f"/api/gestion/encadrements/{late.id}/").json()
    assert row["depassement"] is True and row["annee_en_cours"] == 4


def test_profile_lists_coauthors_from_validated_publications(api):
    from apps.publications.models import PublicationAuteur

    a, b, c = membre("Alpha"), membre("Beta"), membre("Gamma")

    def pub(statut, *authors):
        p = Publication.objects.create(type="JOURNAL", titre=f"P{Publication.objects.count()}",
                                       annee=2024, statut=statut)
        for i, m in enumerate(authors):
            PublicationAuteur.objects.create(publication=p, ordre=i, membre=m)
        PublicationAuteur.objects.create(publication=p, ordre=9, nom_externe="Ext Person")

    pub("VALIDE", a, b)
    pub("VALIDE", a, b, c)
    pub("BROUILLON", a, c)
    co = api.get(f"/api/membres/{a.slug}/").json()["coauteurs"]
    assert [(x["membre"]["slug"], x["nombre"]) for x in co] == [(b.slug, 2), (c.slug, 1)]


def test_dashboard_queue_and_personal_items(admin, chercheur_api):
    """Admins get one queue across kinds and no sign-in noise; researchers get their own items."""
    from apps.core.audit import audit
    from apps.publications.models import Publication

    u = User.objects.get(email="a@x.tn")
    audit(u, "login", u)
    audit(u, "download", u)
    d = admin.get("/api/gestion/tableau-de-bord/").json()
    assert all(x["statut"] not in ("login", "download") for x in d["dernieres_modifications"])
    assert all(x["lien"].startswith("/espace/") for x in d["a_valider"])
    assert "campagne" in d and d["mes_elements"] == []

    me = User.objects.get(email="c@x.tn")
    pub = Publication.objects.create(titre="Brouillon perso", type="JOURNAL", annee=2025, cree_par=me)
    mine = chercheur_api.get("/api/gestion/tableau-de-bord/").json()
    assert [x["lien"] for x in mine["mes_elements"]] == [f"/espace/publications/{pub.id}"]
    assert set(mine["mes_compteurs"]) == {"publications_validees", "publications_en_attente",
                                          "encadrements_en_cours"}


def test_admin_invites_researchers_but_not_admins():
    User.objects.create_user("boss@x.tn", "s3cret-pass!", role=User.Role.SUPER_ADMIN)
    User.objects.create_user("adm@x.tn", "s3cret-pass!", role=User.Role.ADMIN)
    api = login(client_(), "adm@x.tn")
    r = api.post("/api/gestion/comptes/", {"email": "doc@x.tn", "role": "CHERCHEUR"}, format="json")
    assert r.status_code == 201, r.json()
    r = api.post("/api/gestion/comptes/", {"email": "x@x.tn", "role": "ADMIN"}, format="json")
    assert r.status_code == 400 and "role" in r.json()
    emails = [u["email"] for u in api.get("/api/gestion/comptes/").json()["results"]]
    assert emails == ["doc@x.tn"]  # no admin accounts in an admin's list
    uid = User.objects.get(email="doc@x.tn").pk
    assert api.patch(f"/api/gestion/comptes/{uid}/", {"role": "SUPER_ADMIN"},
                     format="json").status_code == 400
    assert api.delete(f"/api/gestion/comptes/{uid}/").status_code == 403


def test_accounts_without_member_record_see_only_their_own_publications(admin):
    """`auteurs__membre=None` must not match other people's publications (external authors)."""
    from apps.publications.models import Publication, PublicationAuteur

    other = Publication.objects.create(titre="Someone else", type="JOURNAL", annee=2025,
                                       statut="VALIDE")
    PublicationAuteur.objects.create(publication=other, ordre=1, nom_externe="John Doe")
    sub = Publication.objects.create(titre="Pending elsewhere", type="JOURNAL", annee=2025,
                                     statut="SOUMIS")
    PublicationAuteur.objects.create(publication=sub, ordre=1, nom_externe="Jane Roe")
    for role in ("CHERCHEUR", "MEMBRE"):
        User.objects.create_user(f"{role}@x.tn", "s3cret-pass!", role=role)
        api = login(client_(), f"{role}@x.tn")
        if role == "CHERCHEUR":
            assert api.get("/api/gestion/publications/").json()["count"] == 0
            assert api.post(f"/api/gestion/publications/{other.pk}/corriger/").status_code == 404
            assert api.get("/api/gestion/encadrements/").json()["count"] == 0
        assert api.get("/api/gestion/tableau-de-bord/").json()["mes_elements"] == []
    assert Publication.objects.get(pk=other.pk).statut == "VALIDE"
