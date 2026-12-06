"""Back-office dashboard (§4.3.1): live counts, pending validations, upcoming events, changes."""

from django.db.models import Count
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
    "type": serializers.CharField(allow_blank=True),
    "lien": serializers.CharField(allow_blank=True),
}
# Routine reads and sign-ins stay in the audit log but are noise on the dashboard.
QUIET_ACTIONS = ["login", "download", "export", "docx"]


def Item(**kw):
    return inline_serializer("DashboardItem", ITEM_FIELDS, **kw)



def _authors(pub) -> str:
    return ", ".join(str(a) for a in pub.auteurs.all())


def _campagne():
    """The campaign people are working on: open entry first, then review, then preparation."""
    from apps.reports.models import Campagne

    for st in (Campagne.Statut.SAISIE_OUVERTE, Campagne.Statut.REVUE, Campagne.Statut.PREPARATION):
        c = Campagne.objects.filter(statut=st).order_by("-annee").first()
        if c:
            return {"annee": c.annee, "statut": c.statut, "statut_label": c.get_statut_display(),
                    "date_echeance": c.date_echeance.isoformat() if c.date_echeance else ""}
    return None


def _fiche_models():
    from apps.reports.models import Brevet, Habilitation, ObtentionVegetale, Projet

    return [(Brevet, "brevets"), (ObtentionVegetale, "obtentions"),
            (Habilitation, "habilitations"), (Projet, "projets")]


class DashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=inline_serializer("Dashboard", {
        "publications_par_type": serializers.DictField(child=serializers.IntegerField()),
        "membres_par_categorie": serializers.DictField(child=serializers.IntegerField()),
        "theses_en_cours": serializers.IntegerField(),
        "theses_en_depassement": Item(many=True),
        "a_valider": Item(many=True),
        "mes_elements": Item(many=True),
        "mes_compteurs": serializers.DictField(child=serializers.IntegerField()),
        "campagne": inline_serializer("DashboardCampagne", {
            "annee": serializers.IntegerField(), "statut": serializers.CharField(),
            "statut_label": serializers.CharField(), "date_echeance": serializers.CharField(allow_blank=True),
        }, allow_null=True),
        "evenements_a_venir": Item(many=True),
        "dernieres_modifications": Item(many=True),
    }))
    def get(self, request):
        user = request.user
        pubs = Publication.objects.filter(statut__in=[WorkflowStatut.VALIDE,
                                                      WorkflowStatut.VERROUILLE])
        def item(id_, titre, statut, date, detail="", type_="", lien=""):
            return {"id": id_, "titre": titre, "statut": statut,
                    "date": date.isoformat() if date else "", "detail": detail,
                    "type": type_, "lien": lien}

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
            "mes_elements": self._mine(user, item),
            "mes_compteurs": self._my_counts(user),
            "campagne": _campagne(),
        }
        if user.is_admin:
            from apps.documents.models import Document

            queue = [
                item(p.id, p.titre, p.statut, p.modifie_le,
                     " · ".join(filter(None, [_authors(p), p.cree_par.email if p.cree_par else ""])),
                     "publication", f"/espace/publications/{p.id}")
                for p in Publication.objects.filter(statut=WorkflowStatut.SOUMIS)
                .select_related("cree_par").prefetch_related("auteurs__membre").order_by("modifie_le")[:20]
            ]
            queue += [
                item(d.id, str(d), d.statut, d.modifie_le, d.get_type_display(),
                     "document", f"/espace/documents/{d.id}/verifier")
                for d in Document.objects.filter(statut=Document.Statut.A_VERIFIER).order_by("id")[:20]
            ]
            for model, kind in _fiche_models():
                queue += [
                    item(f.id, str(f), f.statut, f.modifie_le, str(f.annee), "fiche",
                         f"/espace/rapports/{f.annee}?onglet=records&fiche={kind}")
                    for f in model.objects.filter(statut=WorkflowStatut.SOUMIS).order_by("modifie_le")[:20]
                ]
            data["a_valider"] = queue
            data["dernieres_modifications"] = [
                item(a.id, a.display_label, a.action, a.created_at,
                     a.user.email if a.user else "")
                for a in AuditLog.objects.select_related("user")
                .exclude(action__in=QUIET_ACTIONS)[:10]
            ]
        return Response(data)

    @staticmethod
    def _mine(user, item):
        """What this user has to act on: drafts, returned items, documents waiting for checks."""
        if user.role == user.Role.MEMBRE or (not user.membre_id and user.is_admin):
            return []
        from apps.documents.access import owner_q
        from apps.documents.models import Document
        from apps.publications.gestion import own_publications_q

        out = [
            item(p.id, p.titre, p.statut, p.modifie_le, p.motif_rejet, "publication",
                 f"/espace/publications/{p.id}")
            for p in Publication.objects.filter(
                own_publications_q(user),
                statut__in=[WorkflowStatut.BROUILLON, WorkflowStatut.SOUMIS],
            ).distinct().order_by("-modifie_le")[:10]
        ]
        out += [
            item(d.id, str(d), d.statut, d.modifie_le, "", "document",
                 f"/espace/documents/{d.id}/verifier")
            for d in Document.objects.filter(owner_q(user), statut__in=[
                Document.Statut.A_VERIFIER, Document.Statut.ECHEC])[:10]
        ]
        for model, kind in _fiche_models():
            out += [
                item(f.id, str(f), f.statut, f.modifie_le, f.motif_rejet, "fiche",
                     f"/espace/mes-fiches?onglet={kind}")
                for f in model.objects.filter(cree_par=user, statut=WorkflowStatut.BROUILLON)[:10]
            ]
        return out

    @staticmethod
    def _my_counts(user) -> dict:
        if not user.membre_id:
            return {}
        mine = Publication.objects.filter(auteurs__membre=user.membre_id).distinct()
        return {
            "publications_validees": mine.filter(statut__in=[WorkflowStatut.VALIDE,
                                                             WorkflowStatut.VERROUILLE]).count(),
            "publications_en_attente": mine.filter(statut__in=[WorkflowStatut.BROUILLON,
                                                               WorkflowStatut.SOUMIS]).count(),
            "encadrements_en_cours": Encadrement.objects.filter(encadrants=user.membre_id,
                                                                statut="EN_COURS").count(),
        }
