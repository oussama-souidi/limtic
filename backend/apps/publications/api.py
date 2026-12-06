import django_filters
from django.db.models import Prefetch
from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action

from .export import to_bibtex, to_csv
from .models import PUBLIC_STATUTS, Publication, PublicationAuteur, Venue
from .serializers import PublicationDetailSerializer, PublicationListSerializer, VenueSerializer


class PublicationFilter(django_filters.FilterSet):
    axe = django_filters.CharFilter(field_name="axes__slug")
    auteur = django_filters.CharFilter(field_name="auteurs__membre__slug")
    annee_min = django_filters.NumberFilter(field_name="annee", lookup_expr="gte")
    annee_max = django_filters.NumberFilter(field_name="annee", lookup_expr="lte")
    id = django_filters.NumberFilter(field_name="id")  # one-record export (BibTeX of a page)

    class Meta:
        model = Publication
        fields = ["type", "annee", "classement", "featured"]


class PublicationViewSet(viewsets.ReadOnlyModelViewSet):
    # Writes and moderation live in apps/publications/gestion.py (/api/gestion/publications/).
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
            qs = qs.filter(statut__in=PUBLIC_STATUTS)
        return qs.distinct()

    def get_serializer_class(self):
        if self.action == "retrieve":
            return PublicationDetailSerializer
        return PublicationListSerializer

    def _export(self, body, content_type, filename):
        pubs = self.filter_queryset(self.get_queryset())[:5000]
        resp = HttpResponse(body(pubs), content_type=content_type)
        resp["Content-Disposition"] = f'attachment; filename="{filename}"'
        return resp

    @extend_schema(responses={(200, "application/x-bibtex"): str})
    @action(detail=False, methods=["get"], url_path="export/bibtex")
    def export_bib(self, request):
        return self._export(to_bibtex, "application/x-bibtex; charset=utf-8", "publications.bib")

    @extend_schema(responses={(200, "text/csv"): str})
    @action(detail=False, methods=["get"], url_path="export/csv")
    def export_csv(self, request):
        return self._export(to_csv, "text/csv; charset=utf-8", "publications.csv")


class VenueViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Venue.objects.all()
    serializer_class = VenueSerializer
    search_fields = ["nom", "acronyme"]
