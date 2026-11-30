import django_filters
from django.db.models import Prefetch
from rest_framework import viewsets

from .models import Publication, PublicationAuteur, Venue, WorkflowStatut
from .serializers import PublicationDetailSerializer, PublicationListSerializer, VenueSerializer


class PublicationFilter(django_filters.FilterSet):
    axe = django_filters.CharFilter(field_name="axes__slug")
    auteur = django_filters.CharFilter(field_name="auteurs__membre__slug")
    annee_min = django_filters.NumberFilter(field_name="annee", lookup_expr="gte")
    annee_max = django_filters.NumberFilter(field_name="annee", lookup_expr="lte")

    class Meta:
        model = Publication
        fields = ["type", "annee", "classement", "featured"]


class PublicationViewSet(viewsets.ReadOnlyModelViewSet):
    # Dev A: add write serializers (nested ordered authors), workflow actions
    # (submit / validate / reject), BibTeX + CSV export actions.
    filterset_class = PublicationFilter
    search_fields = ["titre", "auteurs__nom_externe", "auteurs__membre__nom", "mots_cles__libelle"]
    ordering_fields = ["annee", "titre", "citations"]

    def get_queryset(self):
        qs = Publication.objects.select_related("venue").prefetch_related(
            Prefetch("auteurs", PublicationAuteur.objects.select_related("membre")),
            "axes",
            "mots_cles",
        )
        user = self.request.user
        if not (user.is_authenticated and user.is_admin):
            qs = qs.filter(statut=WorkflowStatut.VALIDE)
        return qs.distinct()

    def get_serializer_class(self):
        if self.action == "retrieve":
            return PublicationDetailSerializer
        return PublicationListSerializer


class VenueViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Venue.objects.all()
    serializer_class = VenueSerializer
    search_fields = ["nom", "acronyme"]
