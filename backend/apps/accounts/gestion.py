"""Account management and password reset. The super-admin manages every account; an admin
invites and manages researcher and member accounts only (onboarding during a campaign)."""

from django.contrib.auth import password_validation
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.audit import AuditedViewSetMixin, audit
from apps.lab.models import Membre

from .emails import send_invitation, send_password_reset
from .models import User
from .permissions import IsAdminRole

# Roles an ADMIN (not super-admin) may give and manage.
STAFF_MANAGED_ROLES = (User.Role.CHERCHEUR, User.Role.MEMBRE)


class UserAdminSerializer(serializers.ModelSerializer):
    membre = serializers.PrimaryKeyRelatedField(
        queryset=Membre.objects.all(), required=False, allow_null=True
    )
    membre_nom = serializers.StringRelatedField(source="membre", read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "email", "first_name", "last_name", "role", "membre", "membre_nom",
            "is_active", "last_login", "date_joined",
        ]
        read_only_fields = ["last_login", "date_joined"]

    def validate_membre(self, membre):
        if membre and User.objects.filter(membre=membre).exclude(
            pk=getattr(self.instance, "pk", None)
        ).exists():
            raise serializers.ValidationError("Ce membre a déjà un compte.")
        return membre

    def validate_role(self, role):
        user = self.context["request"].user
        if not user.is_super_admin and role not in STAFF_MANAGED_ROLES:
            raise serializers.ValidationError("Seul le super-administrateur attribue ce rôle.")
        return role

    def validate(self, attrs):
        request = self.context["request"]
        own = self.instance and self.instance.pk == request.user.pk
        if own and (attrs.get("is_active") is False
                    or attrs.get("role", "SUPER_ADMIN") != "SUPER_ADMIN"):
            raise serializers.ValidationError("Vous ne pouvez pas retirer vos propres droits.")
        return attrs

    def create(self, validated):
        user = User(**validated)
        user.set_unusable_password()
        user.save()
        return user


class UserAdminViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    """Accounts (§4.2). New accounts get an invitation e-mail. Admins see and manage only
    researcher and member accounts; only the super-admin deletes accounts."""

    permission_classes = [IsAdminRole]
    serializer_class = UserAdminSerializer

    def get_queryset(self):
        qs = User.objects.select_related("membre").order_by("email")
        if not self.request.user.is_super_admin:
            qs = qs.filter(role__in=STAFF_MANAGED_ROLES)
        return qs
    filterset_fields = ["role", "is_active"]
    search_fields = ["email", "first_name", "last_name"]

    def perform_create(self, serializer):
        super().perform_create(serializer)
        send_invitation(serializer.instance)

    def perform_destroy(self, instance):
        if not self.request.user.is_super_admin:
            raise PermissionDenied("Seul le super-administrateur supprime un compte.")
        if instance.pk == self.request.user.pk:
            raise serializers.ValidationError("Vous ne pouvez pas supprimer votre propre compte.")
        super().perform_destroy(instance)

    @extend_schema(request=None, responses={204: None})
    @action(detail=True, methods=["post"])
    def renvoyer_invitation(self, request, pk=None):
        user = self.get_object()
        send_invitation(user)
        audit(request.user, "invite", user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(request=PasswordResetRequestSerializer, responses={204: None})
    def post(self, request):
        s = PasswordResetRequestSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=s.validated_data["email"], is_active=True).first()
        if user:
            send_password_reset(user)
        # Same answer whether the account exists or not (no user enumeration).
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True)


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(request=PasswordResetConfirmSerializer, responses={204: None})
    def post(self, request):
        s = PasswordResetConfirmSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        invalid = Response({"detail": "Lien invalide ou expiré."}, status=400)
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(s.validated_data["uid"])))
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            return invalid
        if not default_token_generator.check_token(user, s.validated_data["token"]):
            return invalid
        try:
            password_validation.validate_password(s.validated_data["password"], user)
        except Exception as e:  # noqa: BLE001 — Django ValidationError → field error
            return Response({"password": list(getattr(e, "messages", [str(e)]))}, status=400)
        user.set_password(s.validated_data["password"])
        user.save(update_fields=["password"])
        audit(user, "password_reset", user)
        return Response(status=status.HTTP_204_NO_CONTENT)
