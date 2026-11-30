from rest_framework.routers import SimpleRouter

from .api import ContactMessageViewSet

router = SimpleRouter()
router.register("contact", ContactMessageViewSet, basename="contact")
urlpatterns = router.urls
