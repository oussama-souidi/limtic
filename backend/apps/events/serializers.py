from rest_framework import serializers

from .models import Evenement, Intervenant, Photo


class PhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Photo
        fields = ["id", "image", "legende", "ordre"]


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
