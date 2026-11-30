"""Back-office API (/api/gestion/...). Owned by Dev A; Part 3 registers its own routes elsewhere."""

from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.accounts.gestion import UserAdminViewSet
from apps.lab.gestion import (
    AxeAdminViewSet,
    EncadrementViewSet,
    EtablissementAdminViewSet,
    MembreAdminViewSet,
    MyMembreView,
)
from apps.publications.gestion import PublicationGestionViewSet, VenueGestionViewSet

router = DefaultRouter()
router.register("membres", MembreAdminViewSet, basename="gestion-membre")
router.register("encadrements", EncadrementViewSet, basename="gestion-encadrement")
router.register("axes", AxeAdminViewSet, basename="gestion-axe")
router.register("etablissements", EtablissementAdminViewSet, basename="gestion-etablissement")
router.register("comptes", UserAdminViewSet, basename="gestion-compte")
router.register("publications", PublicationGestionViewSet, basename="gestion-publication")
router.register("venues", VenueGestionViewSet, basename="gestion-venue")

urlpatterns = [
    path("moi/membre/", MyMembreView.as_view(), name="my-membre"),
    *router.urls,
]
