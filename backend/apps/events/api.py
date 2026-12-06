from datetime import timedelta

import django_filters
from django.db import transaction
from django.db.models import Max
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.core.audit import audit

from .ical import calendar
from .models import Evenement, Photo
from .serializers import (
    EvenementDetailSerializer,
    EvenementFichiersSerializer,
    EvenementListSerializer,
    EvenementWriteSerializer,
    OrdreSerializer,
    PhotoSerializer,
)


class EvenementFilter(django_filters.FilterSet):
    a_venir = django_filters.BooleanFilter(method="filter_a_venir")

    class Meta:
        model = Evenement
        fields = ["type"]

    def filter_a_venir(self, qs, name, value):
        now = timezone.now()
        return qs.filter(date_debut__gt=now) if value else qs.filter(date_debut__lte=now)


class EvenementViewSet(viewsets.ModelViewSet):
    """Public read; admin CRUD, cover/programme upload, photo gallery (§3.8, §4.3.4).
    Writes are admin-only through the default ReadPublicWriteAdmin permission."""

    lookup_field = "slug"
    queryset = Evenement.objects.prefetch_related("photos", "intervenants")
    filterset_class = EvenementFilter
    search_fields = ["titre", "lieu"]
    ordering_fields = ["date_debut"]
    http_method_names = ["get", "post", "patch", "delete"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.action in ("create", "partial_update", "update"):
            return EvenementWriteSerializer
        return EvenementDetailSerializer if self.action == "retrieve" else EvenementListSerializer

    def perform_create(self, serializer):
        audit(self.request.user, "create", serializer.save())

    def perform_update(self, serializer):
        audit(self.request.user, "update", serializer.save())

    def perform_destroy(self, instance):
        audit(self.request.user, "delete", instance)
        instance.delete()

    def _ics(self, events, filename):
        r = self.request
        body = calendar(events, r.build_absolute_uri("/").rstrip("/"), r.get_host().split(":")[0])
        res = HttpResponse(body, content_type="text/calendar; charset=utf-8")
        res["Content-Disposition"] = f'attachment; filename="{filename}"'
        return res

    ICS = extend_schema(responses={(200, "text/calendar"): OpenApiResponse(OpenApiTypes.STR)})

    @ICS
    @action(detail=False, url_path="agenda")
    def agenda(self, request):
        """The agenda as an iCalendar feed: events of the last 90 days and every future one."""
        since = timezone.now() - timedelta(days=90)
        return self._ics(Evenement.objects.filter(date_debut__gte=since).order_by("date_debut"),
                         "limtic-agenda.ics")

    @ICS
    @action(detail=True, url_path="ics")
    def ics(self, request, slug=None):
        """One event, to add it to a personal calendar."""
        return self._ics([self.get_object()], f"{slug}.ics")

    @extend_schema(request={"multipart/form-data": EvenementFichiersSerializer},
                   responses=EvenementDetailSerializer)
    @action(detail=True, methods=["post"])
    def fichiers(self, request, slug=None):
        """Cover image and/or programme PDF (multipart)."""
        ev = self.get_object()
        ser = EvenementFichiersSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        for field, value in ser.validated_data.items():
            setattr(ev, field, value)
        ev.save()
        return Response(EvenementDetailSerializer(ev, context={"request": request}).data)

    @extend_schema(request={"multipart/form-data": PhotoSerializer},
                   responses={201: PhotoSerializer})
    @action(detail=True, methods=["post"])
    def photos(self, request, slug=None):
        """Add one photo to the gallery (call once per file)."""
        ev = self.get_object()
        ser = PhotoSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)
        last = ev.photos.aggregate(m=Max("ordre"))["m"]
        ser.save(evenement=ev, ordre=0 if last is None else last + 1)
        return Response(ser.data, status=status.HTTP_201_CREATED)

    @extend_schema(request=PhotoSerializer, responses=PhotoSerializer)
    @action(detail=True, methods=["patch", "delete"], url_path=r"photos/(?P<photo_id>\d+)")
    def photo(self, request, slug=None, photo_id=None):
        photo = get_object_or_404(Photo, pk=photo_id, evenement=self.get_object())
        if request.method == "DELETE":
            photo.image.delete(save=False)
            photo.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        photo.legende = str(request.data.get("legende", photo.legende))[:255]
        photo.save(update_fields=["legende"])
        return Response(PhotoSerializer(photo, context={"request": request}).data)

    @extend_schema(request=OrdreSerializer, responses=PhotoSerializer(many=True))
    @action(detail=True, methods=["post"], url_path="photos/ordre", pagination_class=None)
    @transaction.atomic
    def ordre(self, request, slug=None):
        """Reorder the gallery: `ids` in the new order."""
        ev = self.get_object()
        ser = OrdreSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        photos = {p.id: p for p in ev.photos.all()}
        for i, pid in enumerate(i for i in ser.validated_data["ids"] if i in photos):
            photos[pid].ordre = i
        Photo.objects.bulk_update(photos.values(), ["ordre"])
        return Response(PhotoSerializer(ev.photos.order_by("ordre"), many=True,
                                        context={"request": request}).data)
