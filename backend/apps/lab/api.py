import django_filters
from django.db.models import Count, F, Prefetch, Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.events.models import Evenement
from apps.publications.models import PUBLIC_STATUTS, Publication

from .models import AxeRecherche, Encadrement, Etablissement, Membre
from .serializers import (
    ActualiteSerializer,
    AxeDetailSerializer,
    AxeSerializer,
    EtablissementSerializer,
    MembreDetailSerializer,
    MembreListSerializer,
    StatistiquesSerializer,
    StatsSerializer,
)


class MembreFilter(django_filters.FilterSet):
    axe = django_filters.CharFilter(field_name="axes__slug")
    encadrant = django_filters.CharFilter(field_name="inscriptions__encadrants__slug")
    annee_inscription = django_filters.NumberFilter(
        field_name="inscriptions__annee_premiere_inscription"
    )
    promotion = django_filters.CharFilter(field_name="inscriptions__promotion")

    class Meta:
        model = Membre
        fields = ["categorie", "grade", "statut", "est_directeur"]


class MembreViewSet(viewsets.ReadOnlyModelViewSet):
    # Dev A: turn into ModelViewSet with admin write serializers (incl. CIN) — keep CIN out of
    # these public serializers.
    lookup_field = "slug"
    filterset_class = MembreFilter
    search_fields = ["nom", "prenom", "specialite"]
    ordering_fields = ["nom", "date_entree"]

    def get_queryset(self):
        enc = Encadrement.objects.prefetch_related("encadrants").select_related("etudiant")
        return (
            Membre.objects.prefetch_related("axes")
            .select_related("etablissement")
            .prefetch_related(Prefetch("encadrements", queryset=enc))
            .prefetch_related(Prefetch("inscriptions", queryset=enc))
            .distinct()
        )

    def get_serializer_class(self):
        return MembreDetailSerializer if self.action == "retrieve" else MembreListSerializer


class AxeViewSet(viewsets.ReadOnlyModelViewSet):
    lookup_field = "slug"
    pagination_class = None

    def get_serializer_class(self):
        return AxeDetailSerializer if self.action == "retrieve" else AxeSerializer

    def get_queryset(self):
        membres = Membre.objects.filter(statut=Membre.Statut.ACTIF)
        return AxeRecherche.objects.filter(actif=True).prefetch_related(
            "responsables", Prefetch("membres", queryset=membres)
        ).annotate(
            nb_membres=Count("membres", distinct=True),
            nb_publications=Count(
                "publications",
                filter=Q(publications__statut__in=PUBLIC_STATUTS),
                distinct=True,
            ),
        )


class EtablissementViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Etablissement.objects.all()
    serializer_class = EtablissementSerializer
    pagination_class = None


class StatsView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=StatsSerializer)
    def get(self, request):
        actifs = Membre.objects.filter(statut=Membre.Statut.ACTIF)
        C = Membre.Categorie
        return Response(
            {
                "chercheurs": actifs.filter(categorie=C.ENSEIGNANT_CHERCHEUR).count(),
                "doctorants": actifs.filter(categorie=C.DOCTORANT).count(),
                "masteriens": actifs.filter(categorie=C.MASTERIEN).count(),
                "publications": Publication.objects.filter(statut__in=PUBLIC_STATUTS).count(),
                "evenements_a_venir": Evenement.objects.filter(
                    date_debut__gt=timezone.now()
                ).count(),
                "axes": AxeRecherche.objects.filter(actif=True).count(),
                "projets_en_cours": projets_en_cours(),
            }
        )


class StatistiquesView(APIView):
    """Public statistics (§3.1 extension): counts over validated publications and defences."""

    permission_classes = [permissions.AllowAny]
    YEARS = 10
    RANKS = ["Q1", "Q2", "Q3", "Q4", "A*", "A", "B", "C"]

    @extend_schema(responses=StatistiquesSerializer)
    def get(self, request):
        pubs = Publication.objects.filter(statut__in=PUBLIC_STATUTS)
        since = timezone.localdate().year - self.YEARS + 1

        def rows(qs, key, labels=None):
            return [{"cle": str(r[key]), "libelle": (labels or {}).get(r[key], str(r[key])),
                     "nombre": r["n"]} for r in qs.values(key).annotate(n=Count("id"))]

        by_year = {r["annee"]: r["n"] for r in pubs.filter(annee__gte=since)
                   .values("annee").annotate(n=Count("id"))}
        by_rank = dict(pubs.exclude(classement="").values_list("classement")
                       .annotate(n=Count("id")).values_list("classement", "n"))
        sout = (Encadrement.objects.filter(statut=Encadrement.Statut.SOUTENU,
                                           date_soutenance__year__gte=since)
                .values("date_soutenance__year").annotate(n=Count("id")))
        sout = {r["date_soutenance__year"]: r["n"] for r in sout}
        years = range(since, since + self.YEARS)
        return Response(StatistiquesSerializer({
            # Every year listed, zeros included: a gap in the bars is information.
            "publications_par_annee": [{"cle": str(y), "libelle": str(y),
                                        "nombre": by_year.get(y, 0)} for y in years],
            "publications_par_type": sorted(
                rows(pubs, "type", dict(Publication.Type.choices)), key=lambda r: -r["nombre"]),
            "publications_par_classement": [{"cle": r, "libelle": r, "nombre": by_rank.get(r, 0)}
                                            for r in self.RANKS],
            "publications_par_axe": [
                {"cle": a.slug, "libelle": a.intitule, "nombre": a.n}
                for a in AxeRecherche.objects.filter(actif=True).annotate(n=Count(
                    "publications", filter=Q(publications__statut__in=PUBLIC_STATUTS),
                    distinct=True)).order_by("ordre", "intitule")],
            "soutenances_par_annee": [{"cle": str(y), "libelle": str(y), "nombre": sout.get(y, 0)}
                                      for y in years],
        }).data)


