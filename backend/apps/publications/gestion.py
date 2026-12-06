"""Back-office API for publications: write, ordered authors, moderation workflow (§3.7, §4.3.3)."""

import re
import unicodedata

import django_filters
from django.db import transaction
from django.db.models import Prefetch, Q
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminRole, IsStaffRole
from apps.core.audit import AuditedViewSetMixin, audit
from apps.lab.models import AxeRecherche, Membre
from apps.lab.serializers import AxeLiteSerializer, MembreLiteSerializer

from .models import MotCle, Publication, PublicationAuteur, Venue, WorkflowStatut
from .serializers import VenueSerializer

S = WorkflowStatut


def normalise_titre(titre: str) -> str:
    t = unicodedata.normalize("NFKD", titre).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


class AuteurWriteSerializer(serializers.Serializer):
    membre = serializers.PrimaryKeyRelatedField(
        queryset=Membre.objects.all(), required=False, allow_null=True
    )
    nom_externe = serializers.CharField(required=False, allow_blank=True, max_length=255)

    def validate(self, attrs):
        if bool(attrs.get("membre")) == bool(attrs.get("nom_externe", "").strip()):
            raise serializers.ValidationError("Un auteur est soit un membre, soit un nom externe.")
        return attrs


class AuteurReadSerializer(serializers.ModelSerializer):
    membre = MembreLiteSerializer(read_only=True)

    class Meta:
        model = PublicationAuteur
        fields = ["ordre", "membre", "nom_externe"]


# Required type-specific fields (§3.7.1, F7–F9).
REQUIS_PAR_TYPE = {
    "JOURNAL": ["venue"],
    "CONF_INT": ["venue"],
    "CONF_NAT": ["venue"],
    "CHAPITRE": ["titre_ouvrage", "editeur"],
    "OUVRAGE": ["editeur"],
    "RAPPORT": ["institution"],
}


class PublicationWriteSerializer(serializers.ModelSerializer):
    auteurs = AuteurWriteSerializer(many=True, write_only=True)
    auteurs_detail = AuteurReadSerializer(source="auteurs", many=True, read_only=True)
    mots_cles = serializers.ListField(
        child=serializers.CharField(max_length=120), required=False, write_only=True
    )
    mots_cles_detail = serializers.SlugRelatedField(
        source="mots_cles", slug_field="libelle", many=True, read_only=True
    )
    axes = serializers.PrimaryKeyRelatedField(
        many=True, queryset=AxeRecherche.objects.all(), required=False
    )
    axes_detail = AxeLiteSerializer(source="axes", many=True, read_only=True)
    venue_detail = VenueSerializer(source="venue", read_only=True)
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    cree_par_email = serializers.EmailField(source="cree_par.email", read_only=True)
    document = serializers.SerializerMethodField(
        help_text="Full-text document linked to this publication that the user can see.")

    class Meta:
        model = Publication
        fields = [
            "id", "type", "type_label", "titre", "annee", "resume", "doi", "url", "venue",
            "venue_detail", "volume", "numero", "pages", "lieu", "editeur", "titre_ouvrage",
            "isbn", "numero_rapport", "institution", "classement", "source_classement",
            "indexation", "est_impactee", "citations", "featured", "axes", "axes_detail",
            "mots_cles", "mots_cles_detail", "auteurs", "auteurs_detail", "statut",
            "motif_rejet", "cree_par_email", "valide_le", "cree_le", "modifie_le", "document",
        ]
        read_only_fields = ["statut", "motif_rejet", "valide_le", "cree_le", "modifie_le"]

    def get_document(self, obj) -> int | None:
        # Detail only: one query per row would slow the list.
        view = self.context.get("view")
        if not view or view.action == "list":
            return None
        return linked_document(self.context["request"].user, obj)

    def validate_annee(self, v):
        if not 1950 <= v <= timezone.now().year + 1:
            raise serializers.ValidationError("Année invalide.")
        return v

    def validate_doi(self, v):
        v = (v or "").strip().removeprefix("https://doi.org/") or None
        if v and not re.match(r"^10\.\d{4,9}/\S+$", v):
            raise serializers.ValidationError("Format DOI attendu : 10.xxxx/…")
        return v

    def validate_isbn(self, v):
        digits = re.sub(r"[^0-9X]", "", (v or "").upper())
        if v and len(digits) not in (10, 13):
            raise serializers.ValidationError("ISBN invalide (10 ou 13 caractères).")
        return v

    def validate(self, attrs):
        get = lambda k: attrs.get(k, getattr(self.instance, k, None))
        manquants = [f for f in REQUIS_PAR_TYPE.get(get("type"), []) if not get(f)]
        if manquants:
            raise serializers.ValidationError({f: "Obligatoire pour ce type." for f in manquants})
        auteurs = attrs.get("auteurs")
        if auteurs is not None:
            if not any(a.get("membre") for a in auteurs):
                raise serializers.ValidationError(
                    {"auteurs": "Au moins un auteur doit être membre du laboratoire."})
            ids = [a["membre"].pk for a in auteurs if a.get("membre")]
            if len(ids) != len(set(ids)):
                raise serializers.ValidationError({"auteurs": "Un même auteur est répété."})
        titre = attrs.get("titre")
        if titre:
            norm = normalise_titre(titre)
            autres = Publication.objects.exclude(pk=getattr(self.instance, "pk", None))
            if any(normalise_titre(t) == norm for t in autres.filter(
                    titre__icontains=titre[:20]).values_list("titre", flat=True)):
                raise serializers.ValidationError({"titre": "Doublon probable (même titre)."})
        return attrs

    @transaction.atomic
    def _save(self, instance, validated):
        auteurs = validated.pop("auteurs", None)
        mots = validated.pop("mots_cles", None)
        axes = validated.pop("axes", None)
        for k, v in validated.items():
            setattr(instance, k, v)
        instance.save()
        if auteurs is not None:
            instance.auteurs.all().delete()
            PublicationAuteur.objects.bulk_create([
                PublicationAuteur(publication=instance, ordre=i, membre=a.get("membre"),
                                  nom_externe=a.get("nom_externe", "").strip())
                for i, a in enumerate(auteurs, start=1)
            ])
        if mots is not None:
            instance.mots_cles.set([
                MotCle.objects.get_or_create(libelle=m.strip().lower())[0]
                for m in mots if m.strip()
            ])
        if axes is not None:
            instance.axes.set(axes)
        return instance

    def create(self, validated):
        return self._save(Publication(cree_par=self.context["request"].user), validated)

    def update(self, instance, validated):
        return self._save(instance, validated)


