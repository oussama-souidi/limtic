import re

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.lab.models import AxeRecherche, Encadrement, Membre
from apps.lab.serializers import MembreLiteSerializer
from apps.publications.models import MotCle, Publication

from .access import can_download
from .extraction import fold
from .models import (
    Document,
    DocumentAuteur,
    DocumentAxe,
    DocumentFichier,
    DocumentMotCle,
    TraitementJob,
    Visibilite,
)


class MembreRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Membre
        fields = ["id", "slug", "nom", "prenom"]


class DocumentAuteurSerializer(serializers.ModelSerializer):
    membre = MembreRefSerializer(read_only=True)
    nom_affiche = serializers.CharField(read_only=True)

    class Meta:
        model = DocumentAuteur
        fields = ["ordre", "role", "membre", "nom_externe", "nom_affiche"]


class AxeRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = AxeRecherche
        fields = ["id", "slug", "intitule"]


class DocumentAxeSerializer(serializers.ModelSerializer):
    axe = AxeRefSerializer(read_only=True)

    class Meta:
        model = DocumentAxe
        fields = ["axe", "score", "valide"]


class MotCleDocSerializer(serializers.ModelSerializer):
    libelle = serializers.CharField(source="mot_cle.libelle", read_only=True)

    class Meta:
        model = DocumentMotCle
        fields = ["libelle", "origine"]


class DocumentListSerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    statut_label = serializers.CharField(source="get_statut_display", read_only=True)
    auteurs = DocumentAuteurSerializer(many=True, read_only=True)
    axes = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id", "titre", "type", "type_label", "annee", "langue", "visibilite", "statut",
            "statut_label", "auteurs", "axes", "cree_le", "publie_le",
        ]

    @extend_schema_field(AxeRefSerializer(many=True))
    def get_axes(self, obj):
        return AxeRefSerializer([a.axe for a in obj.axes.all() if a.valide], many=True).data


class PublicationRefSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    titre = serializers.CharField()
    annee = serializers.IntegerField()
    venue = serializers.CharField(allow_null=True)
    classement = serializers.CharField()
    source_classement = serializers.CharField()


class DocumentDetailSerializer(DocumentListSerializer):
    mots_cles = MotCleDocSerializer(many=True, read_only=True)
    publication = serializers.SerializerMethodField()
    encadrement = serializers.SerializerMethodField()
    telechargeable = serializers.SerializerMethodField()
    origine_resume_label = serializers.CharField(source="get_origine_resume_display",
                                                 read_only=True)

    class Meta(DocumentListSerializer.Meta):
        fields = DocumentListSerializer.Meta.fields + [
            "doi", "resume_auteur_fr", "resume_auteur_en", "resume_auto", "origine_resume",
            "origine_resume_label", "nb_pages", "mots_cles", "publication", "encadrement",
            "telechargeable",
        ]

    @extend_schema_field(PublicationRefSerializer(allow_null=True))
    def get_publication(self, obj):
        p = obj.publication
        if p is None or p.statut != "VALIDE":
            return None
        return {"id": p.id, "titre": p.titre, "annee": p.annee,
                "venue": str(p.venue) if p.venue_id else None,
                "classement": p.classement, "source_classement": p.source_classement}

    @extend_schema_field(serializers.DictField(allow_null=True))
    def get_encadrement(self, obj):
        e = obj.encadrement
        if e is None:
            return None
        return {"id": e.id, "type": e.type, "sujet": e.sujet, "etudiant": str(e.etudiant)}

    def get_telechargeable(self, obj) -> bool:
        return can_download(self.context["request"].user, obj)


class JobSerializer(serializers.ModelSerializer):
    etape_label = serializers.CharField(source="get_etape_display", read_only=True)

    class Meta:
        model = TraitementJob
        fields = ["id", "etape", "etape_label", "statut", "tentative", "message", "debut", "fin"]


class FichierSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentFichier
        fields = ["id", "version", "nom_original", "taille_octets", "sha256", "est_courant",
                  "televerse_le"]


class DocumentAuteurWriteSerializer(serializers.Serializer):
    membre = serializers.PrimaryKeyRelatedField(queryset=Membre.objects.all(), allow_null=True,
                                                required=False)
    nom_externe = serializers.CharField(required=False, allow_blank=True, max_length=255)
    role = serializers.ChoiceField(choices=DocumentAuteur.Role.choices, default="AUTEUR")


