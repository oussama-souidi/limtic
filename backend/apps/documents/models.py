"""Part 3 (§28): documents, their files, extracted passages, the processing queue and query logs.

The BM25 indexes (pg_search) on `Document` and `Passage`, and their `embedding` vector columns
(pgvector, see `embeddings.py`), are created by raw SQL in migrations: the ORM never maps them.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone

PIPELINE_VERSION = "1.1"


class Visibilite(models.TextChoices):
    PUBLIC = "PUBLIC", "Public"
    PUBLIC_RESUME = "PUBLIC_RESUME", "Public – résumé seul"
    INTERNE = "INTERNE", "Interne"
    PRIVE = "PRIVE", "Privé / embargo"


class Document(models.Model):
    class Type(models.TextChoices):
        ARTICLE = "ARTICLE", "Article de journal ou de conférence"
        CHAPITRE = "CHAPITRE", "Chapitre d'ouvrage"
        THESE = "THESE", "Thèse de doctorat"
        MASTERE = "MASTERE", "Mémoire de mastère de recherche"
        RAPPORT = "RAPPORT", "Rapport technique"

    class Statut(models.TextChoices):
        TELEVERSE = "TELEVERSE", "Téléversé"
        EN_TRAITEMENT = "EN_TRAITEMENT", "En traitement"
        A_VERIFIER = "A_VERIFIER", "À vérifier"
        PUBLIE = "PUBLIE", "Publié"
        ECHEC = "ECHEC", "Échec de traitement"
        RETIRE = "RETIRE", "Retiré"

    class OrigineResume(models.TextChoices):
        AUTEUR = "AUTEUR", "Résumé de l'auteur"
        AUTO = "AUTO", "Résumé automatique (extractif)"
        AUCUN = "AUCUN", "Aucun"

    type = models.CharField(max_length=10, choices=Type.choices, default=Type.ARTICLE)
    titre = models.CharField(max_length=700, blank=True)
    langue = models.CharField(max_length=5, blank=True)  # ISO 639-1: fr, en, ar
    annee = models.PositiveIntegerField(null=True, blank=True)
    doi = models.CharField(max_length=255, blank=True)
    visibilite = models.CharField(
        max_length=15, choices=Visibilite.choices, default=Visibilite.PRIVE
    )
    # Level applied automatically when the embargo ends (§23.2).
    visibilite_apres_embargo = models.CharField(
        max_length=15, choices=Visibilite.choices, blank=True
    )
    date_fin_embargo = models.DateField(null=True, blank=True)
    statut = models.CharField(max_length=15, choices=Statut.choices, default=Statut.TELEVERSE)
    message_erreur = models.TextField(blank=True)

    resume_auteur_fr = models.TextField(blank=True)
    resume_auteur_en = models.TextField(blank=True)
    resume_auto = models.TextField(blank=True)
    origine_resume = models.CharField(
        max_length=6, choices=OrigineResume.choices, default=OrigineResume.AUCUN
    )
    nb_pages = models.PositiveIntegerField(null=True, blank=True)
    attestation_droits = models.BooleanField(default=False)
    attestation_le = models.DateTimeField(null=True, blank=True)
    version_pipeline = models.CharField(max_length=20, blank=True)
    # Extraction confidence per field: {"titre": "vert"|"orange"|"rouge", ...} (§25.3).
    confiance = models.JSONField(default=dict, blank=True)

    publication = models.OneToOneField(
        "publications.Publication", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="document",
    )
    encadrement = models.ForeignKey(
        "lab.Encadrement", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="documents",
    )

    # Extracted text, used only for indexing — never serialized by any API.
    texte = models.TextField(blank=True, editable=False)
    bibliographie = models.TextField(blank=True, editable=False)
    pages = models.JSONField(default=list, blank=True, editable=False)
    # Denormalised for the BM25 index; refreshed by `refresh_search_fields()`.
    auteurs_texte = models.TextField(blank=True, editable=False)
    mots_cles_texte = models.TextField(blank=True, editable=False)

    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="documents_crees",
    )
    cree_le = models.DateTimeField(auto_now_add=True)
    modifie_le = models.DateTimeField(auto_now=True)
    publie_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-cree_le"]
        indexes = [models.Index(fields=["statut", "visibilite"])]

    def __str__(self):
        return self.titre or f"Document #{self.pk}"

    @property
    def fichier_courant(self):
        return self.fichiers.filter(est_courant=True).first()

    def refresh_search_fields(self, save=True):
        """Copy authors and keywords into the text columns indexed by BM25."""
        self.auteurs_texte = " ; ".join(a.nom_affiche for a in self.auteurs.all())
        self.mots_cles_texte = " ; ".join(
            self.mots_cles.values_list("mot_cle__libelle", flat=True)
        )
        if save:
            Document.objects.filter(pk=self.pk).update(
                auteurs_texte=self.auteurs_texte, mots_cles_texte=self.mots_cles_texte
            )


class DocumentFichier(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="fichiers")
    version = models.PositiveIntegerField(default=1)
    chemin = models.CharField(max_length=500, help_text="Relatif à PRIVATE_ROOT.")
    nom_original = models.CharField(max_length=255, blank=True)
    format = models.CharField(max_length=10, default="pdf")
    taille_octets = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64, db_index=True)
    est_courant = models.BooleanField(default=True)
    televerse_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    televerse_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version"]


class DocumentAuteur(models.Model):
    class Role(models.TextChoices):
        AUTEUR = "AUTEUR", "Auteur"
        DIRECTEUR = "DIRECTEUR", "Directeur"
        ENCADRANT = "ENCADRANT", "Encadrant"

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="auteurs")
    ordre = models.PositiveSmallIntegerField(default=0)
    membre = models.ForeignKey(
        "lab.Membre", null=True, blank=True, on_delete=models.SET_NULL, related_name="documents"
    )
    nom_externe = models.CharField(max_length=255, blank=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.AUTEUR)

    class Meta:
        ordering = ["ordre"]

    @property
    def nom_affiche(self):
        return self.membre.nom_complet if self.membre_id else self.nom_externe

    def __str__(self):
        return self.nom_affiche


class DocumentMotCle(models.Model):
    class Origine(models.TextChoices):
        AUTEUR = "AUTEUR", "Auteur"
        AUTO = "AUTO", "Automatique"
        MANUEL = "MANUEL", "Manuel"

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="mots_cles")
    mot_cle = models.ForeignKey(
        "publications.MotCle", on_delete=models.CASCADE, related_name="documents"
    )
    origine = models.CharField(max_length=6, choices=Origine.choices, default=Origine.AUTEUR)
    score = models.FloatField(null=True, blank=True)

    class Meta:
        unique_together = [("document", "mot_cle")]


class DocumentAxe(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="axes")
    axe = models.ForeignKey("lab.AxeRecherche", on_delete=models.CASCADE, related_name="documents")
    score = models.FloatField(null=True, blank=True)
    valide = models.BooleanField(default=False)

    class Meta:
        unique_together = [("document", "axe")]


class Passage(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="passages")
    ordre = models.PositiveIntegerField()
    section = models.CharField(max_length=255, blank=True)
    page_debut = models.PositiveIntegerField()
    page_fin = models.PositiveIntegerField()
    langue = models.CharField(max_length=5, blank=True)
    texte = models.TextField()

    class Meta:
        ordering = ["document", "ordre"]


class TraitementJob(models.Model):
    """One row per pipeline step: the queue item and its log line (§25.8)."""

    class Etape(models.TextChoices):
        EXTRACTION = "EXTRACTION", "Extraction du texte"
        METADONNEES = "METADONNEES", "Métadonnées et résumé"
        PASSAGES = "PASSAGES", "Découpage en passages"
        VECTEURS = "VECTEURS", "Vecteurs et enrichissement"

    class Statut(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente"
        EN_COURS = "EN_COURS", "En cours"
        TERMINE = "TERMINE", "Terminé"
        ECHEC = "ECHEC", "Échec"

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="jobs")
    etape = models.CharField(max_length=12, choices=Etape.choices, default=Etape.EXTRACTION)
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.EN_ATTENTE)
    tentative = models.PositiveSmallIntegerField(default=0)
    message = models.TextField(blank=True)
    pas_avant = models.DateTimeField(default=timezone.now)
    debut = models.DateTimeField(null=True, blank=True)
    fin = models.DateTimeField(null=True, blank=True)
    version_pipeline = models.CharField(max_length=20, default=PIPELINE_VERSION)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["cree_le", "id"]
        indexes = [models.Index(fields=["statut", "pas_avant"])]


class RequeteLog(models.Model):
    """Search log. No user identity and no IP address (§27.4)."""

    date_heure = models.DateTimeField(auto_now_add=True, db_index=True)
    texte = models.CharField(max_length=500)
    mode = models.CharField(max_length=10, default="lexical")
    nb_resultats = models.PositiveIntegerField()
    duree_ms = models.PositiveIntegerField()
    clic = models.PositiveIntegerField(null=True, blank=True)
