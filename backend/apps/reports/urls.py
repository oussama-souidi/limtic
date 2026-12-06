from django.urls import path
from rest_framework.routers import DefaultRouter

from . import api

router = DefaultRouter()
router.register("campagnes", api.CampagneViewSet, basename="campagne")
router.register("fiches/brevets", api.BrevetViewSet, basename="brevet")
router.register("fiches/obtentions", api.ObtentionViewSet, basename="obtention")
router.register("fiches/habilitations", api.HabilitationViewSet, basename="habilitation")
router.register("fiches/conventions", api.ConventionViewSet, basename="convention")
router.register("fiches/projets", api.ProjetViewSet, basename="projet")
router.register("correspondances", api.CorrespondanceViewSet, basename="correspondance")
router.register("gabarits", api.GabaritViewSet, basename="gabarit")

urlpatterns = [
    path("identite/", api.IdentiteView.as_view()),
    path("<int:annee>/resume/", api.ResumeView.as_view()),
    path("<int:annee>/resume/brouillon/", api.BilanBrouillonView.as_view()),
    path("<int:annee>/budget/", api.BudgetView.as_view()),
    path("<int:annee>/summary/", api.SummaryView.as_view()),
    path("<int:annee>/checks/", api.ChecksView.as_view()),
    path("<int:annee>/preview/", api.PreviewView.as_view()),
    path("<int:annee>/completude/", api.CompletudeView.as_view()),
    path("<int:annee>/generate/", api.GenerateView.as_view()),
    path("<int:annee>/versions/", api.VersionsView.as_view()),
    path("<int:annee>/telechargements/", api.DownloadsHistoryView.as_view()),
    path("<int:annee>/tables/<str:code>/csv/", api.TableCsvView.as_view()),
    path("files/<int:pk>/download/", api.DownloadView.as_view()),
    path("import/<str:categorie>/", api.ImportView.as_view()),
    path("me/activity/", api.MyActivityView.as_view()),
    *router.urls,
]