class AxeWriteSerializer(serializers.Serializer):
    axe = serializers.PrimaryKeyRelatedField(queryset=AxeRecherche.objects.all())
    valide = serializers.BooleanField(default=True)


class DoublonSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    titre = serializers.CharField()
    motif = serializers.CharField()


def _norm_title(t: str) -> str:
    return re.sub(r"\W+", " ", fold(t)).strip()


class DocumentEditSerializer(DocumentDetailSerializer):
    """Back-office: verification screen (§25.7). Writable metadata, visibility and links."""

    jobs = JobSerializer(many=True, read_only=True)
    fichiers = FichierSerializer(many=True, read_only=True)
    cree_par = serializers.EmailField(source="cree_par.email", read_only=True, allow_null=True)
    doublons = serializers.SerializerMethodField()
    auteurs_saisis = DocumentAuteurWriteSerializer(many=True, write_only=True, required=False)
    axes_saisis = AxeWriteSerializer(many=True, write_only=True, required=False)
    mots_cles_saisis = serializers.ListField(
        child=serializers.CharField(max_length=120), write_only=True, required=False
    )
    axes_tous = DocumentAxeSerializer(source="axes", many=True, read_only=True)
    publication_id = serializers.PrimaryKeyRelatedField(
        source="publication", queryset=Publication.objects.all(), allow_null=True, required=False,
    )
    encadrement_id = serializers.PrimaryKeyRelatedField(
        source="encadrement", queryset=Encadrement.objects.all(), allow_null=True, required=False,
    )

    class Meta(DocumentDetailSerializer.Meta):
        fields = DocumentDetailSerializer.Meta.fields + [
            "statut", "message_erreur", "confiance", "visibilite_apres_embargo",
            "date_fin_embargo", "attestation_droits", "attestation_le", "version_pipeline",
            "cree_par", "jobs", "fichiers", "doublons", "auteurs_saisis", "axes_saisis",
            "mots_cles_saisis", "axes_tous", "publication_id", "encadrement_id",
        ]
        read_only_fields = [
            "statut", "message_erreur", "confiance", "attestation_le", "version_pipeline",
            "nb_pages", "publie_le", "cree_le",
        ]

    @extend_schema_field(DoublonSerializer(many=True))
    def get_doublons(self, obj):
        """Possible duplicates by file hash, DOI, normalised title (§25.1) or content, among
        the documents the reviewer may see: never the title of someone else's private file."""
        from .access import visible_documents

        request = self.context.get("request")
        if not request:
            return []
        visible = visible_documents(request.user).exclude(pk=obj.pk)
        out = {}
        hashes = obj.fichiers.values_list("sha256", flat=True)
        for d in visible.filter(fichiers__sha256__in=list(hashes)).distinct():
            out[d.id] = {"id": d.id, "titre": str(d), "motif": "fichier"}
        if obj.doi:
            for d in visible.filter(doi__iexact=obj.doi):
                out.setdefault(d.id, {"id": d.id, "titre": str(d), "motif": "doi"})
        if obj.titre:
            norm = _norm_title(obj.titre)
            first = obj.titre.split()[0]
            for d in visible.filter(titre__istartswith=first):
                if _norm_title(d.titre) == norm:
                    out.setdefault(d.id, {"id": d.id, "titre": str(d), "motif": "titre"})
        for d in self._near_duplicates(obj):
            out.setdefault(d.id, {"id": d.id, "titre": str(d), "motif": "contenu"})
        return list(out.values())

    def _near_duplicates(self, obj):
        """Documents whose title + abstract vector is almost the same, among those the
        reviewer may see: a chercheur never learns the title of someone else's private file."""
        from django.conf import settings
        from django.db import connection

        from .access import visible_documents

        request = self.context["request"]
        scope_sql, scope_args = visible_documents(request.user).values("id").query.sql_with_params()
        with connection.cursor() as cur:
            cur.execute(
                "SELECT d.id FROM documents_document d, documents_document src "
                "WHERE src.id = %s AND src.embedding IS NOT NULL AND d.embedding IS NOT NULL "
                f"AND d.id <> src.id AND d.id IN ({scope_sql}) "
                "AND 1 - (d.embedding <=> src.embedding) >= %s "
                "ORDER BY d.embedding <=> src.embedding LIMIT 5",
                [obj.pk, *scope_args, settings.DUPLICATE_MIN_SIM])
            ids = [r[0] for r in cur.fetchall()]
        return Document.objects.filter(id__in=ids)

    def validate(self, attrs):
        inst = self.instance
        vis = attrs.get("visibilite", inst.visibilite if inst else Visibilite.PRIVE)
        attest = attrs.get("attestation_droits", inst.attestation_droits if inst else False)
        if vis == Visibilite.PUBLIC and not attest:
            raise serializers.ValidationError({
                "visibilite": "La diffusion publique du PDF exige l'attestation de droits."
            })
        after = attrs.get("visibilite_apres_embargo")
        if after == Visibilite.PUBLIC and not attest:
            raise serializers.ValidationError({
                "visibilite_apres_embargo": "Le niveau Public exige l'attestation de droits."
            })
        return attrs

    @transaction.atomic
    def update(self, instance, data):
        auteurs = data.pop("auteurs_saisis", None)
        axes = data.pop("axes_saisis", None)
        mots = data.pop("mots_cles_saisis", None)
        if data.get("attestation_droits") and not instance.attestation_droits:
            instance.attestation_le = timezone.now()
        if data.get("resume_auteur_fr") or data.get("resume_auteur_en"):
            data.setdefault("origine_resume", Document.OrigineResume.AUTEUR)
        instance = super().update(instance, data)
        if auteurs is not None:
            instance.auteurs.all().delete()
            DocumentAuteur.objects.bulk_create(
                DocumentAuteur(document=instance, ordre=i, membre=a.get("membre"),
                               nom_externe="" if a.get("membre") else a.get("nom_externe", ""),
                               role=a.get("role", DocumentAuteur.Role.AUTEUR))
                for i, a in enumerate(auteurs) if a.get("membre") or a.get("nom_externe")
            )
        if axes is not None:
            keep = {a["axe"].id: a.get("valide", True) for a in axes}
            instance.axes.exclude(axe_id__in=keep).delete()
            for axe_id, valide in keep.items():
                DocumentAxe.objects.update_or_create(
                    document=instance, axe_id=axe_id, defaults={"valide": valide}
                )
        if mots is not None:
            wanted = {m.strip().lower(): m.strip() for m in mots if m.strip()}
            for dm in instance.mots_cles.select_related("mot_cle"):
                if dm.mot_cle.libelle.lower() not in wanted:
                    dm.delete()
            for libelle in wanted.values():
                mot = MotCle.objects.filter(libelle__iexact=libelle).first() \
                    or MotCle.objects.create(libelle=libelle)
                DocumentMotCle.objects.get_or_create(
                    document=instance, mot_cle=mot,
                    defaults={"origine": DocumentMotCle.Origine.MANUEL},
                )
        instance.refresh_search_fields()
        return instance


