"""Part 2 API (§17.7): campaigns, forms F1/F2/F10–F12/F16–F18, summary, checks, preview."""

from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema, extend_schema_field
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole, IsStaffRole, IsSuperAdmin
from apps.core.audit import AuditedViewSetMixin, audit
from apps.lab.models import Membre
from apps.publications.models import Publication, WorkflowStatut

from . import rules
from .models import (
    Brevet,
    Campagne,
    Convention,
    GabaritRapport,
    Habilitation,
    LigneBudget,
    ObtentionVegetale,
    Projet,
    ResumeActivites,
    StructureIdentite,
    TableCorrespondance,
)

S = WorkflowStatut
FICHE_MODELS = (Brevet, ObtentionVegetale, Habilitation, Convention, Projet)


def campagne_or_404(annee):
    return get_object_or_404(Campagne, annee=annee)


# --- campaigns -------------------------------------------------------------------------------
class CampagneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campagne
        fields = "__all__"
        read_only_fields = ["statut", "cree_le"]


TRANSITIONS = {
    Campagne.Statut.PREPARATION: [Campagne.Statut.SAISIE_OUVERTE],
    Campagne.Statut.SAISIE_OUVERTE: [Campagne.Statut.REVUE, Campagne.Statut.PREPARATION],
    Campagne.Statut.REVUE: [Campagne.Statut.CLOTUREE, Campagne.Statut.SAISIE_OUVERTE],
    Campagne.Statut.CLOTUREE: [Campagne.Statut.REVUE],  # reopening, audited
}


class StatutSerializer(serializers.Serializer):
    statut = serializers.ChoiceField(choices=Campagne.Statut.choices)


def _verrouiller(annee, lock: bool):
    """Lock validated records of the year at closing; unlock them when reopening (§16.2)."""
    src, dst = (S.VALIDE, S.VERROUILLE) if lock else (S.VERROUILLE, S.VALIDE)
    n = Publication.objects.filter(annee=annee, statut=src).update(statut=dst)
    for m in FICHE_MODELS:
        n += m.objects.filter(annee=annee, statut=src).update(statut=dst)
    return n


class CampagneViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = CampagneSerializer
    queryset = Campagne.objects.all()
    lookup_field = "annee"
    pagination_class = None

    def get_permissions(self):
        # Researchers read campaigns to know which one is open for their own records.
        return [IsStaffRole()] if self.action in ("list", "retrieve") else [IsSuperAdmin()]

    def perform_create(self, serializer):
        super().perform_create(serializer)
        c = serializer.instance
        if not c.date_arrete_budget:
            c.date_arrete_budget = timezone.datetime(c.annee, 10, 31).date()
            c.save(update_fields=["date_arrete_budget"])
        # F2 carried over from the previous campaign (§14.2 F2).
        prev = ResumeActivites.objects.filter(campagne__annee__lt=c.annee).order_by(
            "-campagne__annee").first()
        ResumeActivites.objects.create(
            campagne=c, historique=prev.historique if prev else "",
            thematiques=rules.thematiques_proposees(), bilan="")
        LigneBudget.objects.bulk_create([LigneBudget(campagne=c, rubrique=r)
                                         for r in LigneBudget.Rubrique.values])

    @extend_schema(request=StatutSerializer, responses=CampagneSerializer)
    @action(detail=True, methods=["patch"])
    def statut(self, request, annee=None):
        c = self.get_object()
        s = StatutSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        new = s.validated_data["statut"]
        if new not in TRANSITIONS[c.statut]:
            return Response({"detail": f"Transition {c.statut} → {new} impossible."}, status=400)
        if new == Campagne.Statut.SAISIE_OUVERTE:
            # One campaign at a time: researchers see a single open campaign.
            other = Campagne.objects.filter(
                statut__in=[Campagne.Statut.SAISIE_OUVERTE, Campagne.Statut.REVUE]
            ).exclude(pk=c.pk).first()
            if other:
                return Response({"detail": f"La campagne {other.annee} est encore active : "
                                           "clôturez-la d'abord."}, status=400)
        if new == Campagne.Statut.CLOTUREE:
            bloquants = [x for x in rules.checks(c) if x["niveau"] == rules.BLOQUANT]
            if bloquants:
                return Response({"detail": "Contrôles bloquants à corriger avant la clôture.",
                                 "controles": bloquants}, status=400)
        with transaction.atomic():
            if new == Campagne.Statut.CLOTUREE:
                _verrouiller(c.annee, True)
            elif c.statut == Campagne.Statut.CLOTUREE:
                _verrouiller(c.annee, False)
            old, c.statut = c.statut, new
            c.save(update_fields=["statut"])
        audit(request.user, "reopen" if old == Campagne.Statut.CLOTUREE else "statut", c,
              diff={"statut": [old, new]})
        return Response(self.get_serializer(c).data)


