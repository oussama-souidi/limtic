"""RSS export of the home news feed (same public items as /api/actualites/)."""

from datetime import datetime, time

from django.contrib.syndication.views import Feed
from django.utils import timezone

from .api import actualites

KINDS = {"publication": "Publication", "evenement": "Événement", "document": "Document",
         "soutenance": "Soutenance"}


class ActualitesFeed(Feed):
    title = "LIMTIC — actualités"
    link = "/"
    description = "Publications validées, événements, documents publiés et soutenances du LIMTIC."

    def items(self):
        return actualites(limit=20, per_source=8)

    def item_title(self, item):
        return f"{KINDS.get(item['type'], item['type'])} : {item['titre']}"

    def item_description(self, item):
        return item["detail"]

    def item_link(self, item):
        return item["url"]

    def item_guid(self, item):
        return f"{item['type']}:{item['url']}"

    item_guid_is_permalink = False

    def item_pubdate(self, item):
        return timezone.make_aware(datetime.combine(item["date"], time(12)))
