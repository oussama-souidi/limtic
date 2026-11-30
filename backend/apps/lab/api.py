import django_filters
from django.db.models import Count, Prefetch, Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.events.models import Evenement
from apps.publications.models import Publication, WorkflowStatut

from .models import AxeRecherche, Encadrement, Etablissement, Membre
from .serializers import (
    AxeDetailSerializer,
    AxeSerializer,
    EtablissementSerializer,
    MembreDetailSerializer,
    MembreListSerializer,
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
                filter=Q(publications__statut=WorkflowStatut.VALIDE),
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
                "publications": Publication.objects.filter(statut=WorkflowStatut.VALIDE).count(),
                "evenements_a_venir": Evenement.objects.filter(
                    date_debut__gt=timezone.now()
                ).count(),
                "axes": AxeRecherche.objects.filter(actif=True).count(),
            }
        )


class DirecteurView(APIView):
    """Director's page (§3.2): the member flagged `est_directeur`."""

    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=MembreDetailSerializer)
    def get(self, request):
        m = MembreViewSet().get_queryset().filter(est_directeur=True).first()
        if not m:
            return Response({"detail": "Aucun directeur défini."}, status=404)
        return Response(MembreDetailSerializer(m, context={"request": request}).data)
