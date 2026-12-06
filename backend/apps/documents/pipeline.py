"""Processing pipeline and Postgres job queue (§25.8).

Each step is one `TraitementJob` row. The worker locks a pending row with
`SELECT … FOR UPDATE SKIP LOCKED`, runs the step and enqueues the next one. A failed step is
retried up to 3 times, then the document goes to ECHEC; reprocessing resumes at that step.
"""

import hashlib
import logging
from datetime import timedelta
from functools import cache
from pathlib import Path

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from apps.core.audit import audit
from apps.core.files import private_path

from . import extraction
from .enrichment import step_vectors
from .models import (
    PIPELINE_VERSION,
    Document,
    DocumentAuteur,
    DocumentFichier,
    DocumentMotCle,
    Passage,
    TraitementJob,
)

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 3
STEPS = [TraitementJob.Etape.EXTRACTION, TraitementJob.Etape.METADONNEES,
         TraitementJob.Etape.PASSAGES, TraitementJob.Etape.VECTEURS]


@cache
def _detector():
    from lingua import Language, LanguageDetectorBuilder

    return LanguageDetectorBuilder.from_languages(
        Language.FRENCH, Language.ENGLISH, Language.ARABIC
    ).build()


def detect_language(text: str) -> str:
    """ISO 639-1 code, or "" when the text is too short to tell."""
    text = text.strip()[:3000]
    if len(text.split()) < 5:
        return ""
    lang = _detector().detect_language_of(text)
    return lang.iso_code_639_1.name.lower() if lang else ""


def _file_path(doc: Document):
    fichier = doc.fichier_courant
    if fichier is None:
        raise extraction.ExtractionError("Aucun fichier attaché au document.")
    return private_path(fichier.chemin)


def step_extraction(doc: Document):
    ex = extraction.extract_text(_file_path(doc))
    doc.pages = ex.pages
    doc.texte = "\n".join(ex.pages)
    doc.bibliographie = ex.bibliographie
    doc.nb_pages = ex.nb_pages
    doc.langue = doc.langue or detect_language(doc.texte)
    doc.save(update_fields=["pages", "texte", "bibliographie", "nb_pages", "langue"])


def step_metadata(doc: Document):
    from apps.lab.models import Membre
    from apps.publications.models import MotCle

    path = _file_path(doc)
    ex = extraction.Extracted(pages=doc.pages, bibliographie=doc.bibliographie,
                              nb_pages=doc.nb_pages or 0)
    meta = extraction.extract_metadata(
        path, ex, is_thesis=doc.type in (Document.Type.THESE, Document.Type.MASTERE),
        detect=detect_language,
    )
    # Only fill blanks: never overwrite what a human already corrected.
    doc.titre = doc.titre or meta.titre
    doc.doi = doc.doi or meta.doi
    doc.annee = doc.annee or meta.annee
    doc.resume_auteur_fr = doc.resume_auteur_fr or meta.resume_fr
    doc.resume_auteur_en = doc.resume_auteur_en or meta.resume_en
    if doc.resume_auteur_fr or doc.resume_auteur_en:
        doc.origine_resume = Document.OrigineResume.AUTEUR
    doc.confiance = meta.confiance
    if not doc.auteurs.exists():
        membres = Membre.objects.only("id", "nom", "prenom")
        matched = extraction.match_names(meta.auteurs, membres)
        DocumentAuteur.objects.bulk_create(
            DocumentAuteur(document=doc, ordre=i, membre=m, nom_externe="" if m else name)
            for i, (name, m) in enumerate(matched)
        )
        if any(m for _, m in matched):
            doc.confiance["auteurs"] = "vert"
    if not doc.mots_cles.exists():
        for libelle in meta.mots_cles:
            mot = MotCle.objects.filter(libelle__iexact=libelle).first() \
                or MotCle.objects.create(libelle=libelle[:120])
            DocumentMotCle.objects.get_or_create(
                document=doc, mot_cle=mot, defaults={"origine": DocumentMotCle.Origine.AUTEUR}
            )
    doc.save()
    doc.refresh_search_fields()


def step_passages(doc: Document):
    doc.passages.all().delete()
    Passage.objects.bulk_create(
        Passage(document=doc, ordre=i, langue=detect_language(p["texte"]) or doc.langue, **p)
        for i, p in enumerate(extraction.split_passages(doc.pages))
    )


RUNNERS = {
    TraitementJob.Etape.EXTRACTION: step_extraction,
    TraitementJob.Etape.METADONNEES: step_metadata,
    TraitementJob.Etape.PASSAGES: step_passages,
    TraitementJob.Etape.VECTEURS: step_vectors,
}


