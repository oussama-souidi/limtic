from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Audit trail of critical actions (§4.1, §18, §30.2). Written only through `apps.core.audit`."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    action = models.CharField(max_length=40, db_index=True)  # create, update, delete, download…
    entity = models.CharField(max_length=80, db_index=True)  # "lab.Membre"
    entity_id = models.CharField(max_length=64, blank=True)
    label = models.CharField(max_length=255, blank=True)  # str(obj) at the time of the action
    diff = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.user} {self.action} {self.entity}"
