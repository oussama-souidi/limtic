"""Fake demo data. Never put real member data (names, CIN) in this repo."""

import os
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from faker import Faker

from apps.accounts.models import User
from apps.events.models import Evenement, Intervenant
from apps.lab.models import AxeRecherche, Encadrement, Etablissement, Membre
from apps.publications.models import MotCle, Publication, PublicationAuteur, Venue, WorkflowStatut

from .demo_texts import MOT_DU_DIRECTEUR, abstract, biography, event_description

AXES = [
    ("Modélisation et optimisation des problèmes informatiques",
     "Recherche opérationnelle, métaheuristiques, optimisation combinatoire et cloud."),
    ("Reconnaissance de la parole, imagerie et extraction des connaissances",
     "Vision par ordinateur, imagerie médicale, traitement de la parole, fouille de données."),
    ("Indexation d'information multi-source",
     "Recherche d'information, indexation multimédia, web sémantique."),
    ("Intelligence artificielle",
     "Apprentissage profond, IA explicable, systèmes de recommandation."),
]
TOPICS = [
    "Lightweight Image Encryption for IoT Devices", "Glioma Segmentation with Deep Networks",
    "Graph Neural Networks for Medication Recommendation", "Explainable AI for Mammography",
    "Video Watermarking with Swin Transformers", "Human Embryo Image Segmentation",
    "ECG-based Stress Detection", "Dynamic Resource Allocation in the Cloud",
    "Hybrid Text Summarization with BART", "3D Gaussian Splatting on Limited Hardware",
    "Arabic Speech Recognition", "Ontology-based Multimedia Indexing",
    "Metaheuristics for Vehicle Routing", "Federated Learning for Healthcare",
    "Chaotic Maps for Secure Transmission",
]
EVENT_TITLES = ("Journée doctorale LIMTIC 2026", "Séminaire : IA explicable en imagerie médicale",
                "Atelier apprentissage profond", "Conférence internationale LIMTIC")
PREFIXES = ["Towards", "A Novel Approach to", "Efficient", "Robust", "On", "Improving"]


