"""Back-office dashboard (§4.3.1): live counts, pending validations, upcoming events, changes."""

from django.db.models import Count, Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.events.models import Evenement
from apps.lab.models import Encadrement, Membre
from apps.publications.models import Publication, WorkflowStatut

from .models import AuditLog

ITEM_FIELDS = {
    "id": serializers.IntegerField(), "titre": serializers.CharField(),
    "statut": serializers.CharField(), "date": serializers.CharField(),
    "detail": serializers.CharField(allow_blank=True),
}


def Item(**kw):
    return inline_serializer("DashboardItem", ITEM_FIELDS, **kw)



class DashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=inline_serializer("Dashboard", {
        "publications_par_type": serializers.DictField(child=serializers.IntegerField()),
        "membres_par_categorie": serializers.DictField(child=serializers.IntegerField()),
        "theses_en_cours": serializers.IntegerField(),
        "theses_en_depassement": Item(many=True),
        "a_valider": Item(many=True),
        "mes_brouillons": Item(many=True),
        "evenements_a_venir": Item(many=True),
        "dernieres_modifications": Item(many=True),
    }))
    def get(self, request):
        user = request.user
        pubs = Publication.objects.filter(statut__in=[WorkflowStatut.VALIDE,
                                                      WorkflowStatut.VERROUILLE])
        def item(id_, titre, statut, date, detail=""):
            return {"id": id_, "titre": titre, "statut": statut,
                    "date": date.isoformat() if date else "", "detail": detail}

        theses = (Encadrement.objects.filter(type="THESE", statut="EN_COURS")
                  .select_related("etudiant").order_by("annee_premiere_inscription"))
        if not user.is_admin:
            theses = theses.filter(encadrants=user.membre_id).distinct() if user.membre_id else []
        data = {
            "publications_par_type": dict(pubs.values_list("type").annotate(n=Count("id"))),
            "membres_par_categorie": dict(Membre.objects.filter(statut="ACTIF")
                                          .values_list("categorie").annotate(n=Count("id"))),
            "theses_en_cours": Encadrement.objects.filter(type="THESE", statut="EN_COURS").count(),
            # Theses past their nominal length: admins see all, supervisors see their own.
            "theses_en_depassement": [
                item(e.id, e.etudiant.nom_complet, str(e.annee_en_cours), None, e.sujet)
                for e in theses if e.depassement
            ],
            "a_valider": [],
            "dernieres_modifications": [],
            "evenements_a_venir": [
                item(e.id, e.titre, e.get_type_display(), e.date_debut, e.lieu)
                for e in Evenement.objects.filter(date_debut__gte=timezone.now())
                .order_by("date_debut")[:5]
            ],
            "mes_brouillons": [
                item(p.id, p.titre, p.statut, p.modifie_le, p.motif_rejet)
                for p in Publication.objects.filter(
                    Q(cree_par=user) | Q(auteurs__membre=user.membre_id),
                    statut=WorkflowStatut.BROUILLON,
                ).distinct().order_by("-modifie_le")[:10]
            ] if user.membre_id or not user.is_admin else [],
        }
        if user.is_admin:
            data["a_valider"] = [
                item(p.id, p.titre, p.statut, p.modifie_le, p.cree_par.email if p.cree_par else "")
                for p in Publication.objects.filter(statut=WorkflowStatut.SOUMIS)
                .select_related("cree_par").order_by("modifie_le")[:20]
            ]
            data["dernieres_modifications"] = [
                item(a.id, a.display_label, a.action, a.created_at,
                     a.user.email if a.user else "")
                for a in AuditLog.objects.select_related("user")[:10]
            ]
        return Response(data)