# --- F1 / F2 / F18 ---------------------------------------------------------------------------
class IdentiteSerializer(serializers.ModelSerializer):
    chef_nom = serializers.StringRelatedField(source="chef", read_only=True)

    class Meta:
        model = StructureIdentite
        exclude = ["id"]

    def validate_code(self, v):
        import re

        if v and not re.fullmatch(r"LR\d{2}[A-Z]{2,4}\d{2}", v):
            raise serializers.ValidationError("Format attendu : LRnnESnn.")
        return v


class IdentiteView(APIView):
    def get_permissions(self):
        return [IsAdminRole()] if self.request.method == "GET" else [IsSuperAdmin()]

    @extend_schema(responses=IdentiteSerializer)
    def get(self, request):
        ident = StructureIdentite.load()
        ident.chef = ident.chef_effectif  # default: the lab director (§15.5), not saved
        return Response(IdentiteSerializer(ident).data)

    @extend_schema(request=IdentiteSerializer, responses=IdentiteSerializer)
    def patch(self, request):
        s = IdentiteSerializer(StructureIdentite.load(), data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        audit(request.user, "update", s.instance, diff={"champs": sorted(s.validated_data)})
        return Response(s.data)


class ResumeSerializer(serializers.ModelSerializer):
    historique = serializers.CharField(max_length=500, allow_blank=True, required=False)
    bilan = serializers.CharField(max_length=500, allow_blank=True, required=False)
    bilan_propose = serializers.SerializerMethodField()
    thematiques_proposees = serializers.SerializerMethodField()

    class Meta:
        model = ResumeActivites
        fields = ["historique", "thematiques", "bilan", "bilan_propose", "thematiques_proposees"]

    def get_bilan_propose(self, obj) -> str:
        return rules.bilan_propose(obj.campagne)

    def get_thematiques_proposees(self, obj) -> str:
        return rules.thematiques_proposees()


def _editable(campagne):
    if campagne.statut == Campagne.Statut.CLOTUREE:
        raise PermissionDenied("Campagne clôturée : rouvrez-la pour modifier.")


class ResumeView(APIView):
    def get_permissions(self):
        return [IsAdminRole()] if self.request.method == "GET" else [IsSuperAdmin()]

    def _obj(self, annee):
        return ResumeActivites.objects.get_or_create(
            campagne=campagne_or_404(annee),
            defaults={"thematiques": rules.thematiques_proposees()})[0]

    @extend_schema(responses=ResumeSerializer)
    def get(self, request, annee):
        return Response(ResumeSerializer(self._obj(annee)).data)

    @extend_schema(request=ResumeSerializer, responses=ResumeSerializer)
    def patch(self, request, annee):
        obj = self._obj(annee)
        _editable(obj.campagne)
        s = ResumeSerializer(obj, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        audit(request.user, "update", obj.campagne, diff={"F2": sorted(s.validated_data)})
        return Response(s.data)


class BilanBrouillonSerializer(serializers.Serializer):
    texte = serializers.CharField()
    source = serializers.ChoiceField(choices=["modele", "regles"],
                                     help_text="modele: local LLM draft; regles: fixed template.")


class BilanBrouillonView(APIView):
    """F2 bilan drafted by the local model from the year's figures. Returned, never saved."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(request=None, responses=BilanBrouillonSerializer)
    def post(self, request, annee):
        campagne = campagne_or_404(annee)
        _editable(campagne)
        return Response(BilanBrouillonSerializer(rules.bilan_redige(campagne)).data)


class LigneBudgetSerializer(serializers.ModelSerializer):
    rubrique_label = serializers.CharField(source="get_rubrique_display", read_only=True)
    reliquat = serializers.DecimalField(max_digits=12, decimal_places=3, read_only=True)
    credits_disponibles = serializers.DecimalField(max_digits=12, decimal_places=3,
                                                   min_value=Decimal(0))
    credits_engages = serializers.DecimalField(max_digits=12, decimal_places=3,
                                               min_value=Decimal(0))

    class Meta:
        model = LigneBudget
        fields = ["rubrique", "rubrique_label", "credits_disponibles", "credits_engages",
                  "reliquat"]
        read_only_fields = ["rubrique"]


class BudgetView(APIView):
    def get_permissions(self):
        return [IsAdminRole()] if self.request.method == "GET" else [IsSuperAdmin()]

    def _lignes(self, campagne):
        for r in LigneBudget.Rubrique.values:
            LigneBudget.objects.get_or_create(campagne=campagne, rubrique=r)
        return LigneBudget.objects.filter(campagne=campagne)

    @extend_schema(responses=LigneBudgetSerializer(many=True))
    def get(self, request, annee):
        return Response(LigneBudgetSerializer(self._lignes(campagne_or_404(annee)),
                                              many=True).data)

    @extend_schema(request=LigneBudgetSerializer(many=True),
                   responses=LigneBudgetSerializer(many=True))
    def put(self, request, annee):
        c = campagne_or_404(annee)
        _editable(c)
        lignes = {line.rubrique: line for line in self._lignes(c)}
        for item in request.data:
            line = lignes.get(item.get("rubrique"))
            if not line:
                continue
            s = LigneBudgetSerializer(line, data=item, partial=True)
            s.is_valid(raise_exception=True)
            s.save()
        audit(request.user, "update", c, diff={"F18": "budget"})
        return Response(LigneBudgetSerializer(self._lignes(c), many=True).data)


# --- F10, F11, F12, F16, F17 with workflow ---------------------------------------------------
class FicheSerializer(serializers.ModelSerializer):
    statut = serializers.CharField(read_only=True)
    motif_rejet = serializers.CharField(read_only=True)
    cree_par_email = serializers.EmailField(source="cree_par.email", read_only=True, default=None)

    def validate_annee(self, v):
        if not 1990 <= v <= timezone.now().year + 1:
            raise serializers.ValidationError("Année invalide.")
        return v

    def create(self, validated):
        validated["cree_par"] = self.context["request"].user
        return super().create(validated)


def fiche_serializer(model_, extra_fields=(), validators=()):
    class Meta:
        model = model_
        exclude = ["valide_par"]
        read_only_fields = ["cree_par", "valide_le", "cree_le", "modifie_le"]

    attrs = {"Meta": Meta, "__module__": __name__}
    for name, fn in validators:
        attrs[name] = fn
    return type(f"{model_.__name__}Serializer", (FicheSerializer,), attrs)


def _validate_projet(self, attrs):
    get = lambda k: attrs.get(k, getattr(self.instance, k, None))
    if not get("coordinateur") and not get("coordinateur_externe"):
        raise serializers.ValidationError({"coordinateur": "Coordinateur obligatoire."})
    if get("date_debut") and get("date_fin") and get("date_fin") < get("date_debut"):
        raise serializers.ValidationError({"date_fin": "Antérieure à la date de début."})
    return attrs


SERIALIZERS = {
    Brevet: fiche_serializer(Brevet),
    ObtentionVegetale: fiche_serializer(ObtentionVegetale),
    Habilitation: fiche_serializer(Habilitation),
    Convention: fiche_serializer(Convention),
    Projet: fiche_serializer(Projet, validators=[("validate", _validate_projet)]),
}


class MotifSerializer(serializers.Serializer):
    motif = serializers.CharField(min_length=3)


class FicheViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    """Researchers: their own drafts (draft → submit). Admins: everything + validate/reject."""

    model = None
    admin_only = False
    filterset_fields = ["annee", "statut"]

    def get_permissions(self):
        if self.admin_only or self.action in ("valider", "rejeter"):
            return [IsAdminRole()]
        return [IsStaffRole()]

    def get_serializer_class(self):
        return SERIALIZERS[self.model]

    def get_queryset(self):
        qs = self.model.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        user = self.request.user
        return qs if user.is_admin else qs.filter(cree_par=user)

    def _check_editable(self, obj):
        if obj.statut == S.VERROUILLE:
            raise PermissionDenied("Enregistrement verrouillé (campagne clôturée).")
        if not self.request.user.is_admin and obj.statut != S.BROUILLON:
            raise PermissionDenied("Seuls les brouillons sont modifiables.")

    def perform_update(self, serializer):
        self._check_editable(serializer.instance)
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        self._check_editable(instance)
        super().perform_destroy(instance)

    def _set(self, obj, **values):
        for k, v in values.items():
            setattr(obj, k, v)
        obj.save()
        audit(self.request.user, values["statut"].lower(), obj,
              diff={"motif": values.get("motif_rejet")} if values.get("motif_rejet") else None)
        return Response(self.get_serializer(obj).data)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def soumettre(self, request, pk=None):
        obj = self.get_object()
        if obj.statut != S.BROUILLON:
            return Response({"detail": "Seul un brouillon peut être soumis."}, status=400)
        if request.user.is_admin:
            return self._set(obj, statut=S.VALIDE, valide_par=request.user,
                             valide_le=timezone.now(), motif_rejet="")
        return self._set(obj, statut=S.SOUMIS, motif_rejet="")

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def valider(self, request, pk=None):
        obj = self.get_object()
        if obj.statut not in (S.BROUILLON, S.SOUMIS):
            return Response({"detail": "Statut incompatible."}, status=400)
        return self._set(obj, statut=S.VALIDE, valide_par=request.user,
                         valide_le=timezone.now(), motif_rejet="")

    @extend_schema(request=MotifSerializer)
    @action(detail=True, methods=["post"])
    def rejeter(self, request, pk=None):
        obj = self.get_object()
        s = MotifSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        if obj.statut not in (S.SOUMIS, S.VALIDE):
            return Response({"detail": "Statut incompatible."}, status=400)
        return self._set(obj, statut=S.BROUILLON, motif_rejet=s.validated_data["motif"],
                         valide_par=None, valide_le=None)


def fiche_viewset(model_, admin_only=False, search=()):
    return type(f"{model_.__name__}ViewSet", (FicheViewSet,),
                {"model": model_, "admin_only": admin_only, "search_fields": list(search),
                 "queryset": model_.objects.all()})


BrevetViewSet = fiche_viewset(Brevet, search=["reference", "intitule"])
ObtentionViewSet = fiche_viewset(ObtentionVegetale, search=["titre", "reference"])
HabilitationViewSet = fiche_viewset(Habilitation, search=["titre"])
ConventionViewSet = fiche_viewset(Convention, admin_only=True, search=["reference", "partenaire"])
ProjetViewSet = fiche_viewset(Projet, search=["intitule"])


# --- correspondence tables, template --------------------------------------------------------
class CorrespondanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = TableCorrespondance
        fields = ["id", "table", "cle", "valeur"]


class CorrespondanceViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = CorrespondanceSerializer
    queryset = TableCorrespondance.objects.all()
    pagination_class = None
    filterset_fields = ["table"]

    def get_permissions(self):
        return [IsAdminRole()] if self.action in ("list", "retrieve") else [IsSuperAdmin()]


class GabaritSerializer(serializers.ModelSerializer):
    class Meta:
        model = GabaritRapport
        fields = ["id", "version", "structure", "actif", "cree_le"]


class GabaritViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = GabaritSerializer
    queryset = GabaritRapport.objects.all()
    pagination_class = None

    def get_permissions(self):
        return [IsAdminRole()] if self.action in ("list", "retrieve") else [IsSuperAdmin()]


# --- summary, checks, preview ---------------------------------------------------------------
def _clean(rows, with_cin):
    out = []
    for r in rows:
        row = {k: (str(v) if isinstance(v, Decimal) else v) for k, v in r.items()
               if not k.startswith("_")}
        if not with_cin:
            row.pop("cin", None)
        out.append(row)
    return out


def preview_data(campagne, *, include_soumis=False, with_cin=False):
    """Everything needed to render the report (web preview, DOCX, XLSX)."""
    gabarit = rules.gabarit_actif()
    report = rules.Report(campagne, include_soumis=include_soumis, with_cin=with_cin)
    numeros = rules.numerotation(gabarit.structure)
    summary = report.summary()
    ident = StructureIdentite.load()
    chef = ident.chef_effectif
    resume = ResumeActivites.objects.filter(campagne=campagne).first()
    fmt = {"annee": campagne.annee,
           "date_arrete": (campagne.date_arrete_budget or "").strftime("%d/%m/%Y")
           if campagne.date_arrete_budget else f"31/10/{campagne.annee}"}
    sections = []
    for s in gabarit.structure["sections"]:
        tableaux = []
        for t in s["tableaux"]:
            cols = [c for c in t["colonnes"] if with_cin or c[0] != "cin"]
            tableaux.append({"numero": numeros[t["code"]], "code": t["code"],
                             "titre": t["titre"].format(**fmt), "colonnes": cols,
                             "lignes": _clean(report.rows[t["code"]], with_cin),
                             "total": t.get("total"), "valeur": str(summary[t["code"]])})
        sections.append({"code": s["code"], "titre": s["titre"].format(**fmt),
                         "tableaux": tableaux})
    return {
        "annee": campagne.annee,
        "gabarit": gabarit.version,
        "entete": gabarit.structure["entete"],
        "titre": gabarit.structure["titre"].format(**fmt),
        "identite": {**IdentiteSerializer(ident).data,
                     "chef_nom": f"{chef.nom.upper()} {chef.prenom}" if chef else "",
                     "chef_grade": chef.get_grade_display() if chef else ""},
        "resume": {"historique": resume.historique if resume else "",
                   "thematiques": resume.thematiques if resume else "",
                   "bilan": resume.bilan if resume else ""},
        "sections": sections,
        "provisoire": include_soumis,
    }


class SummaryView(APIView):
    permission_classes = [IsAdminRole]

    @extend_schema(responses=dict)
    def get(self, request, annee):
        c = campagne_or_404(annee)
        data = preview_data(c)
        return Response([{"numero": t["numero"], "code": t["code"], "titre": t["titre"],
                          "valeur": t["valeur"]}
                         for s in data["sections"] for t in s["tableaux"]])


class ChecksView(APIView):
    permission_classes = [IsAdminRole]

    @extend_schema(responses=dict)
    def get(self, request, annee):
        items = rules.checks(campagne_or_404(annee))
        return Response({"bloquants": [x for x in items if x["niveau"] == rules.BLOQUANT],
                         "avertissements": [x for x in items
                                            if x["niveau"] == rules.AVERTISSEMENT]})


class PreviewView(APIView):
    permission_classes = [IsAdminRole]

    @extend_schema(responses=dict)
    def get(self, request, annee):
        include = request.query_params.get("soumis") == "true"
        return Response(preview_data(campagne_or_404(annee), include_soumis=include))


class CompletudeView(APIView):
    """Completeness per category and per researcher (RA-19)."""

    permission_classes = [IsAdminRole]

    @extend_schema(responses=dict)
    def get(self, request, annee):
        campagne_or_404(annee)
        par_statut = {}
        for name, qs in [("publications", Publication.objects.filter(annee=annee)),
                         *[(m._meta.verbose_name_plural, m.objects.filter(annee=annee))
                           for m in FICHE_MODELS]]:
            par_statut[str(name)] = {st: qs.filter(statut=st).count() for st in S.values}
        chercheurs = []
        for m in Membre.objects.filter(categorie="ENSEIGNANT_CHERCHEUR", statut="ACTIF"):
            pubs = Publication.objects.filter(annee=annee, auteurs__membre=m).distinct()
            chercheurs.append({
                "id": m.id, "membre": f"{m.nom.upper()} {m.prenom}", "slug": m.slug,
                "publications": pubs.count(),
                "brouillons": pubs.filter(statut__in=[S.BROUILLON, S.SOUMIS]).count(),
                "a_un_compte": hasattr(m, "compte"),
            })
        return Response({"par_categorie": par_statut, "chercheurs": chercheurs})



# --- generation & download (§17.4–17.5) ------------------------------------------------------
class FormatSerializer(serializers.Serializer):
    format = serializers.CharField()
    nom = serializers.CharField()
    size = serializers.IntegerField()
    sha256 = serializers.CharField()


class RapportSerializer(serializers.ModelSerializer):
    annee = serializers.IntegerField(source="campagne.annee", read_only=True)
    genere_par_email = serializers.EmailField(source="genere_par.email", read_only=True,
                                              default=None)
    formats = serializers.SerializerMethodField()
    nb_telechargements = serializers.IntegerField(source="telechargements.count", read_only=True)

    class Meta:
        from .models import RapportGenere

        model = RapportGenere
        fields = ["id", "annee", "version", "nature", "avec_cin", "remplace", "genere_le",
                  "genere_par_email", "formats", "nb_telechargements"]

    @extend_schema_field(FormatSerializer(many=True))
    def get_formats(self, obj):
        return [{"format": k, "nom": v["nom"], "size": v["size"], "sha256": v["sha256"]}
                for k, v in obj.fichiers.items()]


class GenerateSerializer(serializers.Serializer):
    final = serializers.BooleanField(default=False)
    avec_cin = serializers.BooleanField(default=False)
    inclure_soumis = serializers.BooleanField(default=False)


class GenerateView(APIView):
    """Director / super-admin only (§17.4). Final = closed campaign + no blocking check."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(request=GenerateSerializer, responses=RapportSerializer)
    def post(self, request, annee):
        from .generate import generate_files, snapshot
        from .models import RapportGenere

        c = campagne_or_404(annee)
        s = GenerateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        final, avec_cin = s.validated_data["final"], s.validated_data["avec_cin"]
        if final:
            if c.statut != Campagne.Statut.CLOTUREE:
                return Response({"detail": "La version finale exige une campagne clôturée."},
                                status=400)
            if any(x["niveau"] == rules.BLOQUANT for x in rules.checks(c)):
                return Response({"detail": "Des contrôles bloquants restent à corriger."},
                                status=400)
        data = preview_data(c, include_soumis=not final and s.validated_data["inclure_soumis"],
                            with_cin=avec_cin)
        data["provisoire"] = not final
        with transaction.atomic():
            version = (RapportGenere.objects.filter(campagne=c).order_by("-version")
                       .values_list("version", flat=True).first() or 0) + 1
            rapport = RapportGenere.objects.create(
                campagne=c, version=version, avec_cin=avec_cin, genere_par=request.user,
                nature=RapportGenere.Nature.FINALE if final else RapportGenere.Nature.PROVISOIRE,
                gabarit=rules.gabarit_actif(),
            )
            rapport.fichiers = generate_files(rapport, data)
            if final:
                rapport.snapshot = snapshot(data, encrypt=avec_cin)
                RapportGenere.objects.filter(campagne=c, nature="FINALE").exclude(
                    pk=rapport.pk).update(remplace=True)
            rapport.save()
        audit(request.user, "generate", rapport,
              diff={"annee": annee, "final": final, "avec_cin": avec_cin})
        return Response(RapportSerializer(rapport).data, status=201)


class VersionsView(APIView):
    permission_classes = [IsAdminRole]

    @extend_schema(responses=RapportSerializer(many=True))
    def get(self, request, annee):
        from .models import RapportGenere

        qs = RapportGenere.objects.filter(campagne__annee=annee).select_related(
            "campagne", "genere_par")
        if not request.user.is_super_admin:
            qs = qs.filter(avec_cin=False)
        return Response(RapportSerializer(qs, many=True).data)


class DownloadView(APIView):
    """Returns a 10-minute signed link; 403 if the role may not get this version (§17.4)."""

    permission_classes = [IsAdminRole]

    @extend_schema(responses={200: dict})
    def get(self, request, pk):
        from apps.core.files import signed_url

        from .models import RapportGenere, TelechargementRapport

        rapport = get_object_or_404(RapportGenere, pk=pk)
        fmt = request.query_params.get("format", "docx")
        if rapport.avec_cin and not request.user.is_super_admin:
            raise PermissionDenied("La version avec CIN est réservée au directeur.")
        f = rapport.fichiers.get(fmt)
        if not f:
            return Response({"detail": "Format non disponible."}, status=404)
        TelechargementRapport.objects.create(rapport=rapport, utilisateur=request.user,
                                             format=fmt)
        audit(request.user, "download", rapport, diff={"format": fmt})
        return Response({"url": signed_url(f["path"], request.user, filename=f["nom"],
                                           encrypted=rapport.avec_cin),
                         "sha256": f["sha256"], "expire_dans": 600})


class DownloadsHistoryView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(responses=dict)
    def get(self, request, annee):
        from .models import TelechargementRapport

        qs = TelechargementRapport.objects.filter(rapport__campagne__annee=annee).select_related(
            "rapport", "utilisateur")[:200]
        return Response([{"le": t.telecharge_le, "utilisateur": t.utilisateur.email
                          if t.utilisateur else None, "version": t.rapport.version,
                          "nature": t.rapport.nature, "format": t.format} for t in qs])


class TableCsvView(APIView):
    """CSV export of one table (RA-14). CIN only for super-admins."""

    permission_classes = [IsAdminRole]

    @extend_schema(responses={(200, "text/csv"): str})
    def get(self, request, annee, code):
        import csv
        import io

        from django.http import HttpResponse

        with_cin = request.user.is_super_admin and request.query_params.get("cin") == "true"
        data = preview_data(campagne_or_404(annee), with_cin=with_cin)
        table = next((t for s in data["sections"] for t in s["tableaux"] if t["code"] == code),
                     None)
        if not table:
            return Response({"detail": "Tableau inconnu."}, status=404)
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow([label for _, label in table["colonnes"]])
        for r in table["lignes"]:
            w.writerow([r.get(k, "") for k, _ in table["colonnes"]])
        audit(request.user, "export", entity="reports.Tableau",
              diff={"annee": annee, "code": code, "avec_cin": with_cin})
        resp = HttpResponse("﻿" + buf.getvalue(), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="{table["numero"]}_{code}.csv"'
        return resp


class ImportView(APIView):
    """POST /api/report/import/{categorie}/ — CSV with a line-by-line report (§17.8)."""

    permission_classes = [IsAdminRole]

    @extend_schema(request={"multipart/form-data": {"type": "object", "properties": {
        "fichier": {"type": "string", "format": "binary"}}}}, responses=dict)
    def post(self, request, categorie):
        from .importer import CATEGORIES, import_csv

        if categorie not in CATEGORIES:
            return Response({"detail": f"Catégorie inconnue. Valeurs : {', '.join(CATEGORIES)}"},
                            status=404)
        f = request.FILES.get("fichier")
        if not f:
            return Response({"detail": "Fichier manquant."}, status=400)
        result = import_csv(categorie, f.read().decode("utf-8-sig"), request.user)
        audit(request.user, "import", entity=f"reports.{categorie}",
              diff={"importees": result["importees"], "lignes": len(result["lignes"])})
        return Response(result)


class MyActivityView(APIView):
    """Individual activity sheet (§17.6, RA-28): own validated contributions, never CIN."""

    permission_classes = [IsStaffRole]

    @extend_schema(responses={(200, "application/octet-stream"): bytes})
    def get(self, request):
        import io

        from django.http import HttpResponse
        from docx import Document

        from apps.lab.models import Encadrement

        m = request.user.membre
        if not m:
            return Response({"detail": "Aucune fiche membre liée à ce compte."}, status=404)
        annee = int(request.query_params.get("year") or timezone.now().year)
        ok = [S.VALIDE, S.VERROUILLE]
        doc = Document()
        doc.add_heading(f"Fiche d'activité {annee} — {m.prenom} {m.nom.upper()}", level=0)
        doc.add_paragraph("Document personnel — ne fait pas partie du rapport officiel.")

        def section(title, items):
            doc.add_heading(f"{title} ({len(items)})", level=1)
            for it in items:
                doc.add_paragraph(it, style="List Bullet")
            if not items:
                doc.add_paragraph("—")

        pubs = Publication.objects.filter(annee=annee, statut__in=ok,
                                          auteurs__membre=m).distinct().select_related("venue")
        section("Publications", [f"{p.titre}. {p.venue.nom if p.venue else p.titre_ouvrage} "
                                 f"({p.annee}) — {p.get_type_display()}" for p in pubs])
        section("Brevets", [f"{b.reference} — {b.intitule}" for b in Brevet.objects.filter(
            annee=annee, statut__in=ok, inventeurs=m)])
        enc = Encadrement.objects.filter(encadrants=m).select_related("etudiant")
        section("Thèses encadrées", [f"{e.etudiant.prenom} {e.etudiant.nom} — {e.sujet} "
                                     f"({e.get_statut_display()})" for e in enc.filter(type="THESE")])
        section("Mastères encadrés", [f"{e.etudiant.prenom} {e.etudiant.nom} — {e.sujet} "
                                      f"({e.get_statut_display()})"
                                      for e in enc.filter(type="MASTERE")])
        section("Projets coordonnés", [p.intitule for p in Projet.objects.filter(
            coordinateur=m, statut__in=ok)])
        buf = io.BytesIO()
        doc.save(buf)
        resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-"
                            "officedocument.wordprocessingml.document")
        resp["Content-Disposition"] = f'attachment; filename="fiche_activite_{annee}_{m.slug}.docx"'
        audit(request.user, "download", m, diff={"fiche_activite": annee})
        return resp
