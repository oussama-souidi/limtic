import re

import django_filters
from drf_spectacular.utils import extend_schema
from rest_framework import parsers, permissions, serializers, viewsets
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsSuperAdmin

from .audit import audit
from .models import AuditLog, SiteSettings


class SiteSettingsSerializer(serializers.ModelSerializer):
    """Public site settings. Server details (SMTP) stay in the admin serializer below."""

    class Meta:
        model = SiteSettings
        exclude = ["id"]
        read_only_fields = ["modifie_le"]

    def validate_couleur_primaire(self, v):
        if v and not re.fullmatch(r"#[0-9a-fA-F]{6}", v):
            raise serializers.ValidationError("Format attendu : #RRGGBB.")
        return v


class SiteSettingsAdminSerializer(SiteSettingsSerializer):
    smtp_host = serializers.SerializerMethodField()

    def get_smtp_host(self, obj) -> str:
        from django.conf import settings

        opts = settings.MAILERS["default"].get("OPTIONS", {})
        return f"{opts.get('host', '')}:{opts.get('port', '')}"


class PublicSettingsView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=SiteSettingsSerializer)
    def get(self, request):
        return Response(SiteSettingsSerializer(SiteSettings.load(),
                                               context={"request": request}).data)


class SettingsAdminView(RetrieveUpdateAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = SiteSettingsAdminSerializer
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    http_method_names = ["get", "patch"]

    def get_object(self):
        return SiteSettings.load()

    def perform_update(self, serializer):
        serializer.save()
        audit(self.request.user, "update", serializer.instance,
              diff={"champs": sorted(serializer.validated_data)})


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True, default=None)
    label = serializers.CharField(source="display_label", read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "created_at", "user_email", "action", "entity", "entity_id", "label",
                  "diff"]


class AuditFilter(django_filters.FilterSet):
    depuis = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    jusqu = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")
    masquer_lectures = django_filters.BooleanFilter(method="filter_lectures")

    class Meta:
        model = AuditLog
        fields = ["action", "entity", "user"]

    def filter_lectures(self, qs, name, value):
        """Hide sign-ins and downloads, which outnumber the changes."""
        from .dashboard import QUIET_ACTIONS

        return qs.exclude(action__in=QUIET_ACTIONS) if value else qs


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsSuperAdmin]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.select_related("user")
    filterset_class = AuditFilter
    search_fields = ["label", "entity", "user__email"]
