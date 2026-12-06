"""Best-effort notification e-mails (replaces the deprecated `fail_silently=True`)."""
import logging

from django.conf import settings
from django.core.mail import send_mail

log = logging.getLogger(__name__)


def notify(subject: str, body: str, to: list[str]) -> bool:
    """Send, but never fail the caller: the data is already saved, the e-mail is a courtesy."""
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, to)
        return True
    except OSError:  # smtplib errors and connection failures
        log.warning("E-mail not sent to %s: %s", to, subject, exc_info=True)
        return False
