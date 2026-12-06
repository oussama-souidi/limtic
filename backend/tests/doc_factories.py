"""Helpers for Part 3 tests: synthetic PDFs and documents. No real manuscripts."""

from apps.accounts.models import User
from apps.documents.demo_pdfs import LOREM_EN, LOREM_FR, Paper, build_pdf
from apps.documents.enrichment import store_vectors
from apps.documents.models import Document, DocumentAuteur, Passage
from apps.lab.models import Membre


def make_user(role="MEMBRE", email=None, membre=None):
    return User.objects.create_user(email or f"{role.lower()}@t.local", "pw-123456789",
                                    role=role, membre=membre)


def make_membre(prenom="Amira", nom="Bensalah"):
    return Membre.objects.create(prenom=prenom, nom=nom, categorie="ENSEIGNANT_CHERCHEUR")


def make_doc(titre, *, texte="", visibilite="PUBLIC", statut="PUBLIE", resume="", annee=2024,
             type="ARTICLE", langue="en", mots="", auteurs=(), cree_par=None, page=1):
    doc = Document.objects.create(
        titre=titre, texte=texte, visibilite=visibilite, statut=statut, resume_auteur_en=resume,
        annee=annee, type=type, langue=langue, mots_cles_texte=mots, cree_par=cree_par,
        attestation_droits=True,
    )
    for i, a in enumerate(auteurs):
        DocumentAuteur.objects.create(document=doc, ordre=i, **(
            {"membre": a} if isinstance(a, Membre) else {"nom_externe": a}))
    doc.refresh_search_fields()
    if texte:
        Passage.objects.create(document=doc, ordre=0, page_debut=page, page_fin=page, texte=texte)
        store_vectors(doc)
    return doc


def paper(**kw) -> bytes:
    defaults = {
        "titre": "Lightweight Image Encryption for Constrained IoT Devices",
        "auteurs": ["Amira Bensalah", "John Smith"],
        "abstract": "We propose a lightweight chaotic image encryption scheme designed for "
                 "constrained IoT devices with very limited memory and energy budgets. " * 2,
        "resume": "Nous proposons un schéma léger de chiffrement d'images fondé sur des cartes "
               "chaotiques, adapté aux objets connectés contraints en mémoire et en énergie. " * 2,
        "keywords": ["image encryption", "IoT", "chaotic maps"],
        "sections": [("Introduction", LOREM_EN * 8), ("Method", LOREM_EN * 14),
                  ("Discussion", LOREM_FR * 10), ("Conclusion", LOREM_EN * 4)],
        "references": ["A. Author. A fictitious reference about zebrafish. 2020.",
                    "B. Author. Another fictitious reference. 2021."],
        "doi": "10.5555/limtic.demo.001",
    }
    return build_pdf(Paper(**{**defaults, **kw}))
