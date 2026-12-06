from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User
from apps.core.audit import audit


class Command(BaseCommand):
    help = "Turn off two-step login for an account (lost phone). Run on the server only."

    def add_arguments(self, parser):
        parser.add_argument("email")

    def handle(self, email, **opts):
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            raise CommandError(f"Aucun compte {email}.")
        user.totp_active = False
        user.set_totp_secret("")
        user.save(update_fields=["totp_active", "totp_secret_chiffre"])
        audit(None, "2fa_off", user)
        self.stdout.write(self.style.SUCCESS(f"Double authentification désactivée pour {email}."))
