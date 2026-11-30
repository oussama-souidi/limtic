import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.events.models import Evenement

from .doc_factories import make_user

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def png(name="p.png"):
    buf = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


EVENT = {
    "titre": "Journée IA", "type": "JOURNEE", "date_debut": "2030-05-01T09:00:00Z",
    "description": '<p>Hello <script>alert(1)</script><a href="javascript:x">x</a></p>',
    "intervenants": [{"nom": "Dr. X", "affiliation": "ISI", "titre_intervention": "LLMs"}],
}


def test_admin_crud_gallery_and_sanitizing(api):
    assert api.post("/api/evenements/", EVENT, format="json").status_code == 403
    api.force_authenticate(make_user("ADMIN"))
    res = api.post("/api/evenements/", EVENT, format="json")
    assert res.status_code == 201, res.content
    slug = res.json()["slug"]
    ev = Evenement.objects.get(slug=slug)
    assert ev.description == "<p>Hello <a>x</a></p>" and ev.intervenants.count() == 1

    ids = [api.post(f"/api/evenements/{slug}/photos/", {"image": png(), "legende": f"L{i}"},
                    format="multipart").json()["id"] for i in range(3)]
    res = api.post(f"/api/evenements/{slug}/photos/ordre/", {"ids": ids[::-1]}, format="json")
    assert [p["id"] for p in res.json()] == ids[::-1]
    assert api.patch(f"/api/evenements/{slug}/photos/{ids[0]}/", {"legende": "New"},
                     format="json").json()["legende"] == "New"
    assert api.delete(f"/api/evenements/{slug}/photos/{ids[1]}/").status_code == 204
    res = api.post(f"/api/evenements/{slug}/fichiers/", {
        "image": png(), "programme_pdf": SimpleUploadedFile("p.pdf", b"%PDF-1.4 x")},
        format="multipart")
    assert res.status_code == 200 and res.json()["programme_pdf"]
    bad = api.post(f"/api/evenements/{slug}/fichiers/",
                   {"programme_pdf": SimpleUploadedFile("p.pdf", b"nope")}, format="multipart")
    assert bad.status_code == 400

    api.force_authenticate(None)
    detail = api.get(f"/api/evenements/{slug}/").json()
    assert detail["statut"] == "A_VENIR" and len(detail["photos"]) == 2
    api.force_authenticate(make_user("ADMIN", "a2@t.local"))
    assert api.patch(f"/api/evenements/{slug}/", {"intervenants": []},
                     format="json").status_code == 200
    assert ev.intervenants.count() == 0
    assert api.delete(f"/api/evenements/{slug}/").status_code == 204
