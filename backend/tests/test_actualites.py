"""Home news feed and stats (§3.1): public data only, newest first."""
from datetime import date, timedelta

import pytest
from django.utils import timezone

from apps.events.models import Evenement
from apps.lab.models import Encadrement, Membre
from apps.publications.models import Publication
from apps.reports.models import Projet

from .doc_factories import make_doc

pytestmark = pytest.mark.django_db


def test_feed_mixes_sources_and_hides_non_public(api):
    now = timezone.now()
    Publication.objects.create(type="JOURNAL", titre="Validated", annee=2025, statut="VALIDE",
                               classement="Q1", valide_le=now - timedelta(days=1))
    Publication.objects.create(type="JOURNAL", titre="Draft", annee=2025, statut="BROUILLON")
    Evenement.objects.create(titre="Past seminar", type="SEMINAIRE",
                             date_debut=now - timedelta(days=3))
    Evenement.objects.create(titre="Future day", type="JOURNEE", date_debut=now + timedelta(days=3))
    pub_doc = make_doc("Open thesis", type="THESE")
    pub_doc.publie_le = now - timedelta(days=2)
    pub_doc.save()
    secret = make_doc("Secret report", visibilite="PRIVE")
    secret.publie_le = now
    secret.save()
    phd = Membre.objects.create(prenom="Sara", nom="Ali", categorie="DOCTORANT")
    Encadrement.objects.create(etudiant=phd, type="THESE", sujet="Graphs", statut="SOUTENU",
                               annee_premiere_inscription=2021,
                               date_soutenance=date.today() - timedelta(days=4))

    feed = api.get("/api/actualites/").json()
    assert [i["titre"] for i in feed] == ["Validated", "Open thesis", "Past seminar", "Graphs"]
    assert [i["type"] for i in feed] == ["publication", "document", "evenement", "soutenance"]
    assert feed[0]["rang"] == "Q1" and feed[0]["url"].startswith("/publications?q=")
    assert feed[1]["url"] == f"/documents/{pub_doc.id}"
    assert feed[3]["url"] == f"/chercheurs/{phd.slug}"


def test_stats_count_running_projects(api):
    today = date.today()
    common = {"annee": today.year, "type": "NATIONAL", "intitule": "P"}
    Projet.objects.create(statut="VALIDE", date_debut=today - timedelta(days=30), **common)
    Projet.objects.create(statut="VALIDE", date_debut=today - timedelta(days=90),
                          date_fin=today - timedelta(days=1), **common)  # finished
    Projet.objects.create(statut="BROUILLON", **common)  # not validated
    assert api.get("/api/stats/").json()["projets_en_cours"] == 1


def test_statistics_count_only_validated_work(api):
    year = timezone.localdate().year
    Publication.objects.create(type="JOURNAL", titre="A", annee=year, statut="VALIDE",
                               classement="Q1")
    Publication.objects.create(type="CONF_INT", titre="B", annee=year - 1, statut="VERROUILLE",
                               classement="A")
    Publication.objects.create(type="JOURNAL", titre="Draft", annee=year, statut="BROUILLON",
                               classement="Q1")
    body = api.get("/api/statistiques/").json()
    per_year = {r["cle"]: r["nombre"] for r in body["publications_par_annee"]}
    assert len(per_year) == 10 and per_year[str(year)] == 1 and per_year[str(year - 1)] == 1
    ranks = {r["cle"]: r["nombre"] for r in body["publications_par_classement"]}
    assert ranks["Q1"] == 1 and ranks["A"] == 1 and ranks["Q2"] == 0
    assert {r["cle"]: r["nombre"] for r in body["publications_par_type"]} == {
        "JOURNAL": 1, "CONF_INT": 1}


def test_rss_lists_public_items_only(api):
    Publication.objects.create(type="JOURNAL", titre="Validated & co", annee=2025,
                               statut="VALIDE", valide_le=timezone.now())
    Publication.objects.create(type="JOURNAL", titre="Draft", annee=2025, statut="BROUILLON")
    res = api.get("/api/actualites/rss/")
    body = res.content.decode()
    assert res.status_code == 200 and res["Content-Type"].startswith("application/rss+xml")
    assert "Publication : Validated &amp; co" in body and "Draft" not in body


def test_ical_agenda_is_valid_rfc5545(api):
    long_title = "Séminaire, IA; explicable " * 6
    ev = Evenement.objects.create(titre=long_title, type="SEMINAIRE", lieu="Salle 1, ISI",
                                  date_debut=timezone.now() + timedelta(days=2),
                                  description="<p>Ligne 1</p>\n<p>Ligne 2</p>")
    Evenement.objects.create(titre="Old", type="SEMINAIRE",
                             date_debut=timezone.now() - timedelta(days=400))
    res = api.get("/api/evenements/agenda/")
    assert res.status_code == 200 and res["Content-Type"].startswith("text/calendar")
    raw = res.content.decode()
    lines = raw.split("\r\n")
    assert lines[0] == "BEGIN:VCALENDAR" and raw.endswith("END:VCALENDAR\r\n")
    assert all(len(line.encode()) <= 75 for line in lines)
    unfolded = raw.replace("\r\n ", "")
    assert "SUMMARY:Séminaire\\, IA\\; explicable" in unfolded
    assert "LOCATION:Salle 1\\, ISI" in unfolded and f"UID:evenement-{ev.pk}@" in unfolded
    assert "Old" not in unfolded
    one = api.get(f"/api/evenements/{ev.slug}/ics/")
    assert one.status_code == 200 and one.content.decode().count("BEGIN:VEVENT") == 1
