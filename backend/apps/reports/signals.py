"""Part 2 listens to Part 1 events (§15.5)."""

from django.dispatch import receiver

from apps.lab.gestion import encadrement_soutenu


@receiver(encadrement_soutenu)
def prefill_defence_record(sender, instance, **kwargs):
    """A defended thesis / master is the F13 / F14 record itself: year of first enrolment,
    subject and supervisors are already on it. Pre-fill the final title from the subject so
    the record is complete; the supervisor corrects it if the title changed."""
    if not instance.titre:
        instance.titre = instance.sujet
        instance.save(update_fields=["titre"])
