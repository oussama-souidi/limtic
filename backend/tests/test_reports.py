"""Part 2 acceptance tests (Annex E criteria) on a small fake dataset."""

import hashlib
import io
from datetime import date

import pytest
from docx import Document

from apps.accounts.models import User
from apps.events.models import Evenement
from apps.lab.models import Encadrement, Etablissement, Membre
from apps.publications.models import Publication, Venue
from apps.reports.models import Campagne, Convention, LigneBudget, Projet, StructureIdentite

from .test_gestion import client_, login

pytestmark = pytest.mark.django_db
N = 2025


def mk(nom, categorie, grade="", cin=None, **kw):
    m = Membre(nom=nom, prenom="X", categorie=categorie, grade=grade, **kw)
    if cin:
        m.set_cin(cin)
    m.save()
    return m


@pytest.fixture
def dataset():
    isi = Etablissement.objects.create(nom="ISI", universite="UTM")
    e = {"etablissement": isi}
    a1 = mk("Prof", "ENSEIGNANT_CHERCHEUR", "PES", "10000001", est_directeur=True, **e)
    mk("Mc", "ENSEIGNANT_CHERCHEUR", "MC", "10000002", **e)
    b1 = mk("Ma", "ENSEIGNANT_CHERCHEUR", "MA", "10000003", **e)
    mk("Parti", "ENSEIGNANT_CHERCHEUR", "MA", "10000004", date_sortie=date(N - 1, 6, 1), **e)
    mk("Assist", "CADRE_ASSIMILE", "ASSISTANT", "10000005", **e)
    d1 = mk("Doc", "DOCTORANT", cin="10000006", **e)
    d2 = mk("Docsoutenu", "DOCTORANT", cin="10000007", **e)
    m1 = mk("Master", "MASTERIEN", cin="10000008", **e)
    enc = Encadrement.objects.create(etudiant=d1, type="THESE", sujet="S1",
                                     annee_premiere_inscription=N - 2)
    enc.encadrants.add(a1)
    these = Encadrement.objects.create(etudiant=d2, type="THESE", sujet="S2", titre="Titre",
                                       annee_premiere_inscription=N - 4, statut="SOUTENU",
                                       date_soutenance=date(N, 5, 1))
    these.encadrants.add(a1)
    Encadrement.objects.create(etudiant=m1, type="MASTERE", sujet="M1",
                               annee_premiere_inscription=N, statut="SOUTENU",
                               date_soutenance=date(N, 9, 1)).encadrants.add(b1)
    v = Venue.objects.create(type="JOURNAL", nom="A very long journal title " * 4)
    for i, (idx, impact) in enumerate([("WOS_JCR", True), ("WOS_JCR", True), ("SCOPUS", False)]):
        p = Publication.objects.create(type="JOURNAL", titre=f"P{i}", annee=N, venue=v,
                                       indexation=idx, est_impactee=impact, statut="VALIDE")
        p.auteurs.create(ordre=1, membre=a1)
    ch = Publication.objects.create(type="CHAPITRE", titre="Chap", annee=N, editeur="Springer",
                                    titre_ouvrage="Book", indexation="AUTRE", statut="VALIDE")
    ch.auteurs.create(ordre=1, membre=b1)
    Evenement.objects.create(titre="Journée", type="JOURNEE",
                             date_debut=f"{N}-03-01T09:00:00Z", organise_par_labo=True)
    Convention.objects.create(annee=N, reference="Conv-1", type="SOCIO_ECONOMIQUE",
                              statut="VALIDE")
    Projet.objects.create(annee=N - 1, intitule="Projet PRIMA", type="INTERNATIONAL",
                          coordinateur=a1, date_debut=date(N - 1, 1, 1),
                          date_fin=date(N + 1, 1, 1), statut="VALIDE")
    StructureIdentite.objects.create(code="LR16ES06", email="lab@isi.tn",
                                     site_web="https://limtic.tn", chef=a1)
    return {"directeur": a1}


