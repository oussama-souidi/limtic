from django.db import transaction
from rest_framework import serializers

from .models import Evenement, Intervenant, Photo
from .sanitize import clean_html

MAX_IMAGE_SIZE = 5 * 1024 * 1024


class PhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Photo
        fields = ["id", "image", "legende", "ordre"]
        read_only_fields = ["ordre"]

    def validate_image(self, img):
        if img.size > MAX_IMAGE_SIZE:
            raise serializers.ValidationError("Image trop volumineuse (5 Mo maximum).")
        return img


class IntervenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Intervenant
        fields = ["id", "nom", "affiliation", "titre_intervention"]


class EvenementListSerializer(serializers.ModelSerializer):
    statut = serializers.CharField(read_only=True)
    type_label = serializers.CharField(source="get_type_display", read_only=True)

    class Meta:
        model = Evenement
        fields = [
            "id", "slug", "titre", "type", "type_label", "date_debut", "date_fin", "lieu",
            "image", "statut",
        ]


class EvenementDetailSerializer(EvenementListSerializer):
    photos = PhotoSerializer(many=True, read_only=True)
    intervenants = IntervenantSerializer(many=True, read_only=True)

    class Meta(EvenementListSerializer.Meta):
        fields = EvenementListSerializer.Meta.fields + [
            "description", "programme", "programme_pdf", "organise_par_labo", "organisateurs",
            "photos", "intervenants",
        ]


class EvenementWriteSerializer(serializers.ModelSerializer):
    """Admin create/update (JSON). Images and the programme PDF go through `fichiers`."""

    intervenants = IntervenantSerializer(many=True, required=False)

    class Meta:
        model = Evenement
        fields = [
            "id", "slug", "titre", "type", "date_debut", "date_fin", "lieu", "description",
            "programme", "organise_par_labo", "organisateurs", "intervenants",
        ]
        read_only_fields = ["id", "slug"]

    def validate_description(self, v):
        return clean_html(v)

    def validate_programme(self, v):
        return clean_html(v)

    def validate(self, attrs):
        debut = attrs.get("date_debut", getattr(self.instance, "date_debut", None))
        fin = attrs.get("date_fin", getattr(self.instance, "date_fin", None))
        if debut and fin and fin < debut:
            raise serializers.ValidationError({"date_fin": "La fin précède le début."})
        return attrs

    @transaction.atomic
    def create(self, data):
        intervenants = data.pop("intervenants", [])
        ev = Evenement.objects.create(**data)
        Intervenant.objects.bulk_create(Intervenant(evenement=ev, **i) for i in intervenants)
        return ev

    @transaction.atomic
    def update(self, ev, data):
        intervenants = data.pop("intervenants", None)
        ev = super().update(ev, data)
        if intervenants is not None:
            ev.intervenants.all().delete()
            Intervenant.objects.bulk_create(Intervenant(evenement=ev, **i) for i in intervenants)
        return ev


class EvenementFichiersSerializer(serializers.Serializer):
    image = serializers.ImageField(required=False)
    programme_pdf = serializers.FileField(required=False)

    def validate_image(self, img):
        if img.size > MAX_IMAGE_SIZE:
            raise serializers.ValidationError("Image trop volumineuse (5 Mo maximum).")
        return img

    def validate_programme_pdf(self, f):
        head = f.read(5)
        f.seek(0)
        if head != b"%PDF-":
            raise serializers.ValidationError("Le programme doit être un PDF.")
        return f


class OrdreSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField())
