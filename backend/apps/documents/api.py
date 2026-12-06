
import django_filters
from django.conf import settings
from django.db.models import Count, Q
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.audit import audit
from apps.core.files import signed_url
from apps.lab.models import AxeRecherche
from apps.publications.models import MotCle

from . import embeddings
from . import search as engine
from .access import can_download, can_edit, is_admin, searchable_documents, visible_documents
from .enrichment import refresh_document_vector
from .models import Document, DocumentAuteur
from .pipeline import enqueue, resume_step, store_upload
from .serializers import (
    AskRequestSerializer,
    AskResponseSerializer,
    DocumentDetailSerializer,
    DocumentEditSerializer,
    DocumentListSerializer,
    ExpertSerializer,
    FileLinkSerializer,
    ResumeDemandeSerializer,
    ResumeGenereSerializer,
    SearchResponseSerializer,
    SuggestionMetadonneesSerializer,
    SuggestResponseSerializer,
    ThemesResponseSerializer,
    UploadResultSerializer,
    UploadSerializer,
)

UPLOAD_ROLES = ("CHERCHEUR", "ADMIN", "SUPER_ADMIN")


class CanUpload(permissions.BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.role in UPLOAD_ROLES)


class DocumentFilter(django_filters.FilterSet):
    cree_par = django_filters.NumberFilter(field_name="cree_par_id")
    mine = django_filters.BooleanFilter(method="filter_mine")

    class Meta:
        model = Document
        fields = ["statut", "type", "annee", "visibilite", "langue"]

    def filter_mine(self, qs, name, value):
        user = self.request.user
        return qs.filter(cree_par=user) if value and user.is_authenticated else qs


class DocumentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                      mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Documents (§29). Every read goes through `visible_documents(user)`."""

    filterset_class = DocumentFilter
    search_fields = ["titre", "auteurs_texte"]
    ordering_fields = ["cree_le", "annee", "titre"]
    http_method_names = ["get", "post", "patch", "delete"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        return (visible_documents(self.request.user)
                .select_related("publication__venue", "encadrement__etudiant", "cree_par")
                .prefetch_related("auteurs__membre", "axes__axe", "mots_cles__mot_cle"))

    def get_permissions(self):
        if self.action in ("create", "partial_update", "edition", "reprocess"):
            return [CanUpload()]
        if self.action in ("destroy", "publish"):
            return [permissions.IsAuthenticated()]  # admin check below (403, not 404)
        return [permissions.AllowAny()]

    def get_serializer_class(self):
        if self.action in ("partial_update", "edition"):
            return DocumentEditSerializer
        if self.action == "retrieve":
            return DocumentDetailSerializer
        return DocumentListSerializer

    def get_throttles(self):
        # Each local-model call can hold a server thread for up to LLM_TIMEOUT.
        if self.action in ("suggestion_metadonnees", "resume_genere"):
            self.throttle_scope = "llm"
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def _editable(self):
        doc = self.get_object()
        if not can_edit(self.request.user, doc):
            raise PermissionDenied("Vous ne pouvez pas modifier ce document.")
        return doc

    def _require_admin(self):
        if not is_admin(self.request.user):
            raise PermissionDenied("Réservé aux administrateurs.")

    @extend_schema(request={"multipart/form-data": UploadSerializer},
                   responses={201: UploadResultSerializer})
    def create(self, request):
        """Upload 1–20 PDFs (§25.1). One document per file, queued for processing."""
        files = request.FILES.getlist("fichiers")
        data = UploadSerializer(data={"type": request.data.get("type", "ARTICLE"),
                                      "fichiers": files})
        data.is_valid(raise_exception=True)
        if len(files) > settings.DOCUMENT_MAX_FILES_PER_UPLOAD:
            return Response({"fichiers": [(f"{settings.DOCUMENT_MAX_FILES_PER_UPLOAD} fichiers "
                                          "maximum par envoi.")]}, status=400)
        created, warnings, errors = [], [], []
        for f in files:
            if f.size > settings.DOCUMENT_MAX_UPLOAD_SIZE:
                mb = settings.DOCUMENT_MAX_UPLOAD_SIZE // (1024 * 1024)
                errors.append(f"{f.name} : fichier trop volumineux (max {mb} Mo).")
                continue
            head = f.read(5)
            f.seek(0)
            if head != b"%PDF-":
                errors.append(f"{f.name} : ce n'est pas un fichier PDF.")
                continue
            doc, dup = store_upload(request.user, f, data.validated_data["type"])
            created.append(doc)
            if dup:
                warnings.append(f"{f.name} : fichier identique déjà déposé (document #{dup}).")
        status_code = status.HTTP_201_CREATED if created else status.HTTP_400_BAD_REQUEST
        return Response({
            "documents": DocumentListSerializer(created, many=True,
                                                context={"request": request}).data,
            "avertissements": warnings, "erreurs": errors,
        }, status=status_code)


    def partial_update(self, request, *args, **kwargs):
        doc = self._editable()
        before = doc.visibilite
        ser = DocumentEditSerializer(doc, data=request.data, partial=True,
                                     context={"request": request})
        ser.is_valid(raise_exception=True)
        doc = ser.save()
        if {"titre", "resume_auteur_fr", "resume_auteur_en", "resume_auto"} & set(request.data):
            refresh_document_vector(doc)
        if doc.visibilite != before:
            audit(request.user, "visibility", doc, diff={"visibilite": [before, doc.visibilite]})
        else:
            audit(request.user, "update", doc)
        doc = self.get_object()  # fresh relations: the instance still holds pre-edit prefetches
        return Response(DocumentEditSerializer(doc, context={"request": request}).data)

    @extend_schema(responses=DocumentEditSerializer)
    @action(detail=True, methods=["get"])
    def edition(self, request, pk=None):
        """Back-office view of a document (verification screen)."""
        return Response(DocumentEditSerializer(self._editable(), context={"request": request}).data)

    @extend_schema(request=None, responses=SuggestionMetadonneesSerializer)
    @action(detail=True, methods=["post"], url_path="suggestion-metadonnees")
    def suggestion_metadonnees(self, request, pk=None):
        """Title, authors, year and DOI proposed by the local model from page 1. Not saved."""
        from .llm_metadata import suggest

        return Response(SuggestionMetadonneesSerializer(suggest(self._editable())).data)

    @extend_schema(request=ResumeDemandeSerializer, responses=ResumeGenereSerializer)
    @action(detail=True, methods=["post"], url_path="resume-genere")
    def resume_genere(self, request, pk=None):
        """Abstract drafted from the document's text (local model, checked; else extractive).
        Not saved: the verification screen fills the field and the user decides."""
        from .summary import summarize

        doc = self._editable()
        ask = ResumeDemandeSerializer(data=request.data)
        ask.is_valid(raise_exception=True)
        return Response(ResumeGenereSerializer(summarize(doc, ask.validated_data.get("langue") or doc.langue or "fr")).data)

    @extend_schema(request=None, responses=DocumentEditSerializer)
    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        self._require_admin()
        doc = self.get_object()
        if not doc.titre.strip():
            return Response({"detail": "Un titre est requis pour publier."}, status=400)
        if doc.statut not in (Document.Statut.A_VERIFIER, Document.Statut.RETIRE,
                              Document.Statut.PUBLIE):
            return Response({"detail": "Le document n'est pas prêt à être publié."}, status=400)
        doc.statut, doc.publie_le = Document.Statut.PUBLIE, timezone.now()
        doc.save(update_fields=["statut", "publie_le"])
        audit(request.user, "publish", doc, diff={"visibilite": doc.visibilite})
        return Response(DocumentEditSerializer(doc, context={"request": request}).data)

    @extend_schema(request=None, responses=DocumentEditSerializer)
    @action(detail=True, methods=["post"])
    def reprocess(self, request, pk=None):
        doc = self._editable()
        enqueue(doc, resume_step(doc))
        audit(request.user, "reprocess", doc)
        doc.refresh_from_db()
        return Response(DocumentEditSerializer(doc, context={"request": request}).data)

    def destroy(self, request, *args, **kwargs):
        """Withdraw (§24.3): the document leaves the index immediately, the record is kept."""
        self._require_admin()
        doc = self.get_object()
        doc.statut = Document.Statut.RETIRE
        doc.save(update_fields=["statut"])
        audit(request.user, "withdraw", doc)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(responses={200: FileLinkSerializer})
    @action(detail=True, methods=["get"])
    def file(self, request, pk=None):
        doc = self.get_object()  # 404 when not visible
        fichier = doc.fichier_courant
        if not can_download(request.user, doc) or fichier is None:
            raise PermissionDenied("Ce fichier n'est pas téléchargeable.")
        audit(request.user, "download", doc)
        name = f"{(doc.titre or 'document')[:80]}.pdf"
        return Response({"url": signed_url(fichier.chemin, request.user, filename=name)})

    @extend_schema(responses=DocumentListSerializer(many=True))
    @action(detail=True, methods=["get"], pagination_class=None, filter_backends=[])
    def similar(self, request, pk=None):
        """Top 5 by title + abstract vector (§26.6), visible documents only. Falls back to
        shared keywords and axes when vectors are off or missing."""
        doc = self.get_object()
        visible = searchable_documents(request.user).exclude(pk=doc.pk)
        ids = engine.similar_ids(doc, visible) if embeddings.enabled() else []
        if ids:
            by_id = {d.id: d for d in visible.filter(id__in=ids)
                     .prefetch_related("auteurs__membre", "axes__axe")}
            qs = [by_id[i] for i in ids if i in by_id]
        else:
            mots = list(doc.mots_cles.values_list("mot_cle_id", flat=True))
            axes = list(doc.axes.filter(valide=True).values_list("axe_id", flat=True))
            qs = (visible.filter(Q(mots_cles__mot_cle_id__in=mots)
                                 | Q(axes__axe_id__in=axes, axes__valide=True))
                  .annotate(n=Count("id")).order_by("-n", "-annee")
                  .prefetch_related("auteurs__membre", "axes__axe")[:5])
        return Response(DocumentListSerializer(qs, many=True, context={"request": request}).data)


PAGE_SIZES = (10, 20, 50)


class SearchView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        parameters=[OpenApiParameter(n, str, required=False) for n in
                    ("q", "mode", "type", "annee", "axe", "langue", "membre", "sort")]
        + [OpenApiParameter("page", int, required=False),
           OpenApiParameter("page_size", int, required=False)],
        responses=SearchResponseSerializer,
    )
    def get(self, request):
        p = request.query_params
        try:
            page = max(1, int(p.get("page", 1)))
            size = int(p.get("page_size", 20))
        except ValueError:
            page, size = 1, 20
        size = size if size in PAGE_SIZES else 20
        params = {k: p.get(k, "") for k in ("type", "annee", "axe", "langue", "membre")}
        result = engine.search(request.user, p.get("q", "")[:500], params=params,
                               sort=p.get("sort", ""), page=page, page_size=size,
                               mode=p.get("mode", ""))
        result["results"] = [{**r, "document": DocumentListSerializer(
            r["document"], context={"request": request}).data} for r in result["results"]]
        return Response(result)


class SuggestView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(parameters=[OpenApiParameter("q", str)], responses=SuggestResponseSerializer)
    def get(self, request):
        q = request.query_params.get("q", "").strip()[:100]
        if len(q) < 2:
            return Response({"suggestions": [], "vouliez_vous_dire": ""})
        docs = searchable_documents(request.user)
        out = [{"type": "titre", "libelle": d.titre, "document_id": d.id}
               for d in docs.filter(titre__icontains=q).only("id", "titre")[:5]]
        mots = (MotCle.objects.filter(libelle__icontains=q, documents__document__in=docs)
                .distinct().values_list("libelle", flat=True)[:5])
        out += [{"type": "mot_cle", "libelle": m, "document_id": None} for m in mots]
        auteurs = (DocumentAuteur.objects.filter(document__in=docs).filter(
            Q(membre__nom__icontains=q) | Q(membre__prenom__icontains=q)
            | Q(nom_externe__icontains=q)).select_related("membre")[:20])
        names = list(dict.fromkeys(a.nom_affiche for a in auteurs))[:5]
        out += [{"type": "auteur", "libelle": n, "document_id": None} for n in names]
        themes = AxeRecherche.objects.filter(intitule__icontains=q, actif=True)[:3]
        out += [{"type": "theme", "libelle": a.intitule, "document_id": None} for a in themes]
        return Response({"suggestions": out,
                         "vouliez_vous_dire": "" if out else engine.did_you_mean(request.user, q)})


class ThemesView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=ThemesResponseSerializer)
    def get(self, request):
        docs = searchable_documents(request.user)
        axes = []
        for axe in AxeRecherche.objects.filter(actif=True):
            linked = docs.filter(axes__axe=axe, axes__valide=True).distinct()
            axes.append({
                "slug": axe.slug, "intitule": axe.intitule, "description": axe.description,
                "nombre": linked.count(),
                "recents": list(linked.order_by("-annee", "-id").values("id", "titre", "annee")[:3]),
            })
        mots = (MotCle.objects.filter(documents__document__in=docs)
                .annotate(nombre=Count("documents__document", distinct=True))
                .order_by("-nombre", "libelle").values("libelle", "nombre")[:30])
        return Response({"axes": axes, "mots_cles": list(mots)})


class ExpertsView(APIView):
    """Who in the lab works on a topic: members ranked by their closest searchable document."""

    permission_classes = [permissions.AllowAny]

    @extend_schema(parameters=[OpenApiParameter("q", str, required=True)],
                   responses=ExpertSerializer(many=True))
    def get(self, request):
        from .experts import find_experts

        q = request.query_params.get("q", "").strip()[:200]
        return Response(ExpertSerializer(find_experts(request.user, q), many=True).data)


class AskView(APIView):
    """Questions-réponses on the public corpus (§26.7). Off until the super-admin enables it."""

    permission_classes = [permissions.AllowAny]
    throttle_scope = "qa"

    def get_throttles(self):
        from rest_framework.throttling import ScopedRateThrottle

        return [ScopedRateThrottle()]

    @extend_schema(request=AskRequestSerializer, responses=AskResponseSerializer)
    def post(self, request):
        from apps.core.models import SiteSettings

        from . import qa

        if not SiteSettings.load().qa_active:
            raise PermissionDenied("Les questions-réponses ne sont pas activées.")
        ser = AskRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        return Response(qa.answer(v["question"], v.get("historique") or []))
