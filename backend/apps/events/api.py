import django_filters
from django.utils import timezone
from rest_framework import viewsets

from .models import Evenement
from .serializers import EvenementDetailSerializer, EvenementListSerializer


class EvenementFilter(django_filters.FilterSet):
    a_venir = django_filters.BooleanFilter(method="filter_a_venir")

    class Meta:
        model = Evenement
        fields = ["type"]

    def filter_a_venir(self, qs, name, value):
        now = timezone.now()
        return qs.filter(date_debut__gt=now) if value else qs.filter(date_debut__lte=now)


class EvenementViewSet(viewsets.ReadOnlyModelViewSet):
    # Dev B: admin CRUD, photo gallery upload/reorder, speakers.
    lookup_field = "slug"
    queryset = Evenement.objects.prefetch_related("photos", "intervenants")
    filterset_class = EvenementFilter
    search_fields = ["titre", "lieu"]
    ordering_fields = ["date_debut"]

    def get_serializer_class(self):
        return EvenementDetailSerializer if self.action == "retrieve" else EvenementListSerializer
