import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.documents.pipeline import lift_embargoes, process_one


class Command(BaseCommand):
    help = "Document-processing worker: runs queued pipeline steps and lifts ended embargoes."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Drain the queue, then exit.")
        parser.add_argument("--sleep", type=float, default=2.0)

    def handle(self, *args, once=False, sleep=2.0, **opts):
        self.stdout.write("Worker started.")
        while True:
            close_old_connections()
            lifted = lift_embargoes()
            if lifted:
                self.stdout.write(f"{lifted} embargo(s) levé(s).")
            while process_one():
                pass
            if once:
                return
            time.sleep(sleep)
