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
