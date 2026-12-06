from rest_framework import serializers

from .models import User


class MeSerializer(serializers.ModelSerializer):
    membre_slug = serializers.SlugRelatedField(source="membre", slug_field="slug", read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "role", "membre_slug", "totp_active"]
        read_only_fields = fields


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    code = serializers.CharField(required=False, allow_blank=True, max_length=10,
                                 help_text="6-digit code, for accounts with two-step login.")


class TotpCodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=10)


class TotpSetupSerializer(serializers.Serializer):
    secret = serializers.CharField(help_text="Base32 key to type into the authenticator app.")
    uri = serializers.CharField(help_text="otpauth:// link (QR code content).")
    qr = serializers.CharField(help_text="The same link as an SVG QR code (data: URI).")


class TotpEnabledSerializer(serializers.Serializer):
    me = MeSerializer()
    codes_secours = serializers.ListField(
        child=serializers.CharField(), help_text="One-time recovery codes, shown once.")


class PasswordChangeSerializer(serializers.Serializer):
    ancien = serializers.CharField(write_only=True)
    nouveau = serializers.CharField(write_only=True)
