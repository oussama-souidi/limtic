"""Back-office API for lab members (/api/gestion/...). CIN only ever appears here, masked."""

import csv
import io

import django_filters
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.dispatch import Signal
from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import parsers, permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminRole, IsStaffRole
from apps.core.audit import AuditedViewSetMixin, audit

from .models import AxeRecherche, Encadrement, Etablissement, Membre
from .serializers import AxeLiteSerializer, EtablissementSerializer, MembreLiteSerializer

MAX_PHOTO_BYTES = 5 * 1024 * 1024

# Part 2 listens to this to pre-fill thesis / master defence records (§15.5).
encadrement_soutenu = Signal()


def validate_photo(photo):
    if photo and photo.size > MAX_PHOTO_BYTES:
        raise serializers.ValidationError("La photo ne doit pas dépasser 5 Mo.")
    return photo


class MembreAdminSerializer(serializers.ModelSerializer):
    cin = serializers.CharField(write_only=True, required=False, allow_blank=True)
    cin_masque = serializers.SerializerMethodField()
    axes = serializers.PrimaryKeyRelatedField(
        many=True, queryset=AxeRecherche.objects.all(), required=False
    )
    axes_detail = AxeLiteSerializer(source="axes", many=True, read_only=True)
    etablissement_detail = EtablissementSerializer(source="etablissement", read_only=True)
    photo = serializers.ImageField(required=False, allow_null=True, validators=[validate_photo])
    a_un_compte = serializers.SerializerMethodField()

    class Meta:
        model = Membre
        fields = [
            "id", "slug", "nom", "prenom", "categorie", "grade", "specialite", "statut",
            "est_directeur", "photo", "email", "telephone", "bureau", "biographie",
            "mot_du_directeur", "orcid", "google_scholar_url", "researchgate_url",
            "linkedin_url", "axes", "axes_detail", "etablissement", "etablissement_detail",
            "date_entree", "date_sortie", "cin", "cin_masque", "a_un_compte",
        ]
        read_only_fields = ["slug"]

    def get_cin_masque(self, obj) -> str:
        cin = obj.cin
        return f"****{cin[-4:]}" if cin else ""

    def get_a_un_compte(self, obj) -> bool:
        return hasattr(obj, "compte")

    def validate_cin(self, value):
        if not value:
            return value
        try:
            Membre(nom="x", prenom="x").set_cin(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        dup = Membre.objects.filter(cin_hash=Membre.hash_cin(value))
        if self.instance:
            dup = dup.exclude(pk=self.instance.pk)
        if dup.exists():
            raise serializers.ValidationError("Ce CIN est déjà attribué à un autre membre.")
        return value

    def validate(self, attrs):
        entree, sortie = attrs.get("date_entree"), attrs.get("date_sortie")
        if entree and sortie and sortie < entree:
            raise serializers.ValidationError({"date_sortie": "Antérieure à la date d'entrée."})
        return attrs

    def _save(self, instance, validated):
        cin = validated.pop("cin", None)
        axes = validated.pop("axes", None)
        for k, v in validated.items():
            setattr(instance, k, v)
        if cin is not None:
            instance.set_cin(cin)
        if instance.est_directeur:
            Membre.objects.exclude(pk=instance.pk).filter(est_directeur=True).update(
                est_directeur=False
            )
        instance.save()
        if axes is not None:
            instance.axes.set(axes)
        return instance

    def create(self, validated):
        return self._save(Membre(), validated)

    def update(self, instance, validated):
        return self._save(instance, validated)


class MembreAdminFilter(django_filters.FilterSet):
    axe = django_filters.CharFilter(field_name="axes__slug")

    class Meta:
        model = Membre
        fields = ["categorie", "grade", "statut", "etablissement"]


CSV_FIELDS = [
    "nom", "prenom", "categorie", "grade", "statut", "email", "telephone", "specialite",
    "etablissement", "date_entree", "date_sortie", "cin",
]


class MembreAdminViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    permission_classes = [IsAdminRole]
    serializer_class = MembreAdminSerializer
    filterset_class = MembreAdminFilter
    search_fields = ["nom", "prenom", "email", "specialite"]
    ordering_fields = ["nom", "categorie", "grade", "date_entree", "modifie_le"]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]

    def get_queryset(self):
        return Membre.objects.select_related("etablissement").prefetch_related("axes")

    @extend_schema(responses={(200, "text/csv"): str})
    @action(detail=False, methods=["get"], url_path="export/csv")
    def export_csv(self, request):
        """CSV export (§4.3.2). CIN included only for super-admins."""
        with_cin = request.user.is_super_admin
        out = io.StringIO()
        w = csv.writer(out, delimiter=";")
        fields = CSV_FIELDS if with_cin else CSV_FIELDS[:-1]
        w.writerow(fields)
        for m in self.filter_queryset(self.get_queryset()):
            row = {f: getattr(m, f, "") for f in fields}
            row["etablissement"] = m.etablissement.nom if m.etablissement else ""
            if with_cin:
                row["cin"] = m.cin
            w.writerow([row[f] or "" for f in fields])
        audit(request.user, "export", entity="lab.Membre", diff={"avec_cin": with_cin})
        resp = HttpResponse("﻿" + out.getvalue(), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="membres.csv"'
        return resp

    @extend_schema(request={"multipart/form-data": {"type": "object", "properties": {
        "fichier": {"type": "string", "format": "binary"}}}}, responses=dict)
    @action(detail=False, methods=["post"], url_path="import")
    def import_csv(self, request):
        """CSV import with a line-by-line report (§4.3.2, §17.8). Columns = export columns."""
        f = request.FILES.get("fichier")
        if not f:
            return Response({"detail": "Fichier manquant."}, status=status.HTTP_400_BAD_REQUEST)
        text = f.read().decode("utf-8-sig")
        dialect = csv.Sniffer().sniff(text.splitlines()[0], delimiters=";,")
        rapport = []
        for i, row in enumerate(csv.DictReader(io.StringIO(text), dialect=dialect), start=2):
            row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
            etab = row.pop("etablissement", "")
            if etab:
                row["etablissement"] = Etablissement.objects.get_or_create(
                    nom=etab, defaults={"universite": "Université de Tunis El Manar"}
                )[0].pk
            data = {k: v for k, v in row.items() if v}
            s = MembreAdminSerializer(data=data)
            if s.is_valid():
                try:
                    with transaction.atomic():
                        m = s.save()
                    rapport.append({"ligne": i, "statut": "importee", "membre": str(m)})
                except Exception as e:  # noqa: BLE001 — reported per line, never aborts the import
                    rapport.append({"ligne": i, "statut": "rejetee", "erreurs": str(e)})
            else:
                doublon = "cin" in s.errors and "déjà" in str(s.errors["cin"])
                rapport.append({"ligne": i, "statut": "doublon" if doublon else "rejetee",
                                "erreurs": s.errors})
        n = sum(r["statut"] == "importee" for r in rapport)
        audit(request.user, "import", entity="lab.Membre", diff={"importees": n})
        return Response({"importees": n, "lignes": rapport})


class EncadrementWriteSerializer(serializers.ModelSerializer):
    etudiant_detail = MembreLiteSerializer(source="etudiant", read_only=True)
    encadrants_detail = MembreLiteSerializer(source="encadrants", many=True, read_only=True)
    annee_en_cours = serializers.IntegerField(read_only=True, allow_null=True)
    depassement = serializers.BooleanField(read_only=True)

    class Meta:
        model = Encadrement
        fields = [
            "id", "etudiant", "etudiant_detail", "type", "sujet", "titre", "encadrants",
            "encadrants_detail", "annee_premiere_inscription", "promotion", "statut",
            "date_soutenance", "mention", "annee_en_cours", "depassement",
        ]

    def validate(self, attrs):
        get = lambda k: attrs.get(k, getattr(self.instance, k, None))
        etudiant, type_ = get("etudiant"), get("type")
        attendu = {"THESE": "DOCTORANT", "MASTERE": "MASTERIEN"}[type_]
        if etudiant and etudiant.categorie != attendu:
            raise serializers.ValidationError({"etudiant": f"Doit être de catégorie {attendu}."})
        if get("statut") == "SOUTENU" and not get("date_soutenance"):
            raise serializers.ValidationError({"date_soutenance": "Obligatoire si soutenu."})
        annee = get("annee_premiere_inscription")
        if annee and not 1990 <= annee <= 2100:
            raise serializers.ValidationError({"annee_premiere_inscription": "Année invalide."})
        user = self.context["request"].user
        if not user.is_admin:
            encadrants = attrs.get("encadrants") or (
                list(self.instance.encadrants.all()) if self.instance else [])
            if user.membre_id not in [e.pk for e in encadrants]:
                raise serializers.ValidationError(
                    {"encadrants": "Vous devez figurer parmi les encadrants."})
        return attrs


class EncadrementViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    """Admins: all. Researchers: the enrolments they supervise (§7.3: 'Ajout d'encadrements')."""

    permission_classes = [IsStaffRole]
    serializer_class = EncadrementWriteSerializer
    filterset_fields = ["type", "statut", "etudiant"]
    search_fields = ["sujet", "etudiant__nom", "etudiant__prenom"]

    def get_queryset(self):
        qs = Encadrement.objects.select_related("etudiant").prefetch_related("encadrants")
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        user = self.request.user
        if user.is_admin:
            return qs
        # No member record: no supervisions (encadrants=None would match unsupervised rows).
        return qs.filter(encadrants=user.membre_id).distinct() if user.membre_id else qs.none()

    def perform_update(self, serializer):
        was = serializer.instance.statut
        super().perform_update(serializer)
        if was != "SOUTENU" and serializer.instance.statut == "SOUTENU":
            encadrement_soutenu.send(sender=Encadrement, instance=serializer.instance)


class AxeAdminSerializer(serializers.ModelSerializer):
    responsables = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Membre.objects.all(), required=False
    )
    membres = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Membre.objects.all(), required=False
    )

    class Meta:
        model = AxeRecherche
        fields = [
            "id", "slug", "intitule", "description", "description_pour_classement",
            "responsables", "membres", "actif", "ordre",
        ]
        read_only_fields = ["slug"]

    def create(self, validated):
        membres = validated.pop("membres", None)
        axe = super().create(validated)
        if membres is not None:
            axe.membres.set(membres)
        return axe

    def update(self, instance, validated):
        membres = validated.pop("membres", None)
        axe = super().update(instance, validated)
        if membres is not None:
            axe.membres.set(membres)
        return axe


class AxeAdminViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    permission_classes = [IsAdminRole]
    serializer_class = AxeAdminSerializer
    queryset = AxeRecherche.objects.prefetch_related("responsables", "membres")
    pagination_class = None


class EtablissementAdminViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    permission_classes = [IsAdminRole]
    serializer_class = EtablissementSerializer
    queryset = Etablissement.objects.all()
    search_fields = ["nom", "universite"]
    pagination_class = None


class MembreSelfSerializer(serializers.ModelSerializer):
    """What a researcher may edit on their own page (§3.3.2). Never category, grade or CIN."""

    photo = serializers.ImageField(required=False, allow_null=True, validators=[validate_photo])

    class Meta:
        model = Membre
        fields = [
            "slug", "nom", "prenom", "grade", "categorie", "specialite", "photo", "email",
            "telephone", "bureau", "biographie", "orcid", "google_scholar_url",
            "researchgate_url", "linkedin_url", "mot_du_directeur",
        ]
        read_only_fields = ["slug", "nom", "prenom", "grade", "categorie"]


class MyMembreView(RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = MembreSelfSerializer
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    http_method_names = ["get", "patch"]

    def get_object(self):
        from django.http import Http404

        if not self.request.user.membre_id:
            raise Http404("Aucune fiche membre liée à ce compte.")
        return self.request.user.membre

    def perform_update(self, serializer):
        serializer.save()
        audit(self.request.user, "update", serializer.instance,
              diff={"champs": sorted(serializer.validated_data)})