class UploadSerializer(serializers.Serializer):
    fichiers = serializers.ListField(child=serializers.FileField(), min_length=1)
    type = serializers.ChoiceField(choices=Document.Type.choices, default=Document.Type.ARTICLE)


class UploadResultSerializer(serializers.Serializer):
    documents = DocumentListSerializer(many=True)
    avertissements = serializers.ListField(child=serializers.CharField())
    erreurs = serializers.ListField(child=serializers.CharField())


class FileLinkSerializer(serializers.Serializer):
    url = serializers.CharField()


# --- search -----------------------------------------------------------------------------------

class ExtraitSerializer(serializers.Serializer):
    texte = serializers.CharField(help_text="HTML-escaped, with <mark> highlights.")
    page = serializers.IntegerField(allow_null=True)
    source = serializers.ChoiceField(choices=["texte", "resume", "passage"],
                                     help_text="passage: closest passage by meaning (semantic).")


class PourquoiSerializer(serializers.Serializer):
    """"Pourquoi ce résultat ?" (§26.5): where the score comes from."""

    termes = serializers.ListField(child=serializers.CharField(),
                                   help_text="Query words found in the title or excerpt.")
    rang_lexical = serializers.IntegerField(allow_null=True)
    rang_semantique = serializers.IntegerField(allow_null=True)
    similarite = serializers.FloatField(allow_null=True, help_text="Cosine, 0–1.")
    part_lexicale = serializers.FloatField(help_text="Share of the fused score, 0–1.")
    part_semantique = serializers.FloatField()


class SearchHitSerializer(serializers.Serializer):
    document = DocumentListSerializer()
    score = serializers.FloatField()
    titre_html = serializers.CharField()
    extrait = ExtraitSerializer(allow_null=True)
    apparente = serializers.BooleanField(
        help_text="Hybrid: found by meaning only, below the bar for word matches; listed after them.")
    pourquoi = PourquoiSerializer()