class PublicationGestionFilter(django_filters.FilterSet):
    auteur = django_filters.NumberFilter(field_name="auteurs__membre")

    class Meta:
        model = Publication
        fields = ["statut", "type", "annee"]


class DoiAuteurSerializer(serializers.Serializer):
    membre = serializers.IntegerField(allow_null=True)
    nom_externe = serializers.CharField(allow_blank=True)


class DoiDraftSerializer(serializers.Serializer):
    """Form pre-fill from Crossref. Nothing is saved."""

    doi = serializers.CharField()
    titre = serializers.CharField(allow_blank=True)
    annee = serializers.IntegerField(allow_null=True)
    type = serializers.CharField()
    resume = serializers.CharField(allow_blank=True)
    url = serializers.CharField(allow_blank=True)
    volume = serializers.CharField(allow_blank=True)
    numero = serializers.CharField(allow_blank=True)
    pages = serializers.CharField(allow_blank=True)
    editeur = serializers.CharField(allow_blank=True)
    titre_ouvrage = serializers.CharField(allow_blank=True)
    isbn = serializers.CharField(allow_blank=True)
    venue = serializers.IntegerField(allow_null=True, help_text="Existing venue, matched by ISSN or name.")
    venue_nom = serializers.CharField(allow_blank=True)
    issn = serializers.CharField(allow_blank=True)
    auteurs = DoiAuteurSerializer(many=True)
    doublon = serializers.IntegerField(allow_null=True, help_text="Existing publication with this DOI or title.")


class MotifSerializer(serializers.Serializer):
    motif = serializers.CharField(min_length=3)


def linked_document(user, pub):
    """Id of a processed document attached to this publication that the user may see."""
    from apps.documents.access import visible_documents

    return (visible_documents(user).filter(publication=pub).exclude(texte="")
            .values_list("id", flat=True).first())


def own_publications_q(user) -> Q:
    """Publications the user created or authored. Without a member record only the first:
    `auteurs__membre=None` would match every publication with an external author."""
    q = Q(cree_par=user)
    if user.membre_id:
        q |= Q(auteurs__membre=user.membre_id)
    return q


class PublicationGestionViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    """Admins see and moderate everything. Researchers manage publications they authored/created,
    editable only while in draft (brouillon → soumis → validé, §4.3.3)."""

    permission_classes = [IsStaffRole]
    serializer_class = PublicationWriteSerializer
    filterset_class = PublicationGestionFilter
    search_fields = ["titre", "doi", "auteurs__membre__nom", "auteurs__nom_externe"]
    ordering_fields = ["annee", "titre", "modifie_le", "statut"]

    def get_queryset(self):
        qs = Publication.objects.select_related("venue", "cree_par").prefetch_related(
            Prefetch("auteurs", PublicationAuteur.objects.select_related("membre")),
            "axes", "mots_cles",
        )
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        user = self.request.user
        if not user.is_admin:
            qs = qs.filter(own_publications_q(user))
        return qs.distinct()

    def _check_editable(self, pub):
        user = self.request.user
        if pub.statut == S.VERROUILLE and not user.is_super_admin:
            raise PermissionDenied("Publication verrouillée (campagne clôturée).")
        if not user.is_admin and pub.statut != S.BROUILLON:
            raise PermissionDenied("Seuls les brouillons sont modifiables.")

    def perform_update(self, serializer):
        self._check_editable(serializer.instance)
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        self._check_editable(instance)
        super().perform_destroy(instance)

    def _transition(self, pub, statut, **extra):
        for k, v in {"statut": statut, **extra}.items():
            setattr(pub, k, v)
        pub.save()
        audit(self.request.user, statut.lower(), pub, diff=extra.get("motif_rejet") and {
            "motif": extra["motif_rejet"]})
        return Response(self.get_serializer(pub).data)

    @extend_schema(parameters=[OpenApiParameter("doi", str, required=True)],
                   responses=DoiDraftSerializer)
    @action(detail=False, methods=["get"], url_path="doi")
    def doi(self, request):
        """Draft from Crossref for the publication form (only the DOI is sent out)."""
        from . import crossref

        try:
            data = crossref.draft(crossref.clean_doi(request.query_params.get("doi", "")))
        except crossref.DoiError as e:
            raise ValidationError({"doi": str(e)}) from e
        return Response(DoiDraftSerializer(data).data)

    def get_throttles(self):
        from rest_framework.throttling import ScopedRateThrottle

        if self.action == "resume_genere":
            self.throttle_scope = "llm"
            return [ScopedRateThrottle()]
        if self.action == "doi":
            self.throttle_scope = "doi"
            return [ScopedRateThrottle()]
        return super().get_throttles()

    @extend_schema(request=None, responses=PublicationWriteSerializer)
    @action(detail=True, methods=["post"])
    def soumettre(self, request, pk=None):
        pub = self.get_object()
        if pub.statut != S.BROUILLON:
            return Response({"detail": "Seul un brouillon peut être soumis."}, status=400)
        if request.user.is_admin:
            return self._transition(pub, S.VALIDE, valide_par=request.user,
                                    valide_le=timezone.now(), motif_rejet="")
        return self._transition(pub, S.SOUMIS, motif_rejet="")

    @extend_schema(request=None, responses=None)
    @action(detail=True, methods=["post"], url_path="resume-genere")
    def resume_genere(self, request, pk=None):
        """Abstract drafted from the publication's full-text document. Not saved."""
        from apps.documents.models import Document
        from apps.documents.serializers import ResumeDemandeSerializer, ResumeGenereSerializer
        from apps.documents.summary import summarize

        doc_id = linked_document(request.user, self.get_object())
        if not doc_id:
            return Response({"detail": "Aucun document en texte intégral n'est lié à cette "
                                       "publication."}, status=404)
        ask = ResumeDemandeSerializer(data=request.data)
        ask.is_valid(raise_exception=True)
        doc = Document.objects.get(pk=doc_id)
        out = summarize(doc, ask.validated_data.get("langue") or doc.langue or "fr")
        return Response(ResumeGenereSerializer(out).data)

    @extend_schema(request=None, responses=PublicationWriteSerializer)
    @action(detail=True, methods=["post"])
    def corriger(self, request, pk=None):
        """An author reopens their validated publication as a draft to fix it; an admin
        validates it again. Locked publications (closed campaign) stay locked."""
        pub = self.get_object()
        if pub.statut != S.VALIDE:
            return Response({"detail": "Seule une publication validée peut être corrigée."},
                            status=400)
        from apps.reports.models import Campagne

        if Campagne.objects.filter(annee=pub.annee, statut__in=[Campagne.Statut.REVUE,
                                                                Campagne.Statut.CLOTUREE]).exists():
            return Response({"detail": "La campagne de cette année est en revue : demandez la "
                                       "correction à un administrateur."}, status=400)
        return self._transition(pub, S.BROUILLON, valide_par=None, valide_le=None, motif_rejet="")

    @extend_schema(request=None, responses=PublicationWriteSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def valider(self, request, pk=None):
        pub = self.get_object()
        if pub.statut not in (S.BROUILLON, S.SOUMIS):
            return Response({"detail": "Statut incompatible."}, status=400)
        return self._transition(pub, S.VALIDE, valide_par=request.user,
                                valide_le=timezone.now(), motif_rejet="")

    @extend_schema(request=MotifSerializer, responses=PublicationWriteSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def rejeter(self, request, pk=None):
        pub = self.get_object()
        s = MotifSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        if pub.statut not in (S.SOUMIS, S.VALIDE):
            return Response({"detail": "Statut incompatible."}, status=400)
        return self._transition(pub, S.BROUILLON, motif_rejet=s.validated_data["motif"],
                                valide_par=None, valide_le=None)


class VenueGestionViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    """Researchers may add a missing journal/conference; only admins edit or delete."""

    serializer_class = VenueSerializer
    queryset = Venue.objects.all()
    search_fields = ["nom", "acronyme"]
    filterset_fields = ["type"]

    def get_permissions(self):
        return [IsStaffRole()] if self.action in ("list", "retrieve", "create") else [IsAdminRole()]
