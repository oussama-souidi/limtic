from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.audit import audit

from . import totp
from .serializers import LoginSerializer, MeSerializer, TotpCodeSerializer, TotpSetupSerializer


class CsrfView(APIView):
    """Sets the csrftoken cookie; the frontend sends it back in X-CSRFToken."""

    permission_classes = [permissions.AllowAny]

    @extend_schema(responses={204: None})
    def get(self, request):
        get_token(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(request=LoginSerializer, responses=MeSerializer)
    def post(self, request):
        data = LoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        v = data.validated_data
        user = authenticate(request, email=v["email"], password=v["password"])
        if user is None:
            return Response(
                {"detail": "Identifiants invalides."}, status=status.HTTP_400_BAD_REQUEST
            )
        if user.totp_active:
            # Second step: the password was right; the session starts only with a valid code.
            if not v.get("code"):
                return Response({"otp_requis": True, "detail": "Code de vérification requis."},
                                status=status.HTTP_400_BAD_REQUEST)
            if not user.check_totp(v["code"]):
                return Response({"otp_requis": True, "code": "Code invalide ou expiré."},
                                status=status.HTTP_400_BAD_REQUEST)
        login(request, user)
        audit(user, "login", user)
        return Response(MeSerializer(user).data)


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=MeSerializer)
    def get(self, request):
        return Response(MeSerializer(request.user).data)


class _TotpBase(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def _code(self, request):
        ser = TotpCodeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        return ser.validated_data["code"]


class TotpSetupView(_TotpBase):
    """Step 1: a new secret, stored but not active until a code proves the app has it."""

    @extend_schema(request=None, responses=TotpSetupSerializer)
    def post(self, request):
        user = request.user
        if user.totp_active:
            return Response({"detail": "Désactivez d'abord la double authentification."},
                            status=status.HTTP_400_BAD_REQUEST)
        secret = totp.new_secret()
        user.set_totp_secret(secret)
        user.totp_dernier_pas = None
        user.save(update_fields=["totp_secret_chiffre", "totp_dernier_pas"])
        return Response({"secret": secret, "uri": totp.provisioning_uri(secret, user.email)})


class TotpEnableView(_TotpBase):
    @extend_schema(request=TotpCodeSerializer, responses=MeSerializer)
    def post(self, request):
        user = request.user
        if user.totp_active or not user.totp_secret_chiffre:
            return Response({"detail": "Lancez d'abord la configuration."},
                            status=status.HTTP_400_BAD_REQUEST)
        if not user.check_totp(self._code(request)):
            return Response({"code": "Code invalide ou expiré."}, status=status.HTTP_400_BAD_REQUEST)
        user.totp_active = True
        user.save(update_fields=["totp_active"])
        audit(user, "2fa_on", user)
        return Response(MeSerializer(user).data)


class TotpDisableView(_TotpBase):
    """Needs a current code. Lost phone: `manage.py desactiver_2fa <email>` on the server."""

    @extend_schema(request=TotpCodeSerializer, responses=MeSerializer)
    def post(self, request):
        user = request.user
        if not user.totp_active:
            return Response(MeSerializer(user).data)
        if not user.check_totp(self._code(request)):
            return Response({"code": "Code invalide ou expiré."}, status=status.HTTP_400_BAD_REQUEST)
        user.totp_active = False
        user.set_totp_secret("")
        user.save(update_fields=["totp_active", "totp_secret_chiffre"])
        audit(user, "2fa_off", user)
        return Response(MeSerializer(user).data)