class FacetValueSerializer(serializers.Serializer):
    valeur = serializers.CharField()
    libelle = serializers.CharField()
    nombre = serializers.IntegerField()


class FacetsSerializer(serializers.Serializer):
    type = FacetValueSerializer(many=True)
    annee = FacetValueSerializer(many=True)
    langue = FacetValueSerializer(many=True)
    axe = FacetValueSerializer(many=True)
    auteur = FacetValueSerializer(many=True)
    classement = FacetValueSerializer(many=True)


class SearchResponseSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    page_size = serializers.IntegerField()
    duree_ms = serializers.IntegerField()
    fuzzy = serializers.BooleanField()
    relaxed = serializers.BooleanField(help_text="No document had every term: OR fallback.")
    mode = serializers.ChoiceField(choices=["lexical", "semantic", "hybrid"],
                                   help_text="Mode actually used.")
    suggestion = serializers.CharField(allow_blank=True)
    facettes = FacetsSerializer()
    results = SearchHitSerializer(many=True)


class SuggestItemSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=["titre", "mot_cle", "auteur", "theme"])
    libelle = serializers.CharField()
    document_id = serializers.IntegerField(allow_null=True)


class SuggestResponseSerializer(serializers.Serializer):
    suggestions = SuggestItemSerializer(many=True)
    vouliez_vous_dire = serializers.CharField(allow_blank=True)


class DocumentRefSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    titre = serializers.CharField()
    annee = serializers.IntegerField(allow_null=True)


class ThemeAxeSerializer(serializers.Serializer):
    slug = serializers.CharField()
    intitule = serializers.CharField()
    description = serializers.CharField()
    nombre = serializers.IntegerField()
    recents = DocumentRefSerializer(many=True)


class ThemeMotCleSerializer(serializers.Serializer):
    libelle = serializers.CharField()
    nombre = serializers.IntegerField()


class ThemesResponseSerializer(serializers.Serializer):
    axes = ThemeAxeSerializer(many=True)
    mots_cles = ThemeMotCleSerializer(many=True)


class AskTurnSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=500)
    reponse = serializers.CharField(max_length=4000, allow_blank=True)


class AskRequestSerializer(serializers.Serializer):
    question = serializers.CharField(min_length=3, max_length=500, trim_whitespace=True)
    historique = AskTurnSerializer(
        many=True, required=False, max_length=10,
        help_text="Earlier exchanges of this conversation, oldest first (kept in the browser).")


class AskSourceSerializer(serializers.Serializer):
    n = serializers.IntegerField()
    document_id = serializers.IntegerField()
    titre = serializers.CharField()
    page = serializers.IntegerField(allow_null=True)
    similarite = serializers.FloatField()
    extrait = serializers.CharField()


class AskResponseSerializer(serializers.Serializer):
    statut = serializers.ChoiceField(choices=["reponse", "extraits", "refus"])
    reponse = serializers.CharField(allow_blank=True)
    sources = AskSourceSerializer(many=True)
    avertissement = serializers.CharField(allow_blank=True)


class ExpertDocumentSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    titre = serializers.CharField()
    similarite = serializers.FloatField()


class ExpertSerializer(serializers.Serializer):
    membre = MembreLiteSerializer()
    score = serializers.FloatField(help_text="Similarity of the member's closest document, 0–1.")
    nb_documents = serializers.IntegerField()
    documents = ExpertDocumentSerializer(many=True)


class SuggestionAuteurSerializer(serializers.Serializer):
    nom = serializers.CharField()
    membre = serializers.IntegerField(allow_null=True)


class ResumeDemandeSerializer(serializers.Serializer):
    langue = serializers.ChoiceField(choices=["fr", "en"], required=False,
                                     help_text="Omitted: the document's own language.")


class ResumeGenereSerializer(serializers.Serializer):
    texte = serializers.CharField(allow_blank=True)
    source = serializers.ChoiceField(
        choices=["modele", "extractif", "aucun"],
        help_text="modele: drafted by the local model and checked against the text; "
                  "extractif: the document's most central sentences; aucun: no text.")
    langue = serializers.CharField(help_text="Language of `texte` (extractive keeps the document's).")


class SuggestionMetadonneesSerializer(serializers.Serializer):
    disponible = serializers.BooleanField(help_text="False when the local model is not running.")
    titre = serializers.CharField(allow_blank=True)
    auteurs = SuggestionAuteurSerializer(many=True)
    annee = serializers.IntegerField(allow_null=True)
    doi = serializers.CharField(allow_blank=True)