def enqueue(doc: Document, etape=TraitementJob.Etape.EXTRACTION) -> TraitementJob:
    if doc.statut != Document.Statut.PUBLIE:
        Document.objects.filter(pk=doc.pk).update(statut=Document.Statut.TELEVERSE,
                                                  message_erreur="")
    return TraitementJob.objects.create(document=doc, etape=etape)


def resume_step(doc: Document) -> str:
    """The step to restart from: the last failed one, else the beginning."""
    failed = doc.jobs.filter(statut=TraitementJob.Statut.ECHEC).order_by("-id").first()
    return failed.etape if failed else TraitementJob.Etape.EXTRACTION


@transaction.atomic
def store_upload(user, f, doc_type):
    """Save an uploaded PDF under PRIVATE_ROOT, create the document and queue it."""
    sha = hashlib.sha256()
    for chunk in f.chunks():
        sha.update(chunk)
    digest = sha.hexdigest()
    dup = DocumentFichier.objects.filter(sha256=digest).values_list("document_id",
                                                                     flat=True).first()
    doc = Document.objects.create(type=doc_type, cree_par=user)
    rel = f"documents/{doc.pk}/v1-{digest[:16]}.pdf"
    path = private_path(rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as out:
        for chunk in f.chunks():
            out.write(chunk)
    DocumentFichier.objects.create(
        document=doc, chemin=rel, nom_original=Path(f.name).name[:255], taille_octets=f.size,
        sha256=digest, televerse_par=user,
    )
    audit(user, "upload", doc, diff={"fichier": f.name, "sha256": digest})
    enqueue(doc)
    return doc, dup


def _notify(doc: Document):
    user = doc.cree_par
    if not (user and user.email):
        return
    ok = doc.statut != Document.Statut.ECHEC
    subject = "Document prêt à vérifier" if ok else "Échec du traitement d'un document"
    body = (f"Le traitement du document « {doc} » est terminé : {doc.get_statut_display()}."
            + (f"\n\nMotif : {doc.message_erreur}" if not ok else ""))
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)


def process_one() -> bool:
    """Run one pending step. Returns False when the queue is empty."""
    with transaction.atomic():
        job = (TraitementJob.objects.select_for_update(skip_locked=True)
               .filter(statut=TraitementJob.Statut.EN_ATTENTE, pas_avant__lte=timezone.now())
               .select_related("document").order_by("id").first())
        if job is None:
            return False
        doc = job.document
        job.debut, job.tentative = timezone.now(), job.tentative + 1
        if doc.statut != Document.Statut.PUBLIE:
            doc.statut = Document.Statut.EN_TRAITEMENT
            doc.save(update_fields=["statut"])
        try:
            with transaction.atomic():
                RUNNERS[job.etape](doc)
        except Exception as exc:  # noqa: BLE001 — every failure is recorded on the job
            permanent = isinstance(exc, extraction.ExtractionError)
            job.message = str(exc) if permanent else f"Erreur technique : {exc}"
            log.warning("Job %s (%s) failed: %s", job.pk, job.etape, exc)
            if permanent or job.tentative >= MAX_ATTEMPTS:
                job.statut, job.fin = TraitementJob.Statut.ECHEC, timezone.now()
                if doc.statut != Document.Statut.PUBLIE:
                    doc.statut = Document.Statut.ECHEC
                doc.message_erreur = job.message
                doc.save(update_fields=["statut", "message_erreur"])
                transaction.on_commit(lambda: _notify(doc))
            else:
                job.pas_avant = timezone.now() + timedelta(seconds=10 * job.tentative)
            job.save()
            return True
        job.statut, job.fin, job.message = TraitementJob.Statut.TERMINE, timezone.now(), ""
        job.save()
        nxt = STEPS.index(job.etape) + 1
        if nxt < len(STEPS):
            TraitementJob.objects.create(document=doc, etape=STEPS[nxt])
        else:
            doc.version_pipeline = PIPELINE_VERSION
            if doc.statut != Document.Statut.PUBLIE:
                doc.statut = Document.Statut.A_VERIFIER
            doc.save(update_fields=["version_pipeline", "statut"])
            transaction.on_commit(lambda: _notify(doc))
    return True


def lift_embargoes() -> int:
    """Switch documents whose embargo ended to their planned visibility (§23.2)."""
    today = timezone.localdate()
    count = 0
    due = Document.objects.filter(date_fin_embargo__lte=today).exclude(visibilite_apres_embargo="")
    for doc in due:
        old = doc.visibilite
        doc.visibilite, doc.visibilite_apres_embargo = doc.visibilite_apres_embargo, ""
        doc.date_fin_embargo = None
        doc.save(update_fields=["visibilite", "visibilite_apres_embargo", "date_fin_embargo"])
        audit(None, "visibility", doc, diff={"visibilite": [old, doc.visibilite],
                                             "motif": "fin d'embargo"})
        count += 1
    return count
