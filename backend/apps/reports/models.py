"""Part 2 — annual activity report (§11–§21). Forms F3–F9, F13–F15 reuse Part 1 entities:
Membre (F3–F6), Encadrement (F4/F6/F13/F14), Publication (F7–F9), Evenement (F15)."""

from django.conf import settings
from django.db import models

from apps.publications.models import WorkflowStatut


class Campagne(models.Model):
    class Statut(models.TextChoices):
        PREPARATION = "PREPARATION", "Préparation"
        SAISIE_OUVERTE = "SAISIE_OUVERTE", "Saisie ouverte"
        REVUE = "REVUE", "Revue"
        CLOTUREE = "CLOTUREE", "Clôturée"

    annee = models.PositiveIntegerField(unique=True)
    statut = models.CharField(max_length=16, choices=Statut.choices, default=Statut.PREPARATION)
    date_debut_saisie = models.DateField(null=True, blank=True)
    date_echeance = models.DateField(null=True, blank=True)
    date_arrete_budget = models.DateField(null=True, blank=True)
    # Rules left open by §15.6 — configurable per campaign rather than hard-coded.
    doctorants_soutenus_dans_effectif = models.BooleanField(default=True)
    ii3_inclut_articles_non_impactes = models.BooleanField(default=False)
    iii3_inclut_projets = models.BooleanField(default=True)
    soumis_bloquant = models.BooleanField(default=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-annee"]

    def __str__(self):
        return f"Campagne {self.annee}"


class StructureIdentite(models.Model):
    """F1 — single record (page de garde), reviewed each campaign."""

    universite = models.CharField(max_length=255, default="Université de Tunis El Manar")
    etablissement = models.CharField(
        max_length=255, default="Institut Supérieur d'Informatique d'El Manar"
    )
    denomination = models.CharField(
        max_length=255,
        default="Informatique, modélisation et traitement de l'information et de la connaissance",
    )
    code = models.CharField(max_length=20, blank=True, help_text="Format LRnnESnn")
    chef = models.ForeignKey("lab.Membre", null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="+")
    fonction_administrative = models.CharField(max_length=255, blank=True)
    telephone = models.CharField(max_length=30, blank=True)
    fax = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    site_web = models.URLField(blank=True)

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]

    @property
    def chef_effectif(self):
        """Lab head for the cover page: the chosen one, else the lab director (§15.5)."""
        from apps.lab.models import Membre

        return self.chef or Membre.objects.filter(est_directeur=True).first()


class ResumeActivites(models.Model):
    """F2 — one per campaign, carried over from the previous year."""

    campagne = models.OneToOneField(Campagne, on_delete=models.CASCADE, related_name="resume")
    historique = models.TextField(max_length=500, blank=True)
    thematiques = models.TextField(blank=True)
    bilan = models.TextField(max_length=500, blank=True)


class LigneBudget(models.Model):
    """F18 — remaining budget, 10 fixed rubrics per campaign."""

    class Rubrique(models.TextChoices):
        EQUIPEMENTS = "EQUIPEMENTS", "Équipements"
        SOUS_TRAITANCE = "SOUS_TRAITANCE", "Sous-traitance"
        CONSOMMABLES = "CONSOMMABLES", "Consommables et petits matériels"
        MISSIONS = "MISSIONS", "Missions"
        STAGES = "STAGES", "Stages"
        DEPLACEMENT = "DEPLACEMENT", "Déplacement et hébergement"
        MANIFESTATIONS = "MANIFESTATIONS", "Manifestations scientifiques"
        VACATIONS = "VACATIONS", "Vacations"
        DOCUMENTATION = "DOCUMENTATION", "Documentation et réseaux"
        MAINTENANCE = "MAINTENANCE", "Maintenance et divers"

    campagne = models.ForeignKey(Campagne, on_delete=models.CASCADE, related_name="budget")
    rubrique = models.CharField(max_length=20, choices=Rubrique.choices)
    credits_disponibles = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    credits_engages = models.DecimalField(max_digits=12, decimal_places=3, default=0)

    class Meta:
        unique_together = [("campagne", "rubrique")]
        ordering = ["id"]

    @property
    def reliquat(self):
        return self.credits_disponibles - self.credits_engages


