from rest_framework import serializers

from apps.lab.serializers import AxeLiteSerializer, MembreLiteSerializer

from .models import Publication, PublicationAuteur, Venue


class VenueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Venue
        fields = [
            "id", "type", "nom", "acronyme", "issn", "facteur_impact", "quartile", "snip",
            "classement_core",
        ]


class AuteurSerializer(serializers.ModelSerializer):
    membre = MembreLiteSerializer(read_only=True)

    class Meta:
        model = PublicationAuteur
        fields = ["ordre", "membre", "nom_externe"]


class PublicationListSerializer(serializers.ModelSerializer):
    auteurs = AuteurSerializer(many=True, read_only=True)
    venue = VenueSerializer(read_only=True)
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    axes = AxeLiteSerializer(many=True, read_only=True)

    class Meta:
        model = Publication
        fields = [
            "id", "type", "type_label", "titre", "annee", "venue", "auteurs", "doi", "url",
            "classement", "source_classement", "citations", "featured", "axes",
        ]


class PublicationDetailSerializer(PublicationListSerializer):
    mots_cles = serializers.SlugRelatedField(many=True, read_only=True, slug_field="libelle")
    document = serializers.SerializerMethodField(
        help_text="Public full-text document of this publication, if any.")

    def get_document(self, obj) -> int | None:
        from django.contrib.auth.models import AnonymousUser

        from apps.documents.access import visible_documents

        return (visible_documents(AnonymousUser()).filter(publication=obj, statut="PUBLIE")
                .values_list("id", flat=True).first())

    class Meta(PublicationListSerializer.Meta):
        fields = PublicationListSerializer.Meta.fields + [
            "resume", "volume", "numero", "pages", "lieu", "editeur", "titre_ouvrage", "isbn",
            "numero_rapport", "institution", "indexation", "mots_cles", "document",
        ]
