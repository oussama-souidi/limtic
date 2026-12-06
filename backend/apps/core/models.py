import re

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

    @property
    def display_label(self) -> str:
        """Rows logged before a model had __str__ hold "Model object (1)": show "Model #1".
        The log is append-only, so stored labels are never rewritten."""
        label = self.label or self.entity
        if re.fullmatch(r"\w+ object \(\w+\)", label):
            return f"{self.entity.split('.')[-1]} #{self.entity_id}"
        return label

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.user} {self.action} {self.entity}"


class SiteSettings(models.Model):
    """Global site parameters (§4.3.6). Singleton: always use `SiteSettings.load()`."""

    nom_labo = models.CharField(max_length=60, default="LIMTIC")
    nom_complet = models.CharField(
        max_length=255,
        default="Laboratoire d'Informatique, Modélisation et Traitement de l'Information et de "
        "la Connaissance",
    )
    logo = models.ImageField(upload_to="site/", blank=True)
    couleur_primaire = models.CharField(max_length=7, blank=True, help_text="#RRGGBB (optionnel)")
    seo_titre = models.CharField(max_length=120, blank=True)
    seo_description = models.CharField(max_length=300, blank=True)
    seo_mots_cles = models.CharField(max_length=300, blank=True)
    adresse = models.TextField(blank=True, default="Institut Supérieur d'Informatique, Ariana")
    telephone = models.CharField(max_length=40, blank=True)
    email_contact = models.EmailField(blank=True)
    site_web = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    # §26.7: questions-réponses on the public corpus, switched on by the super-admin.
    qa_active = models.BooleanField("questions-réponses activées", default=False)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "paramètres du site"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]

    def __str__(self):
        return self.nom_labo