class Fiche(models.Model):
    """Common fields of every report form (§14.1)."""

    annee = models.PositiveIntegerField(db_index=True)
    statut = models.CharField(max_length=12, choices=WorkflowStatut.choices,
                              default=WorkflowStatut.BROUILLON)
    motif_rejet = models.TextField(blank=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name="+")
    valide_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="+")
    valide_le = models.DateTimeField(null=True, blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-annee", "-id"]


class Brevet(Fiche):
    """F10"""

    class Type(models.TextChoices):
        INNORPI = "INNORPI", "INNORPI"
        PCT = "PCT", "PCT"
        AUTRE = "AUTRE", "Autre"

    type = models.CharField(max_length=10, choices=Type.choices)
    reference = models.CharField(max_length=60, unique=True)
    intitule = models.CharField(max_length=500)
    inventeurs = models.ManyToManyField("lab.Membre", related_name="brevets")
    inventeurs_externes = models.CharField(max_length=500, blank=True)
    etat = models.CharField(max_length=10, blank=True, choices=[("DEPOSE", "Déposé"),
                                                               ("DELIVRE", "Délivré")])

    def __str__(self):
        return self.reference


class ObtentionVegetale(Fiche):
    """F11"""

    titre = models.CharField(max_length=500)
    reference = models.CharField(max_length=60)
    obtenteurs = models.CharField(max_length=500, blank=True)

    def __str__(self):
        return self.titre


class Habilitation(Fiche):
    """F12"""

    class Nature(models.TextChoices):
        HABILITATION = "HABILITATION", "Habilitation universitaire"
        AGREGATION_HU = "AGREGATION_HU", "Agrégation hospitalo-universitaire"

    titre = models.CharField(max_length=500)
    titulaire = models.ForeignKey("lab.Membre", on_delete=models.PROTECT, related_name="+")
    encadreur = models.ForeignKey("lab.Membre", on_delete=models.PROTECT, related_name="+")
    nature = models.CharField(max_length=15, choices=Nature.choices)

    def __str__(self):
        return self.titre


class Convention(Fiche):
    """F16 — `annee` is the signature year."""

    class Type(models.TextChoices):
        SOCIO_ECONOMIQUE = "SOCIO_ECONOMIQUE", "Milieu socio-économique"
        COOPERATION_INTERNATIONALE = "COOP_INTERNATIONALE", "Coopération scientifique internationale"
        AUTRE = "AUTRE", "Autre"

    reference = models.CharField(max_length=255)
    type = models.CharField(max_length=20, choices=Type.choices)
    partenaire = models.CharField(max_length=255, blank=True)
    pays = models.CharField(max_length=80, blank=True)
    secteur = models.CharField(max_length=120, blank=True)
    objet = models.TextField(blank=True)
    date_debut = models.DateField(null=True, blank=True)
    date_fin = models.DateField(null=True, blank=True)
    responsable = models.ForeignKey("lab.Membre", null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    # Private file (PRIVATE_ROOT); restricted to admins (F16).
    fichier = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.reference


class Projet(Fiche):
    """F17 — `annee` = start year; appears in report N if running during N."""

    class Type(models.TextChoices):
        NATIONAL = "NATIONAL", "National"
        INTERNATIONAL = "INTERNATIONAL", "International"
        CONTRAT = "CONTRAT", "Contrat"

    intitule = models.CharField(max_length=500)
    coordinateur = models.ForeignKey("lab.Membre", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="projets_coordonnes")
    coordinateur_externe = models.CharField(max_length=255, blank=True)
    type = models.CharField(max_length=15, choices=Type.choices)
    financeur = models.CharField(max_length=255, blank=True)
    date_debut = models.DateField(null=True, blank=True)
    date_fin = models.DateField(null=True, blank=True)
    membres = models.ManyToManyField("lab.Membre", blank=True, related_name="projets")
    axe = models.ForeignKey("lab.AxeRecherche", null=True, blank=True,
                            on_delete=models.SET_NULL, related_name="projets")

    def __str__(self):
        return self.intitule


class TableCorrespondance(models.Model):
    """Business rules editable by the super-admin (§15.4) instead of hard-coded."""

    class Table(models.TextChoices):
        GRADE_CORPS = "GRADE_CORPS", "Grade → corps"
        INDEXATION_IMPACTEE = "INDEXATION_IMPACTEE", "Indexation → publication impactée"
        CONVENTION_RUBRIQUE = "CONVENTION_RUBRIQUE", "Type de convention → rubrique"

    table = models.CharField(max_length=24, choices=Table.choices)
    cle = models.CharField(max_length=40)
    valeur = models.CharField(max_length=40)

    class Meta:
        unique_together = [("table", "cle")]
        ordering = ["table", "cle"]

    @classmethod
    def as_dict(cls, table):
        return dict(cls.objects.filter(table=table).values_list("cle", "valeur"))


class GabaritRapport(models.Model):
    """Report template (§17.1): ordered sections, labels and columns as JSON."""

    version = models.CharField(max_length=40, unique=True)
    structure = models.JSONField()
    actif = models.BooleanField(default=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.version


class RapportGenere(models.Model):
    class Nature(models.TextChoices):
        PROVISOIRE = "PROVISOIRE", "Provisoire"
        FINALE = "FINALE", "Finale"

    campagne = models.ForeignKey(Campagne, on_delete=models.PROTECT, related_name="rapports")
    version = models.PositiveIntegerField()
    nature = models.CharField(max_length=10, choices=Nature.choices)
    avec_cin = models.BooleanField(default=False)
    gabarit = models.ForeignKey(GabaritRapport, on_delete=models.PROTECT)
    # {"docx": {"path": "...", "size": 123, "sha256": "..."}, "pdf": {...}, "zip": {...}}
    fichiers = models.JSONField(default=dict)
    # Immutable copy of the data used (final versions). Encrypted when it contains CIN.
    snapshot = models.TextField(blank=True)
    remplace = models.BooleanField(default=False)
    genere_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True,
                                   on_delete=models.SET_NULL, related_name="+")
    genere_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-genere_le"]

    def __str__(self):
        return self.nom_base

    @property
    def nom_base(self):
        nature = "final" if self.nature == self.Nature.FINALE else "provisoire"
        return f"LIMTIC_Rapport_activite_{self.campagne.annee}_v{self.version}_{nature}"


class TelechargementRapport(models.Model):
    rapport = models.ForeignKey(RapportGenere, on_delete=models.CASCADE,
                                related_name="telechargements")
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True,
                                    on_delete=models.SET_NULL, related_name="+")
    format = models.CharField(max_length=10)
    telecharge_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-telecharge_le"]
