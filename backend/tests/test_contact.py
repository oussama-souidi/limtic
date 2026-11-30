import pytest
from django.core import mail
from django.core.cache import cache

from apps.contact.models import ContactMessage

from .doc_factories import make_user

pytestmark = pytest.mark.django_db
MSG = {"nom": "Visiteur", "email": "v@example.org", "sujet": "Stage", "message": "Bonjour"}


@pytest.fixture(autouse=True)
def _clear_throttle():
    cache.clear()
    yield
    cache.clear()


def test_contact_stores_and_emails(api):
    assert api.post("/api/contact/", MSG, format="json").status_code == 201
    assert ContactMessage.objects.get().sujet == "Stage"
    assert mail.outbox[0].subject == "[Contact LIMTIC] Stage"


def test_honeypot_drops_bots(api):
    assert api.post("/api/contact/", {**MSG, "site_web": "spam"}, format="json").status_code == 201
    assert ContactMessage.objects.count() == 0 and not mail.outbox


def test_throttled(api):
    codes = [api.post("/api/contact/", MSG, format="json").status_code for _ in range(7)]
    assert codes[-1] == 429


def test_only_admins_read_and_mark_read(api):
    api.post("/api/contact/", MSG, format="json")
    msg = ContactMessage.objects.get()
    assert api.get("/api/contact/").status_code == 403
    api.force_authenticate(make_user("CHERCHEUR"))
    assert api.get("/api/contact/").status_code == 403
    api.force_authenticate(make_user("ADMIN"))
    assert api.get("/api/contact/").json()["count"] == 1
    assert api.patch(f"/api/contact/{msg.id}/", {"lu": True}, format="json").status_code == 200
    msg.refresh_from_db()
    assert msg.lu