@pytest.fixture
def superadmin():
    User.objects.create_user("s@x.tn", "s3cret-pass!", role=User.Role.SUPER_ADMIN)
    return login(client_(), "s@x.tn")


@pytest.fixture
def admin_api():
    User.objects.create_user("ad@x.tn", "s3cret-pass!", role=User.Role.ADMIN)
    return login(client_(), "ad@x.tn")


def open_campaign(api):
    r = api.post("/api/report/campagnes/", {"annee": N}, format="json")
    assert r.status_code == 201, r.json()
    return Campagne.objects.get(annee=N)


def test_summary_is_computed_from_records(dataset, superadmin):
    open_campaign(superadmin)
    s = {x["code"]: x for x in superadmin.get(f"/api/report/{N}/summary/").json()}
    expected = {"ec_a": 2, "ec_b": 1, "doctorants": 2, "masteriens": 1, "cadres": 1,
                "impactees": 2, "ouvrages": 0, "chapitres": 1, "brevets": 0, "theses": 1,
                "masteres": 1, "seminaires": 1, "conventions": 1, "cooperation": 1}
    assert {k: int(s[k]["valeur"]) for k in expected} == expected
    # numbering comes from the template, identical everywhere (Annex D-2)
    assert s["ec_a"]["numero"] == "I-1" and s["chapitres"]["numero"] == "II-3"


def test_checks_block_then_pass(dataset, superadmin):
    c = open_campaign(superadmin)
    checks = superadmin.get(f"/api/report/{N}/checks/").json()
    assert any(x["code"] == "F2" for x in checks["bloquants"])
    superadmin.patch(f"/api/report/{N}/resume/", {"historique": "h", "bilan": "x" * 501},
                     format="json")
    r = superadmin.patch(f"/api/report/{N}/resume/", {"historique": "h", "bilan": "x" * 501},
                         format="json")
    assert r.status_code == 400  # 500-character limit (RA-09)
    superadmin.patch(f"/api/report/{N}/resume/",
                     {"historique": "Historique.", "bilan": "7 thèses soutenues."}, format="json")
    checks = superadmin.get(f"/api/report/{N}/checks/").json()
    assert not checks["bloquants"], checks["bloquants"]
    assert any(x["code"] == "F2_INCOHERENT" for x in checks["avertissements"])
    assert all(x["lien"].startswith("/espace/") for x in checks["avertissements"])
    # closing is refused while blocking checks exist
    Membre.objects.filter(nom="Ma").update(cin_hash=None, cin_chiffre="")
    for st in ("SAISIE_OUVERTE", "REVUE"):
        superadmin.patch(f"/api/report/campagnes/{N}/statut/", {"statut": st}, format="json")
    r = superadmin.patch(f"/api/report/campagnes/{N}/statut/", {"statut": "CLOTUREE"},
                         format="json")
    assert r.status_code == 400 and r.json()["controles"]
    c.refresh_from_db()
    assert c.statut == "REVUE"


def test_only_one_campaign_open_at_a_time(dataset, superadmin):
    open_campaign(superadmin)
    superadmin.patch(f"/api/report/campagnes/{N}/statut/", {"statut": "SAISIE_OUVERTE"}, format="json")
    superadmin.post("/api/report/campagnes/", {"annee": N + 1}, format="json")
    r = superadmin.patch(f"/api/report/campagnes/{N + 1}/statut/", {"statut": "SAISIE_OUVERTE"},
                         format="json")
    assert r.status_code == 400 and str(N) in r.json()["detail"]


def ready_to_close(api):
    open_campaign(api)
    api.patch(f"/api/report/{N}/resume/", {"historique": "H.", "bilan": "1 thèse."},
              format="json")
    for st in ("SAISIE_OUVERTE", "REVUE", "CLOTUREE"):
        r = api.patch(f"/api/report/campagnes/{N}/statut/", {"statut": st}, format="json")
        assert r.status_code == 200, r.json()


