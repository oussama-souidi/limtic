from django.core.management.base import BaseCommand
from django.db import connection

from apps.documents.models import Document, TraitementJob
from apps.documents.pipeline import enqueue


class Command(BaseCommand):
    help = "Queue the vector step for documents without vectors (or all with --all)."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Also re-embed documents that "
                            "already have vectors (after changing EMBEDDING_MODEL).")

    def handle(self, *args, all=False, **opts):
        with connection.cursor() as cur:
            cur.execute("SELECT id FROM documents_document WHERE embedding IS NULL")
            missing = {r[0] for r in cur.fetchall()}
        docs = Document.objects.filter(passages__isnull=False).distinct()
        if not all:
            docs = docs.filter(id__in=missing)
        n = 0
        for doc in docs:
            enqueue(doc, TraitementJob.Etape.VECTEURS)
            n += 1
        self.stdout.write(f"{n} document(s) queued; the worker embeds them.")