class Command(BaseCommand):
    help = "Populate the database with fake demo data (idempotent unless --reset)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing lab data first.")
        parser.add_argument("--refresh-texts", action="store_true",
                            help="Rewrite demo bios, director's word, abstracts and event "
                                 "descriptions of the existing data, without touching anything else.")

    @transaction.atomic
    def handle(self, *args, reset=False, refresh_texts=False, **opts):
        if refresh_texts:
            return self._refresh_texts()
        fake = Faker("fr_FR")
        Faker.seed(42)
        random.seed(42)

        if reset:
            from apps.reports.models import (
                Brevet,
                Campagne,
                Convention,
                Projet,
                RapportGenere,
                StructureIdentite,
            )

            RapportGenere.objects.all().delete()
            for model in (Brevet, Convention, Projet, Campagne, StructureIdentite):
                model.objects.all().delete()
            Publication.objects.all().delete()
            Evenement.objects.all().delete()
            Encadrement.objects.all().delete()
            User.objects.exclude(is_superuser=True).delete()
            Membre.objects.all().delete()
            AxeRecherche.objects.all().delete()
            Venue.objects.all().delete()
        elif Membre.objects.exists():
            self.stdout.write("Données déjà présentes — utilisez --reset pour réinitialiser.")
            self._ensure_admin()
            return

        isi, _ = Etablissement.objects.get_or_create(
            nom="Institut Supérieur d'Informatique", defaults={
                "universite": "Université de Tunis El Manar", "ville": "Ariana"})
        autres = [Etablissement.objects.get_or_create(nom=n, defaults={
            "universite": u, "ville": v})[0] for n, u, v in [
            ("Faculté des Sciences de Tunis", "Université de Tunis El Manar", "Tunis"),
            ("ENIT", "Université de Tunis El Manar", "Tunis"),
            ("ISAMM", "Université de la Manouba", "Manouba"),
        ]]
        etabs = [isi, *autres]

        axes = [AxeRecherche.objects.create(intitule=t, description=d, ordre=i)
                for i, (t, d) in enumerate(AXES)]

        used_cins = set()

        def fake_cin():
            while True:
                cin = f"{random.randint(0, 99_999_999):08d}"
                if cin not in used_cins:
                    used_cins.add(cin)
                    return cin

        def membre(categorie, grade=""):
            m = Membre(
                nom=fake.last_name(), prenom=fake.first_name(), categorie=categorie, grade=grade,
                specialite=random.choice(TOPICS).split(" for ")[0],
                email=fake.unique.email(domain="isi.utm.tn"), telephone=fake.phone_number(),
                bureau=f"B{random.randint(100, 330)}",
                etablissement=random.choice(etabs),
                date_entree=fake.date_between("-15y", "-1y"),
            )
            m.set_cin(fake_cin())
            m.save()
            m.axes.set(random.sample(axes, k=random.randint(1, 2)))
            m.biographie = biography(m)
            m.save(update_fields=["biographie"])
            return m

        G = Membre.Grade
        directeur = membre(Membre.Categorie.ENSEIGNANT_CHERCHEUR, G.PES)
        directeur.est_directeur = True
        directeur.mot_du_directeur = MOT_DU_DIRECTEUR
        directeur.save()
        chercheurs = [directeur] + [
            membre(Membre.Categorie.ENSEIGNANT_CHERCHEUR,
                   random.choice([G.PES, G.MC, G.MA, G.MA, G.MA, G.MT]))
            for _ in range(11)
        ]
        for c in chercheurs[:4]:
            c.axes.first().responsables.add(c)
        cadres = [membre(Membre.Categorie.CADRE_ASSIMILE, G.ASSISTANT) for _ in range(3)]
        doctorants = [membre(Membre.Categorie.DOCTORANT) for _ in range(8)]
        masteriens = [membre(Membre.Categorie.MASTERIEN) for _ in range(6)]

        for d in doctorants:
            soutenu = random.random() < 0.25
            e = Encadrement.objects.create(
                etudiant=d, type=Encadrement.Type.THESE, sujet=random.choice(TOPICS),
                annee_premiere_inscription=random.randint(2020, 2025),
                statut=Encadrement.Statut.SOUTENU if soutenu else Encadrement.Statut.EN_COURS,
                date_soutenance=fake.date_between("-1y", "today") if soutenu else None,
                mention="Très honorable" if soutenu else "",
            )
            e.encadrants.set(random.sample(chercheurs, k=random.randint(1, 2)))
        for m in masteriens:
            annee = random.randint(2024, 2025)
            e = Encadrement.objects.create(
                etudiant=m, type=Encadrement.Type.MASTERE, sujet=random.choice(TOPICS),
                annee_premiere_inscription=annee, promotion=f"{annee}-{annee + 1}",
            )
            e.encadrants.set([random.choice(chercheurs)])

        journals = [Venue.objects.create(type=Venue.Type.JOURNAL, nom=n, quartile=q,
                                         facteur_impact=f) for n, q, f in [
            ("Multimedia Tools and Applications", "Q1", 3.6),
            ("Journal of Imaging", "Q2", 2.7),
            ("Signal, Image and Video Processing", "Q2", 2.0),
            ("Neural Computing and Applications", "Q1", 4.5),
        ]]
        confs = [Venue.objects.create(type=Venue.Type.CONFERENCE, nom=n, acronyme=a,
                                      classement_core=c) for n, a, c in [
            ("International Conference on Image Processing", "ICIP", "B"),
            ("International Conference on Pattern Recognition", "ICPR", "B"),
            ("International Conference on Computer Vision Theory and Applications",
             "VISAPP", "B"),
            ("Conference on Knowledge-Based and Intelligent Information Systems", "KES", "B"),
        ]]
        mots = [MotCle.objects.get_or_create(libelle=w)[0] for w in [
            "deep learning", "segmentation", "IoT", "encryption", "transformer", "GNN",
            "explainability", "cloud", "watermarking", "medical imaging", "NLP", "optimisation",
        ]]
        admin = self._ensure_admin()
        auteurs_internes = chercheurs + doctorants + cadres
        for i in range(36):
            is_journal = random.random() < 0.55
            venue = random.choice(journals if is_journal else confs)
            titre = f"{random.choice(PREFIXES)} {random.choice(TOPICS)}"
            pub = Publication.objects.create(
                type=Publication.Type.JOURNAL if is_journal else Publication.Type.CONF_INT,
                titre=titre, annee=random.randint(2021, 2025), resume=abstract(titre),
                doi=f"10.9999/limtic.demo.{i:04d}", venue=venue,
                volume=str(random.randint(10, 90)) if is_journal else "",
                pages=f"{(p := random.randint(1, 900))}-{p + random.randint(8, 20)}",
                lieu="" if is_journal else fake.city(),
                classement=venue.quartile or venue.classement_core,
                source_classement="Scimago" if is_journal else "CORE",
                indexation=random.choice([Publication.Indexation.WOS_JCR,
                                          Publication.Indexation.SCOPUS]),
                citations=random.randint(0, 60), featured=i < 3,
                statut=WorkflowStatut.VALIDE if i < 33 else WorkflowStatut.SOUMIS,
                valide_le=timezone.now() - timedelta(days=random.randint(3, 400)) if i < 33 else None,
                cree_par=admin,
            )
            pub.est_impactee = pub.indexation == Publication.Indexation.WOS_JCR
            pub.save()
            internes = random.sample(auteurs_internes, k=random.randint(1, 3))
            noms = [None] * len(internes) + [fake.name() for _ in range(random.randint(0, 2))]
            random.shuffle(noms)
            it = iter(internes)
            for ordre, externe in enumerate(noms, start=1):
                if externe:
                    PublicationAuteur.objects.create(publication=pub, ordre=ordre,
                                                     nom_externe=externe)
                else:
                    PublicationAuteur.objects.create(publication=pub, ordre=ordre,
                                                     membre=next(it))
            pub.axes.set(random.sample(axes, k=1))
            pub.mots_cles.set(random.sample(mots, k=3))

        now = timezone.now()
        for delta, titre, t in [
            (20, "Journée doctorale LIMTIC 2026", Evenement.Type.JOURNEE),
            (45, "Séminaire : IA explicable en imagerie médicale", Evenement.Type.SEMINAIRE),
            (-60, "Atelier apprentissage profond", Evenement.Type.ATELIER),
            (-200, "Conférence internationale LIMTIC", Evenement.Type.CONFERENCE),
        ]:
            debut = now + timedelta(days=delta)
            ev = Evenement.objects.create(
                titre=titre, type=t, date_debut=debut, date_fin=debut + timedelta(hours=6),
                lieu="ISI, Ariana", description=event_description(titre),
            )
            Intervenant.objects.create(evenement=ev, nom=fake.name(),
                                       affiliation="Université de Tunis El Manar",
                                       titre_intervention=random.choice(TOPICS))

        self._seed_report(directeur, chercheurs, axes, admin)

        chercheur_demo = chercheurs[1]
        email = os.environ.get("SEED_CHERCHEUR_EMAIL", "chercheur@limtic.local")
        if not User.objects.filter(email=email).exists():
            User.objects.create_user(
                email, os.environ.get("SEED_PASSWORD", "limtic-dev"),
                role=User.Role.CHERCHEUR, membre=chercheur_demo,
                first_name=chercheur_demo.prenom, last_name=chercheur_demo.nom,
            )
        self.stdout.write(self.style.SUCCESS(
            f"Seed OK : {Membre.objects.count()} membres, {Publication.objects.count()} "
            f"publications, {Evenement.objects.count()} événements.\n"
            f"Comptes : {admin.email} (super-admin), {email} (chercheur). "
            "Mot de passe : SEED_PASSWORD du fichier .env."
        ))

    def _refresh_texts(self):
        """Replace the old Faker filler in an existing database, leaving everything else as is."""
        with transaction.atomic():
            for m in Membre.objects.prefetch_related("axes").select_related("etablissement"):
                m.biographie = biography(m)
                if m.est_directeur:
                    m.mot_du_directeur = MOT_DU_DIRECTEUR
                m.save(update_fields=["biographie", "mot_du_directeur"])
            for p in Publication.objects.filter(doi__startswith="10.9999/limtic.demo."):
                p.resume = abstract(p.titre)
                p.save(update_fields=["resume"])
            for e in Evenement.objects.filter(titre__in=list(EVENT_TITLES)):
                e.description = event_description(e.titre)
                e.save(update_fields=["description"])
        self.stdout.write(self.style.SUCCESS("Textes de démonstration remplacés."))

    def _ensure_admin(self):
        email = os.environ.get("SEED_ADMIN_EMAIL", "admin@limtic.local")
        user = User.objects.filter(email=email).first()
        if not user:
            user = User.objects.create_superuser(
                email, os.environ.get("SEED_PASSWORD", "limtic-dev"),
                first_name="Admin", last_name="LIMTIC",
            )
        return user

    def _seed_report(self, directeur, chercheurs, axes, admin):
        """Part 2 demo: an open 2025 campaign with identity, summary, budget and a few records."""
        from apps.reports import rules
        from apps.reports.models import (
            Brevet,
            Campagne,
            Convention,
            LigneBudget,
            Projet,
            ResumeActivites,
            StructureIdentite,
        )

        annee = 2025
        StructureIdentite.objects.update_or_create(pk=1, defaults={
            "code": "LR16ES06", "chef": directeur, "email": "limtic@isi.utm.tn",
            "site_web": "http://localhost", "telephone": "+216 71 000 000"})
        c = Campagne.objects.create(annee=annee, statut=Campagne.Statut.SAISIE_OUVERTE)
        ResumeActivites.objects.create(
            campagne=c, thematiques=rules.thematiques_proposees(),
            historique="L'équipe de recherche fondée en 2003 à l'ISI a évolué vers le "
                       "laboratoire LIMTIC (données de démonstration).",
            bilan="")
        for i, r in enumerate(LigneBudget.Rubrique.values):
            LigneBudget.objects.create(campagne=c, rubrique=r,
                                       credits_disponibles=1000 * (i + 1),
                                       credits_engages=600 * (i + 1))
        v = WorkflowStatut.VALIDE
        b = Brevet.objects.create(annee=annee, type="INNORPI", reference="TN-DEMO-001",
                                  intitule="Procédé de chiffrement léger (démo)", statut=v,
                                  cree_par=admin)
        b.inventeurs.set(chercheurs[:2])
        Convention.objects.create(annee=annee, reference="Convention démo — entreprise",
                                  type="SOCIO_ECONOMIQUE", partenaire="Entreprise X",
                                  statut=v, cree_par=admin)
        Convention.objects.create(annee=annee, reference="Accord démo — université étrangère",
                                  type="COOP_INTERNATIONALE", partenaire="Université Y",
                                  pays="Corée du Sud", statut=WorkflowStatut.SOUMIS,
                                  cree_par=admin)
        p = Projet.objects.create(annee=annee - 1, intitule="Projet PRIMA (démo)",
                                  type="INTERNATIONAL", coordinateur=chercheurs[2],
                                  date_debut="2024-01-01", date_fin="2027-12-31", axe=axes[3],
                                  statut=v, cree_par=admin)
        p.membres.set(chercheurs[2:5])
