from rest_framework import serializers

from .models import User


class MeSerializer(serializers.ModelSerializer):
    membre_slug = serializers.SlugRelatedField(source="membre", slug_field="slug", read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "role", "membre_slug"]
        read_only_fields = fields


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
