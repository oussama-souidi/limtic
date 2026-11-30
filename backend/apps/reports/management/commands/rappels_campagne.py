"""E-mail reminders 14, 7 and 1 days before the entry deadline (§16.1, RA-17).

Run once a day (cron, or the worker loop): `python manage.py rappels_campagne`.
"""

from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import User
from apps.publications.models import Publication, WorkflowStatut
from apps.reports.models import Campagne

DELAIS = (14, 7, 1)


class Command(BaseCommand):
    help = "Send deadline reminders to researchers with drafts or nothing declared."

    def handle(self, *args, **opts):
        today = timezone.localdate()
        sent = 0
        for c in Campagne.objects.filter(statut=Campagne.Statut.SAISIE_OUVERTE,
                                         date_echeance__isnull=False):
            jours = (c.date_echeance - today).days
            if jours not in DELAIS:
                continue
            for user in User.objects.filter(role=User.Role.CHERCHEUR, is_active=True,
                                            membre__isnull=False):
                pubs = Publication.objects.filter(
                    Q(cree_par=user) | Q(auteurs__membre=user.membre_id), annee=c.annee
                ).distinct()
                brouillons = pubs.filter(statut=WorkflowStatut.BROUILLON).count()
                if pubs.exists() and not brouillons:
                    continue
                motif = (f"{brouillons} brouillon(s) non soumis" if brouillons
                         else "aucune production déclarée")
                send_mail(
                    f"Rapport d'activité {c.annee} : échéance dans {jours} jour(s)",
                    f"Bonjour,\n\nLa saisie du rapport d'activité {c.annee} se termine le "
                    f"{c.date_echeance:%d/%m/%Y}. Votre espace indique : {motif}.\n",
                    None, [user.email],
                )
                sent += 1
        self.stdout.write(f"{sent} rappel(s) envoyé(s).")