def projets_en_cours() -> int:
    """Validated projects (F17) running today: started, and not finished."""
    from apps.reports.models import Projet

    today = timezone.localdate()
    return (Projet.objects.filter(statut__in=PUBLIC_STATUTS)
            .filter(Q(date_debut__isnull=True) | Q(date_debut__lte=today))
            .filter(Q(date_fin__isnull=True) | Q(date_fin__gte=today)).count())


class ActualitesView(APIView):
    """Home news feed (§3.1): validated publications, past events, documents published for
    visitors and defended theses, newest first. Only public data, whoever asks."""

    permission_classes = [permissions.AllowAny]
    LIMIT, PER_SOURCE = 10, 4

    @extend_schema(responses=ActualiteSerializer(many=True))
    def get(self, request):
        return Response(ActualiteSerializer(actualites(self.LIMIT, self.PER_SOURCE),
                                            many=True).data)


def actualites(limit: int, per_source: int) -> list[dict]:
    """Merged public news items, newest first (also feeds the RSS export)."""
    from django.contrib.auth.models import AnonymousUser

    from apps.documents.access import visible_documents

    # Each source gives at most per_source items, so one busy source cannot fill the feed.
    n, now = per_source, timezone.now()
    public_docs = visible_documents(AnonymousUser())
    items = []
    pubs = (Publication.objects.filter(statut__in=PUBLIC_STATUTS)
            .select_related("venue").order_by(F("valide_le").desc(nulls_last=True), "-cree_le")[:n])
    for p in pubs:
        url = f"/publications/{p.id}"
        items.append({"type": "publication", "date": (p.valide_le or p.cree_le).date(),
                      "titre": p.titre, "rang": p.classement,
                      "detail": " · ".join(filter(None, [p.get_type_display(),
                                                         p.venue.nom if p.venue else "",
                                                         str(p.annee)])),
                      "url": url})
    for e in Evenement.objects.filter(date_debut__lte=now).order_by("-date_debut")[:n]:
        items.append({"type": "evenement", "date": timezone.localdate(e.date_debut),
                      "titre": e.titre, "rang": "", "url": f"/evenements/{e.slug}",
                      "detail": " · ".join(filter(None, [e.get_type_display(), e.lieu]))})
    # New documents in the holdings are news too, but a batch upload must not bury the rest:
    # at most two, with their authors.
    docs = (public_docs.filter(statut="PUBLIE", publie_le__isnull=False)
            .exclude(publication__isnull=False).prefetch_related("auteurs__membre")
            .order_by("-publie_le")[:min(n, 2)])
    for d in docs:
        auteurs = ", ".join(str(a) for a in d.auteurs.all()[:3])
        items.append({"type": "document", "date": timezone.localdate(d.publie_le),
                      "titre": d.titre, "rang": "", "url": f"/documents/{d.id}",
                      "detail": " · ".join(filter(None, [d.get_type_display(), auteurs,
                                                         str(d.annee or "")]))})
    sout = (Encadrement.objects.filter(statut=Encadrement.Statut.SOUTENU,
                                       date_soutenance__isnull=False)
            .select_related("etudiant").order_by("-date_soutenance")[:n])
    for s in sout:
        items.append({"type": "soutenance", "date": s.date_soutenance,
                      "titre": s.titre or s.sujet, "rang": "",
                      "url": f"/chercheurs/{s.etudiant.slug}",
                      "detail": f"{s.get_type_display()} · {s.etudiant.nom_complet}"})
    items.sort(key=lambda i: i["date"], reverse=True)
    return items[:limit]


class DirecteurView(APIView):
    """Director's page (§3.2): the member flagged `est_directeur`."""

    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=MembreDetailSerializer)
    def get(self, request):
        m = MembreViewSet().get_queryset().filter(est_directeur=True).first()
        if not m:
            return Response({"detail": "Aucun directeur défini."}, status=404)
        return Response(MembreDetailSerializer(m, context={"request": request}).data)