def test_close_locks_records_and_final_generation(dataset, superadmin, admin_api, client):
    ready_to_close(superadmin)
    assert set(Publication.objects.filter(annee=N).values_list("statut", flat=True)) == {
        "VERROUILLE"}
    r = superadmin.post(f"/api/report/{N}/generate/", {"final": True, "avec_cin": True},
                        format="json")
    assert r.status_code == 201, r.json()
    rid = r.json()["id"]
    assert r.json()["formats"][0]["sha256"]
    # admin cannot see nor download the CIN version
    assert admin_api.get(f"/api/report/{N}/versions/").json() == []
    assert admin_api.get(f"/api/report/files/{rid}/download/").status_code == 403
    dl = superadmin.get(f"/api/report/files/{rid}/download/?format=docx").json()
    assert client.get(dl["url"]).status_code == 403  # link bound to the requester
    resp = superadmin.get(dl["url"])
    body = b"".join(resp.streaming_content) if hasattr(resp, "streaming_content") else resp.content
    assert hashlib.sha256(body).hexdigest() == dl["sha256"]
    text = "\n".join(p.text for p in Document(io.BytesIO(body)).paragraphs)
    assert "PROVISOIRE" not in text
    assert "Nombre total des enseignants-chercheurs corps A : 2" in text
    tables = Document(io.BytesIO(body)).tables
    assert any("10000001" in c.text for t in tables for row in t.rows for c in row.cells)
    # stored encrypted at rest (CIN)
    from apps.core.files import private_path
    from apps.reports.models import RapportGenere

    path = RapportGenere.objects.get(pk=rid).fichiers["docx"]["path"]
    assert private_path(path).read_bytes()[:2] != b"PK"
    # editing a member after closing does not change the archived file
    Membre.objects.filter(nom="Prof").update(nom="Changed")
    again = superadmin.get(f"/api/report/files/{rid}/download/?format=docx").json()
    assert again["sha256"] == dl["sha256"]


def test_provisional_has_watermark_and_no_cin(dataset, superadmin, admin_api, client):
    open_campaign(superadmin)
    r = superadmin.post(f"/api/report/{N}/generate/", {"final": False}, format="json")
    assert r.status_code == 201
    final = superadmin.post(f"/api/report/{N}/generate/", {"final": True}, format="json")
    assert final.status_code == 400  # campaign not closed
    dl = admin_api.get(f"/api/report/files/{r.json()['id']}/download/?format=docx").json()
    resp = admin_api.get(dl["url"])
    body = b"".join(resp.streaming_content)
    doc = Document(io.BytesIO(body))
    assert "PROVISOIRE" in doc.sections[0].header.paragraphs[0].text
    assert not any("10000001" in c.text for t in doc.tables for row in t.rows for c in row.cells)
    assert r.json()["formats"][0]["nom"].startswith(f"LIMTIC_Rapport_activite_{N}_v1_provisoire")
    hist = superadmin.get(f"/api/report/{N}/telechargements/").json()
    assert hist[0]["utilisateur"] == "ad@x.tn" and hist[0]["format"] == "docx"


def test_expired_link_refused(dataset, superadmin, monkeypatch):
    open_campaign(superadmin)
    rid = superadmin.post(f"/api/report/{N}/generate/", {}, format="json").json()["id"]
    url = superadmin.get(f"/api/report/files/{rid}/download/").json()["url"]
    assert superadmin.get(url).status_code == 200
    from apps.core import files

    monkeypatch.setattr(files, "DEFAULT_MAX_AGE", -1)
    resp = superadmin.get(url)  # same user, only the age differs
    assert resp.status_code == 403 and b"expir" in resp.content


