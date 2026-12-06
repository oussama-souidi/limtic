from django.urls import path
from rest_framework.routers import SimpleRouter

from .api import AskView, DocumentViewSet, ExpertsView, SearchView, SuggestView, ThemesView

router = SimpleRouter()
router.register("documents", DocumentViewSet, basename="document")

urlpatterns = [
    path("search/", SearchView.as_view(), name="search"),
    path("search/suggest/", SuggestView.as_view(), name="search-suggest"),
    path("search/experts/", ExpertsView.as_view(), name="search-experts"),
    path("search/ask/", AskView.as_view(), name="search-ask"),
    path("themes/", ThemesView.as_view(), name="themes"),
    *router.urls,
]
