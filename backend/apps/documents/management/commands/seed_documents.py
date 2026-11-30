"""Demo documents for Part 3: generated PDFs (invented content), processed and published.

Run after `seed` (it needs the research axes):  python manage.py seed_documents
"""

import time

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import User
from apps.documents.demo_corpus import CORPUS, demo_doi, paper_for
from apps.documents.demo_pdfs import build_pdf
from apps.documents.models import Document, DocumentAxe
from apps.documents.pipeline import process_one, store_upload
from apps.lab.models import AxeRecherche, Membre


class Command(BaseCommand):
    help = "Create and publish the demo PDF corpus (idempotent)."

    def handle(self, *args, **opts):
        admin = User.objects.filter(role__in=["SUPER_ADMIN", "ADMIN"]).order_by("id").first()
        axes = list(AxeRecherche.objects.order_by("ordre", "id"))
        # Credit the invented authors to seeded members, so documents link to profiles.
        names = sorted({n for e in CORPUS for n in e[6]})
        membres = list(Membre.objects.order_by("id")[: len(names)])
        alias = {n: f"{m.prenom} {m.nom}" for n, m in zip(names, membres)}
        created = 0
        for i, entry in enumerate(CORPUS):
            key, doc_type, visibilite, axe_idx = entry[:4]
            doi = demo_doi(key)
            if Document.objects.filter(doi=doi, statut=Document.Statut.PUBLIE).exists():
                continue
            annee = 2019 + i % 7
            paper = paper_for(entry, annee)
            paper.auteurs = [alias.get(n, n) for n in paper.auteurs]
            pdf = build_pdf(paper)
            doc, _ = store_upload(admin, SimpleUploadedFile(f"{key}.pdf", pdf), doc_type)
            # The compose worker may take the job first: wait for whoever runs it.
            deadline = time.monotonic() + 60
            while doc.statut not in (Document.Statut.A_VERIFIER, Document.Statut.ECHEC):
                if time.monotonic() > deadline:
                    break
                process_one() or time.sleep(0.2)
                doc.refresh_from_db()
            if doc.statut != Document.Statut.A_VERIFIER:
                self.stderr.write(f"{key}: {doc.statut} {doc.message_erreur}")
                continue
            doc.visibilite, doc.attestation_droits = visibilite, True
            doc.attestation_le = doc.publie_le = timezone.now()
            doc.statut = Document.Statut.PUBLIE
            doc.save()
            if axes:
                DocumentAxe.objects.get_or_create(document=doc, axe=axes[axe_idx % len(axes)],
                                                  defaults={"valide": True, "score": 1.0})
            created += 1
        self.stdout.write(self.style.SUCCESS(f"{created} document(s) de démonstration publiés."))