def test_budget_and_fiche_workflow(dataset, superadmin):
    open_campaign(superadmin)
    lignes = superadmin.get(f"/api/report/{N}/budget/").json()
    assert len(lignes) == 10
    superadmin.put(f"/api/report/{N}/budget/", [
        {"rubrique": "MISSIONS", "credits_disponibles": "1000", "credits_engages": "400"}],
        format="json")
    assert LigneBudget.objects.get(campagne__annee=N, rubrique="MISSIONS").reliquat == 600
    s = {x["code"]: x["valeur"] for x in superadmin.get(f"/api/report/{N}/summary/").json()}
    assert float(s["budget"]) == 600
    # researcher creates a patent draft, submits, admin validates → counted
    m = Membre.objects.get(nom="Ma")
    User.objects.create_user("r@x.tn", "s3cret-pass!", role=User.Role.CHERCHEUR, membre=m)
    r = login(client_(), "r@x.tn")
    b = r.post("/api/report/fiches/brevets/", {"annee": N, "type": "INNORPI",
               "reference": "TN2025/1", "intitule": "Brevet", "inventeurs": [m.pk]},
               format="json")
    assert b.status_code == 201, b.json()
    assert r.post(f"/api/report/fiches/brevets/{b.json()['id']}/valider/").status_code == 403
    r.post(f"/api/report/fiches/brevets/{b.json()['id']}/soumettre/")
    superadmin.post(f"/api/report/fiches/brevets/{b.json()['id']}/valider/")
    s = {x["code"]: x["valeur"] for x in superadmin.get(f"/api/report/{N}/summary/").json()}
    assert s["brevets"] == "1"
    assert r.post("/api/report/fiches/conventions/", {}, format="json").status_code == 403
    # "Mes fiches d'activité": a researcher reads campaigns (to find the open one), never edits
    assert [c["annee"] for c in r.get("/api/report/campagnes/").json()] == [N]
    assert r.patch(f"/api/report/campagnes/{N}/statut/", {"statut": "REVUE"},
                   format="json").status_code == 403


def test_deadline_reminders(dataset):
    from datetime import timedelta

    from django.core import mail
    from django.core.management import call_command
    from django.utils import timezone

    Campagne.objects.create(annee=N, statut="SAISIE_OUVERTE",
                            date_echeance=timezone.localdate() + timedelta(days=7))
    lazy = mk("Lazy", "ENSEIGNANT_CHERCHEUR", "MA")
    User.objects.create_user("lazy@x.tn", "x", role=User.Role.CHERCHEUR, membre=lazy)
    User.objects.create_user("busy@x.tn", "x", role=User.Role.CHERCHEUR,
                             membre=Membre.objects.get(nom="Prof"))  # has validated pubs
    call_command("rappels_campagne")
    assert [m.to for m in mail.outbox] == [["lazy@x.tn"]]


def test_annexe_e_import_reproduces_2025_totals(superadmin):
    """Annex E: after importing the (anonymised) 2025 tables, the summary matches the report."""
    from pathlib import Path

    from django.core.files.uploadedfile import SimpleUploadedFile

    folder = Path(__file__).parents[1] / "apps/reports/fixtures/annexe_e"
    for cat in ("membres", "encadrements", "publications", "conventions", "projets",
                "evenements"):
        r = superadmin.post(f"/api/report/import/{cat}/", {"fichier": SimpleUploadedFile(
            f"{cat}.csv", (folder / f"{cat}.csv").read_bytes())}, format="multipart")
        rejected = [x for x in r.json()["lignes"] if x["statut"] != "importee"]
        assert not rejected, (cat, rejected[:3])
    # §15.6 open points, set to reproduce the 2025 figures
    superadmin.post("/api/report/campagnes/", {"annee": N, "iii3_inclut_projets": False},
                    format="json")
    s = {x["code"]: int(float(x["valeur"]))
         for x in superadmin.get(f"/api/report/{N}/summary/").json()}
    assert s == {"ec_a": 12, "ec_b": 30, "doctorants": 27, "masteriens": 15, "cadres": 15,
                 "impactees": 47, "ouvrages": 0, "chapitres": 3, "brevets": 0, "obtentions": 0,
                 "habilitations": 0, "theses": 7, "masteres": 14, "seminaires": 1,
                 "conventions": 5, "cooperation": 0, "budget": 0}


