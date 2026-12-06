from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import AxeRecherche, Encadrement, Etablissement, Membre


class EtablissementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Etablissement
        fields = ["id", "nom", "universite", "ville"]


class AxeLiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = AxeRecherche
        fields = ["id", "slug", "intitule"]


class MembreLiteSerializer(serializers.ModelSerializer):
    grade_label = serializers.CharField(source="get_grade_display", read_only=True)

    class Meta:
        model = Membre
        fields = ["id", "slug", "nom", "prenom", "grade", "grade_label", "categorie", "photo"]


class MembreListSerializer(MembreLiteSerializer):
    axes = AxeLiteSerializer(many=True, read_only=True)
    categorie_label = serializers.CharField(source="get_categorie_display", read_only=True)

    class Meta(MembreLiteSerializer.Meta):
        fields = MembreLiteSerializer.Meta.fields + [
            "categorie_label", "specialite", "statut", "est_directeur", "axes",
        ]


class EncadrementSerializer(serializers.ModelSerializer):
    etudiant = MembreLiteSerializer(read_only=True)
    encadrants = MembreLiteSerializer(many=True, read_only=True)

    class Meta:
        model = Encadrement
        fields = [
            "id", "type", "sujet", "titre", "etudiant", "encadrants", "annee_premiere_inscription",
            "promotion", "statut", "date_soutenance", "mention",
        ]


class CoauteurSerializer(serializers.Serializer):
    membre = MembreLiteSerializer()
    nombre = serializers.IntegerField(help_text="Validated publications written together.")


class MembreDetailSerializer(MembreListSerializer):
    """Public profile. Never includes CIN."""

    COAUTEURS = 10
    etablissement = EtablissementSerializer(read_only=True)
    coauteurs = serializers.SerializerMethodField()
    encadrements = EncadrementSerializer(many=True, read_only=True)
    inscriptions = EncadrementSerializer(many=True, read_only=True)

    class Meta(MembreListSerializer.Meta):
        fields = MembreListSerializer.Meta.fields + [
            "email", "telephone", "bureau", "biographie", "mot_du_directeur", "orcid",
            "google_scholar_url", "researchgate_url", "linkedin_url", "etablissement",
            "encadrements", "inscriptions", "coauteurs",
        ]

    @extend_schema_field(CoauteurSerializer(many=True))
    def get_coauteurs(self, obj):
        """Lab members who co-signed validated publications with this one, most frequent first."""
        from django.db.models import Count

        from apps.publications.models import PUBLIC_STATUTS, PublicationAuteur

        pubs = PublicationAuteur.objects.filter(
            membre=obj, publication__statut__in=PUBLIC_STATUTS).values("publication_id")
        rows = (PublicationAuteur.objects.filter(publication_id__in=pubs, membre__isnull=False)
                .exclude(membre=obj).values("membre").annotate(n=Count("publication", distinct=True))
                .order_by("-n", "membre")[:self.COAUTEURS])
        membres = Membre.objects.in_bulk([r["membre"] for r in rows])
        return CoauteurSerializer([{"membre": membres[r["membre"]], "nombre": r["n"]}
                                   for r in rows], many=True).data


class AxeSerializer(serializers.ModelSerializer):
    responsables = MembreLiteSerializer(many=True, read_only=True)
    nb_membres = serializers.IntegerField(read_only=True)
    nb_publications = serializers.IntegerField(read_only=True)

    class Meta:
        model = AxeRecherche
        fields = [
            "id", "slug", "intitule", "description", "responsables", "actif",
            "nb_membres", "nb_publications",
        ]


class AxeDetailSerializer(AxeSerializer):
    membres = MembreLiteSerializer(many=True, read_only=True)

    class Meta(AxeSerializer.Meta):
        fields = AxeSerializer.Meta.fields + ["membres"]


class StatsSerializer(serializers.Serializer):
    chercheurs = serializers.IntegerField()
    doctorants = serializers.IntegerField()
    masteriens = serializers.IntegerField()
    publications = serializers.IntegerField()
    evenements_a_venir = serializers.IntegerField()
    axes = serializers.IntegerField()
    projets_en_cours = serializers.IntegerField()


class Compte(serializers.Serializer):
    cle = serializers.CharField()
    libelle = serializers.CharField()
    nombre = serializers.IntegerField()


class StatistiquesSerializer(serializers.Serializer):
    """Public statistics page: validated publications and defended theses only."""

    publications_par_annee = Compte(many=True)
    publications_par_type = Compte(many=True)
    publications_par_classement = Compte(many=True)
    publications_par_axe = Compte(many=True)
    soutenances_par_annee = Compte(many=True)


class ActualiteSerializer(serializers.Serializer):
    """One item of the home news feed (§3.1): a record from one of four sources."""

    type = serializers.ChoiceField(choices=["publication", "evenement", "document", "soutenance"])
    date = serializers.DateField()
    titre = serializers.CharField()
    detail = serializers.CharField(allow_blank=True)
    rang = serializers.CharField(allow_blank=True)
    url = serializers.CharField()
