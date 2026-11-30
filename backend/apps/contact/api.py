from django.conf import settings
from django.core.mail import send_mail
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.accounts.permissions import IsAdminRole

from .models import ContactMessage


class ContactMessageSerializer(serializers.ModelSerializer):
    # Honeypot: hidden in the form; humans leave it empty, bots fill it.
    site_web = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = ContactMessage
        fields = ["id", "nom", "email", "sujet", "message", "lu", "recu_le", "site_web"]
        read_only_fields = ["lu", "recu_le"]


class ContactMessageAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ["id", "nom", "email", "sujet", "message", "lu", "recu_le"]
        read_only_fields = ["nom", "email", "sujet", "message", "recu_le"]


class ContactMessageViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                            mixins.UpdateModelMixin, mixins.DestroyModelMixin,
                            viewsets.GenericViewSet):
    """POST is public (throttled + honeypot); reading and marking read is admin-only (§3.9)."""

    queryset = ContactMessage.objects.all()
    filterset_fields = ["lu"]
    http_method_names = ["get", "post", "patch", "delete"]

    def get_permissions(self):
        return [permissions.AllowAny()] if self.action == "create" else [IsAdminRole()]

    def get_throttles(self):
        if self.action == "create":
            self.throttle_scope = "contact"
            return [ScopedRateThrottle()]
        return []

    def get_serializer_class(self):
        return ContactMessageSerializer if self.action == "create" else \
            ContactMessageAdminSerializer

    @extend_schema(responses={201: None})
    def create(self, request, *args, **kwargs):
        ser = ContactMessageSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        if ser.validated_data.pop("site_web", ""):
            return Response(status=status.HTTP_201_CREATED)  # silently drop bots
        msg = ser.save()
        send_mail(
            f"[Contact LIMTIC] {msg.sujet}",
            f"De : {msg.nom} <{msg.email}>\n\n{msg.message}",
            settings.DEFAULT_FROM_EMAIL, [settings.CONTACT_EMAIL], fail_silently=True,
        )
        return Response(status=status.HTTP_201_CREATED)
