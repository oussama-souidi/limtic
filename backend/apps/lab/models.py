import hashlib
import hmac

from cryptography.fernet import Fernet
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.validators import RegexValidator
from django.db import models
from django.utils.text import slugify


def _fernet():
    if not settings.CIN_ENCRYPTION_KEY:
        raise ImproperlyConfigured("CIN_ENCRYPTION_KEY is not set.")
    return Fernet(settings.CIN_ENCRYPTION_KEY)


cin_validator = RegexValidator(r"^\d{8}$", "Le CIN doit contenir exactement 8 chiffres.")


class Etablissement(models.Model):
    nom = models.CharField(max_length=255, unique=True)
    universite = models.CharField(max_length=255)
    ville = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class AxeRecherche(models.Model):
    intitule = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    # Part 3: text used for automatic document classification (§28).
    description_pour_classement = models.TextField(blank=True)
    responsables = models.ManyToManyField("Membre", blank=True, related_name="axes_responsable")
    actif = models.BooleanField(default=True)
    ordre = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordre", "intitule"]
        verbose_name = "axe de recherche"
        verbose_name_plural = "axes de recherche"

    def save(self, *args, **kwargs):
        self.slug = self.slug or slugify(self.intitule)[:255]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.intitule


class Membre(models.Model):
    """Any person of the lab: permanent researcher, assistant-grade staff, PhD or master student."""

    class Categorie(models.TextChoices):
        ENSEIGNANT_CHERCHEUR = "ENSEIGNANT_CHERCHEUR", "Enseignant-chercheur permanent"
        CADRE_ASSIMILE = "CADRE_ASSIMILE", "Cadre équivalent assistant"
        DOCTORANT = "DOCTORANT", "Doctorant"
        MASTERIEN = "MASTERIEN", "Étudiant en mastère de recherche"

    class Grade(models.TextChoices):
        PES = "PES", "Professeur d'Enseignement Supérieur"
        MC = "MC", "Maître de Conférences"
        MT = "MT", "Maître Technologue"
        MA = "MA", "Maître Assistant"
        TECHNOLOGUE = "TECHNOLOGUE", "Technologue"
        ASSISTANT_TECHNOLOGUE = "ASSISTANT_TECHNOLOGUE", "Assistant Technologue"
        ASSISTANT = "ASSISTANT", "Assistant"
        AUTRE = "AUTRE", "Autre"

    class Statut(models.TextChoices):
        ACTIF = "ACTIF", "Actif"
        RETRAITE = "RETRAITE", "Retraité"
        PARTI = "PARTI", "Parti"

    nom = models.CharField(max_length=120)
    prenom = models.CharField(max_length=120)
    slug = models.SlugField(max_length=255, unique=True)
    categorie = models.CharField(max_length=30, choices=Categorie.choices)
    grade = models.CharField(max_length=30, choices=Grade.choices, blank=True)
    specialite = models.CharField(max_length=255, blank=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.ACTIF)
    est_directeur = models.BooleanField(default=False)

    photo = models.ImageField(upload_to="membres/", blank=True)
    email = models.EmailField(blank=True)
    telephone = models.CharField(max_length=30, blank=True)
    bureau = models.CharField(max_length=60, blank=True)
    biographie = models.TextField(blank=True)
    mot_du_directeur = models.TextField(blank=True, help_text="HTML, page du directeur uniquement.")

    orcid = models.CharField(max_length=40, blank=True)
    google_scholar_url = models.URLField(blank=True)
    researchgate_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)

    axes = models.ManyToManyField(AxeRecherche, blank=True, related_name="membres")
    etablissement = models.ForeignKey(
        Etablissement, null=True, blank=True, on_delete=models.SET_NULL, related_name="membres"
    )
    date_entree = models.DateField(null=True, blank=True)
    date_sortie = models.DateField(null=True, blank=True)

    # CIN (RA-08): encrypted at rest; HMAC hash for uniqueness. Never in public serializers.
    cin_chiffre = models.TextField(blank=True, editable=False)
    cin_hash = models.CharField(max_length=64, null=True, blank=True, unique=True, editable=False)

    cree_le = models.DateTimeField(auto_now_add=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nom", "prenom"]

    def __str__(self):
        return f"{self.nom.upper()} {self.prenom}"

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.prenom}-{self.nom}")[:240] or "membre"
            slug, i = base, 2
            while Membre.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, i = f"{base}-{i}", i + 1
            self.slug = slug
        super().save(*args, **kwargs)

    @staticmethod
    def hash_cin(cin: str) -> str:
        return hmac.new(settings.CIN_ENCRYPTION_KEY.encode(), cin.encode(), hashlib.sha256).hexdigest()

    def set_cin(self, cin: str | None):
        if not cin:
            self.cin_chiffre, self.cin_hash = "", None
            return
        cin_validator(cin)
        self.cin_chiffre = _fernet().encrypt(cin.encode()).decode()
        self.cin_hash = self.hash_cin(cin)

    @property
    def cin(self) -> str:
        return _fernet().decrypt(self.cin_chiffre.encode()).decode() if self.cin_chiffre else ""


class Encadrement(models.Model):
    """Thesis (doctorant) or research-master enrolment, with its supervisors (§3.4, §3.5, F4, F6)."""

    class Type(models.TextChoices):
        THESE = "THESE", "Thèse de doctorat"
        MASTERE = "MASTERE", "Mastère de recherche"

    class Statut(models.TextChoices):
        EN_COURS = "EN_COURS", "En cours"
        SOUTENU = "SOUTENU", "Soutenu / diplômé"
        ABANDON = "ABANDON", "Abandon"

    etudiant = models.ForeignKey(Membre, on_delete=models.CASCADE, related_name="inscriptions")
    type = models.CharField(max_length=10, choices=Type.choices)
    sujet = models.CharField(max_length=500)
    # Final title of the thesis / dissertation once defended (F13 / F14).
    titre = models.CharField(max_length=500, blank=True)
    encadrants = models.ManyToManyField(Membre, related_name="encadrements")
    annee_premiere_inscription = models.PositiveIntegerField()
    promotion = models.CharField(max_length=20, blank=True, help_text="Ex. 2025-2026 (mastère).")
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.EN_COURS)
    date_soutenance = models.DateField(null=True, blank=True)
    mention = models.CharField(max_length=60, blank=True)

    class Meta:
        ordering = ["-annee_premiere_inscription"]

    # Nominal length of a doctorate; past it the thesis is flagged on the dashboard.
    DUREE_THESE = 3

    def __str__(self):
        return f"{self.get_type_display()} — {self.etudiant}"

    @property
    def annee_en_cours(self) -> int | None:
        """Year of study (1st, 2nd…) of an ongoing enrolment; academic years start in September."""
        if self.statut != self.Statut.EN_COURS or not self.annee_premiere_inscription:
            return None
        from django.utils import timezone

        today = timezone.localdate()
        return today.year - self.annee_premiere_inscription + (1 if today.month >= 9 else 0)

    @property
    def depassement(self) -> bool:
        return self.type == self.Type.THESE and (self.annee_en_cours or 0) > self.DUREE_THESE
