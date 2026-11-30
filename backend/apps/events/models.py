from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Evenement(models.Model):
    class Type(models.TextChoices):
        CONFERENCE = "CONFERENCE", "Conférence"
        JOURNEE = "JOURNEE", "Journée de recherche"
        SEMINAIRE = "SEMINAIRE", "Séminaire"
        ATELIER = "ATELIER", "Atelier"

    titre = models.CharField(max_length=300)
    slug = models.SlugField(max_length=300, unique=True)
    type = models.CharField(max_length=12, choices=Type.choices)
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField(null=True, blank=True)
    lieu = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True, help_text="HTML (éditeur riche)")
    programme = models.TextField(blank=True, help_text="HTML")
    programme_pdf = models.FileField(upload_to="evenements/programmes/", blank=True)
    image = models.ImageField(upload_to="evenements/", blank=True)
    # Part 2, F15
    organise_par_labo = models.BooleanField(default=True)
    organisateurs = models.CharField(max_length=255, default="LIMTIC")

    class Meta:
        ordering = ["-date_debut"]
        verbose_name = "événement"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.titre)[:280] or "evenement"
            slug, i = base, 2
            while Evenement.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, i = f"{base}-{i}", i + 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def statut(self):
        """Derived from dates (§3.8, §4.3.4): no stored status to drift."""
        now = timezone.now()
        fin = self.date_fin or self.date_debut
        if now < self.date_debut:
            return "A_VENIR"
        return "EN_COURS" if now <= fin else "TERMINE"

    def __str__(self):
        return self.titre


class Photo(models.Model):
    evenement = models.ForeignKey(Evenement, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="evenements/photos/")
    legende = models.CharField(max_length=255, blank=True)
    ordre = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordre"]


class Intervenant(models.Model):
    evenement = models.ForeignKey(Evenement, on_delete=models.CASCADE, related_name="intervenants")
    nom = models.CharField(max_length=255)
    affiliation = models.CharField(max_length=255, blank=True)
    titre_intervention = models.CharField(max_length=500, blank=True)
