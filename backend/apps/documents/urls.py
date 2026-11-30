from django.urls import path
from rest_framework.routers import SimpleRouter

from .api import DocumentViewSet, SearchView, SuggestView, ThemesView

router = SimpleRouter()
router.register("documents", DocumentViewSet, basename="document")

urlpatterns = [
    path("search/", SearchView.as_view(), name="search"),
    path("search/suggest/", SuggestView.as_view(), name="search-suggest"),
    path("themes/", ThemesView.as_view(), name="themes"),
    *router.urls,
]