def test_import_reports_bad_lines(superadmin):
    from django.core.files.uploadedfile import SimpleUploadedFile

    csv_ = "type;titre;annee;revue;indexation;auteurs\nJOURNAL;Sans année;;R;WOS_JCR;X Y\n"
    r = superadmin.post("/api/report/import/publications/",
                        {"fichier": SimpleUploadedFile("p.csv", csv_.encode())},
                        format="multipart")
    assert r.json()["importees"] == 0 and r.json()["lignes"][0]["statut"] == "rejetee"


def test_my_activity_sheet(dataset):
    a1 = dataset["directeur"]
    User.objects.create_user("me@x.tn", "s3cret-pass!", role=User.Role.CHERCHEUR, membre=a1)
    api = login(client_(), "me@x.tn")
    r = api.get(f"/api/report/me/activity/?year={N}")
    assert r.status_code == 200
    text = "\n".join(p.text for p in Document(io.BytesIO(r.content)).paragraphs)
    assert "Publications (3)" in text and "10000001" not in text


def test_auto_reuse(dataset, superadmin):
    """§15.5: defence pre-fills the thesis record; F1 head defaults to the director in the
    checks too; F2 themes come from the active axes even when F2 is created lazily."""
    from apps.lab.models import AxeRecherche
    from apps.reports import rules
    from apps.reports.models import ResumeActivites

    enc = Encadrement.objects.get(sujet="S1")
    r = superadmin.patch(f"/api/gestion/encadrements/{enc.id}/",
                         {"statut": "SOUTENU", "date_soutenance": f"{N}-06-30"}, format="json")
    assert r.status_code == 200, r.json()
    enc.refresh_from_db()
    assert enc.titre == "S1"

    StructureIdentite.objects.update(chef=None)
    AxeRecherche.objects.create(intitule="Vision par ordinateur", actif=True)
    c = Campagne.objects.create(annee=N)
    assert not any(x["code"] == "F1" and "chef" in x["message"] for x in rules.checks(c))
    assert superadmin.get("/api/report/identite/").json()["chef_nom"]
    assert not ResumeActivites.objects.filter(campagne=c).exists()
    resume = superadmin.get(f"/api/report/{N}/resume/").json()
    assert "Vision par ordinateur" in resume["thematiques"]


@pytest.mark.parametrize("reply, source", [
    (("En 2025, le laboratoire a fait soutenir 1 thèse et 1 mastère, avec 2 publications "
      "impactées."), "modele"),
    ("Le laboratoire a fait soutenir 3 thèses.", "regles"),  # wrong figure
    ("Le laboratoire compte 17 partenaires.", "regles"),  # invented figure
    ("Le laboratoire a soutenu une thèse et obtenu un brevet.", "regles"),  # figures in words
    ("Le laboratoire a fait soutenir 1 thèse et a reçu 1 prix.", "regles"),  # reused figure
    ("x" * 501, "regles"),  # too long for the field
    (None, "regles"),  # no model running
])
def test_bilan_draft_is_checked_against_figures(dataset, superadmin, monkeypatch, reply, source):
    from apps.core import llm

    prompts = []

    def fake_chat(system, user, max_tokens=None):
        prompts.append(user)
        return reply.replace("2025", str(N)) if reply else None

    monkeypatch.setattr(llm, "chat", fake_chat)
    open_campaign(superadmin)
    r = superadmin.post(f"/api/report/{N}/resume/brouillon/")
    assert r.status_code == 200 and r.json()["source"] == source
    if source == "regles":
        assert "1 thèses" in r.json()["texte"]  # the fixed template
    # Aggregates only: no member name or CIN reaches the model.
    names = list(Membre.objects.values_list("nom", flat=True))
    assert names and not any(n in prompts[0] for n in names)
    from apps.reports.models import ResumeActivites

    assert not ResumeActivites.objects.filter(campagne__annee=N).exclude(bilan="").exists()
