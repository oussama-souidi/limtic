from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from apps.core.api import PublicSettingsView
from apps.core.files import PrivateFileView
from apps.events.api import EvenementViewSet
from apps.lab.api import (
    ActualitesView,
    AxeViewSet,
    DirecteurView,
    EtablissementViewSet,
    MembreViewSet,
    StatistiquesView,
    StatsView,
)
from apps.lab.feeds import ActualitesFeed
from apps.publications.api import PublicationViewSet, VenueViewSet

router = DefaultRouter()
router.register("membres", MembreViewSet, basename="membre")
router.register("axes", AxeViewSet, basename="axe")
router.register("etablissements", EtablissementViewSet, basename="etablissement")
router.register("publications", PublicationViewSet, basename="publication")
router.register("venues", VenueViewSet, basename="venue")
router.register("evenements", EvenementViewSet, basename="evenement")
# Dev A: register Part 2 routes in apps/reports/urls.py and include below.
# Dev B: register Part 3 routes in apps/documents/urls.py and include below.

urlpatterns = [
    # The admin's own login form would skip two-step login: send it to the site's login,
    # whose session the admin accepts for staff accounts.
    path("django-admin/login/", RedirectView.as_view(url="/connexion?next=/django-admin/")),
    path("django-admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/stats/", StatsView.as_view(), name="stats"),
    path("api/statistiques/", StatistiquesView.as_view(), name="statistiques"),  # Dev A
    path("api/actualites/rss/", ActualitesFeed(), name="actualites-rss"),  # Dev A
    path("api/actualites/", ActualitesView.as_view(), name="actualites"),  # Dev A
    path("api/directeur/", DirecteurView.as_view(), name="directeur"),  # Dev A
    path("api/parametres/", PublicSettingsView.as_view(), name="settings"),  # Dev A
    path("api/files/<str:token>/", PrivateFileView.as_view(), name="private-file"),
    path("api/gestion/", include("config.gestion_urls")),  # Dev A: back-office
    path("api/", include(router.urls)),
    path("api/report/", include("apps.reports.urls")),  # Dev A
    path("api/", include("apps.documents.urls")),  # Dev B
    path("api/", include("apps.contact.urls")),  # Dev B
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]
