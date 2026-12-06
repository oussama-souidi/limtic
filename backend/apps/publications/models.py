from django.conf import settings
from django.db import models


class WorkflowStatut(models.TextChoices):
    """Shared by Part 1 moderation (§4.3.3) and Part 2 records (§16.2)."""

    BROUILLON = "BROUILLON", "Brouillon"
    SOUMIS = "SOUMIS", "Soumis"
    VALIDE = "VALIDE", "Validé / publié"
    VERROUILLE = "VERROUILLE", "Verrouillé"


# Statuses shown on the public site: a closed campaign locks validated records, they stay public.
PUBLIC_STATUTS = [WorkflowStatut.VALIDE, WorkflowStatut.VERROUILLE]


class Venue(models.Model):
    class Type(models.TextChoices):
        JOURNAL = "JOURNAL", "Journal"
        CONFERENCE = "CONFERENCE", "Conférence"

    type = models.CharField(max_length=12, choices=Type.choices)
    nom = models.CharField(max_length=500)
    acronyme = models.CharField(max_length=40, blank=True)
    issn = models.CharField(max_length=20, blank=True)
    facteur_impact = models.DecimalField(max_digits=7, decimal_places=3, null=True, blank=True)
    quartile = models.CharField(max_length=2, blank=True, help_text="Q1–Q4 (Scimago)")
    snip = models.DecimalField(max_digits=7, decimal_places=3, null=True, blank=True)
    classement_core = models.CharField(max_length=3, blank=True, help_text="A*, A, B, C")

    class Meta:
        ordering = ["nom"]
        unique_together = [("type", "nom")]

    def __str__(self):
        return self.acronyme or self.nom


class MotCle(models.Model):
    libelle = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["libelle"]

    def __str__(self):
        return self.libelle


class Publication(models.Model):
    class Type(models.TextChoices):
        JOURNAL = "JOURNAL", "Article de journal"
        CONF_INT = "CONF_INT", "Conférence internationale"
        CONF_NAT = "CONF_NAT", "Conférence nationale"
        CHAPITRE = "CHAPITRE", "Chapitre d'ouvrage"
        OUVRAGE = "OUVRAGE", "Ouvrage scientifique"
        RAPPORT = "RAPPORT", "Rapport technique"

    class Indexation(models.TextChoices):
        WOS_JCR = "WOS_JCR", "WOS / JCR"
        SCOPUS = "SCOPUS", "Scopus"
        AUTRE = "AUTRE", "Autre"
        AUCUNE = "AUCUNE", "Aucune"

    type = models.CharField(max_length=10, choices=Type.choices)
    titre = models.CharField(max_length=700)
    annee = models.PositiveIntegerField(db_index=True)
    resume = models.TextField(blank=True)
    doi = models.CharField(max_length=255, unique=True, null=True, blank=True)
    url = models.URLField(blank=True)
    venue = models.ForeignKey(
        Venue, null=True, blank=True, on_delete=models.PROTECT, related_name="publications"
    )
    # Type-specific fields (§3.7.1)
    volume = models.CharField(max_length=30, blank=True)
    numero = models.CharField(max_length=30, blank=True)
    pages = models.CharField(max_length=30, blank=True)
    lieu = models.CharField(max_length=255, blank=True)
    editeur = models.CharField(max_length=255, blank=True)
    titre_ouvrage = models.CharField(max_length=500, blank=True)
    isbn = models.CharField(max_length=20, blank=True)
    numero_rapport = models.CharField(max_length=60, blank=True)
    institution = models.CharField(max_length=255, blank=True)

    classement = models.CharField(max_length=4, blank=True, help_text="Q1–Q4, A*, A, B, C")
    source_classement = models.CharField(max_length=40, blank=True)
    indexation = models.CharField(max_length=10, choices=Indexation.choices, blank=True)
    est_impactee = models.BooleanField(default=False)  # Part 2, F7
    citations = models.PositiveIntegerField(null=True, blank=True)
    featured = models.BooleanField(default=False)

    axes = models.ManyToManyField("lab.AxeRecherche", blank=True, related_name="publications")
    mots_cles = models.ManyToManyField(MotCle, blank=True, related_name="publications")
    # Part 3 (§28): the PDF lives in documents.Document, which points here with
    # `publication = OneToOneField(Publication, related_name="document")`. Defined on Dev B's side
    # so this app needs no migration for it.

    statut = models.CharField(
        max_length=12, choices=WorkflowStatut.choices, default=WorkflowStatut.BROUILLON
    )
    motif_rejet = models.TextField(blank=True)
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    valide_le = models.DateTimeField(null=True, blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-annee", "titre"]
        indexes = [models.Index(fields=["statut", "annee"])]

    def __str__(self):
        return self.titre


class PublicationAuteur(models.Model):
    """Ordered author list: an internal member or a free-text external author."""

    publication = models.ForeignKey(Publication, on_delete=models.CASCADE, related_name="auteurs")
    ordre = models.PositiveSmallIntegerField()
    membre = models.ForeignKey(
        "lab.Membre", null=True, blank=True, on_delete=models.PROTECT, related_name="auteurs_pub"
    )
    nom_externe = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["ordre"]
        unique_together = [("publication", "ordre")]
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(membre__isnull=False) & models.Q(nom_externe=""))
                | (models.Q(membre__isnull=True) & ~models.Q(nom_externe="")),
                name="auteur_interne_xor_externe",
            )
        ]

    def __str__(self):
        return str(self.membre) if self.membre_id else self.nom_externe
