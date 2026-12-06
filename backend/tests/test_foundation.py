import pytest
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.lab.models import Membre
from apps.publications.models import Publication, PublicationAuteur, WorkflowStatut

pytestmark = pytest.mark.django_db


def make_membre(**kw):
    m = Membre(nom="Test", prenom="Ali", categorie=Membre.Categorie.ENSEIGNANT_CHERCHEUR, **kw)
    m.set_cin("01234567")
    m.save()
    return m


def test_cin_encrypted_and_never_in_public_api(api):
    m = make_membre()
    assert m.cin == "01234567"
    assert "01234567" not in m.cin_chiffre
    body = api.get(f"/api/membres/{m.slug}/").content.decode()
    assert "01234567" not in body and "cin" not in body


def test_cin_format_validated():
    with pytest.raises(ValidationError):
        Membre(nom="X", prenom="Y", categorie="DOCTORANT").set_cin("12AB")


def test_public_publications_only_validated(api):
    m = make_membre()
    for statut in (WorkflowStatut.VALIDE, WorkflowStatut.SOUMIS):
        p = Publication.objects.create(type="JOURNAL", titre=statut, annee=2025, statut=statut)
        PublicationAuteur.objects.create(publication=p, ordre=1, membre=m)
    titles = [p["titre"] for p in api.get("/api/publications/").json()["results"]]
    assert titles == [WorkflowStatut.VALIDE]
    assert api.get(f"/api/publications/?auteur={m.slug}").json()["count"] == 1
    # A closed campaign locks validated publications: they must stay public.
    Publication.objects.filter(statut=WorkflowStatut.VALIDE).update(statut=WorkflowStatut.VERROUILLE)
    assert api.get("/api/publications/").json()["count"] == 1
    assert api.get("/api/stats/").json()["publications"] == 1


def test_anonymous_cannot_write(api):
    assert api.post("/api/axes/", {"intitule": "x"}).status_code in (403, 405)


def test_session_login_with_csrf(api):
    User.objects.create_user("c@limtic.local", "s3cret-pass", role=User.Role.CHERCHEUR)
    api.get("/api/auth/csrf/")
    token = api.cookies["csrftoken"].value
    bad = api.post("/api/auth/login/", {"email": "c@limtic.local", "password": "nope"},
                   HTTP_X_CSRFTOKEN=token)
    assert bad.status_code == 400
    ok = api.post("/api/auth/login/", {"email": "c@limtic.local", "password": "s3cret-pass"},
                  HTTP_X_CSRFTOKEN=token)
    assert ok.status_code == 200 and ok.json()["role"] == "CHERCHEUR"
    assert api.get("/api/auth/me/").json()["email"] == "c@limtic.local"
    token = api.cookies["csrftoken"].value  # rotated at login
    assert api.post("/api/auth/logout/", HTTP_X_CSRFTOKEN=token).status_code == 204
    assert api.get("/api/auth/me/").status_code == 403


def test_audit_masks_sensitive_fields():
    from apps.core.audit import audit

    m = make_membre()
    log = audit(None, "update", m, diff={"cin": ["1", "2"], "grade": ["MA", "MC"]})
    assert log.entity == "lab.Membre" and log.diff == {"cin": "***", "grade": ["MA", "MC"]}


def test_private_file_signed_link(api, settings, tmp_path):
    from django.core import signing

    from apps.core.files import SIGNER_SALT, private_path, signed_url

    settings.PRIVATE_ROOT = tmp_path
    (tmp_path / "r.pdf").write_bytes(b"%PDF-1.4 test")
    res = api.get(signed_url("r.pdf", None))
    assert res.status_code == 200 and b"".join(res.streaming_content) == b"%PDF-1.4 test"
    assert api.get("/api/files/forged/").status_code == 404
    expired = signing.dumps({"p": "r.pdf", "n": None}, salt=SIGNER_SALT, compress=True)
    with pytest.raises(signing.SignatureExpired):
        signing.loads(expired, salt=SIGNER_SALT, max_age=-1)
    with pytest.raises(ValueError):
        private_path("../etc/passwd")


def test_audit_log_is_append_only():
    from django.db import DatabaseError, transaction

    from apps.core.audit import audit
    from apps.core.models import AuditLog

    u = User.objects.create_user("gone@x.tn", "s3cret-pass!")
    log = audit(u, "login", u)
    for op in (lambda: AuditLog.objects.filter(pk=log.pk).update(action="x"),
               lambda: AuditLog.objects.filter(pk=log.pk).delete()):
        with pytest.raises(DatabaseError), transaction.atomic():
            op()
    u.delete()  # SET_NULL on the FK is still allowed
    log.refresh_from_db()
    assert log.user_id is None and log.action == "login"


def test_signed_link_bound_to_requester(settings, tmp_path):
    from rest_framework.test import APIClient

    from apps.core.files import signed_url

    settings.PRIVATE_ROOT = tmp_path
    (tmp_path / "r.pdf").write_bytes(b"%PDF-1.4")
    owner = User.objects.create_user("o@x.tn", "s3cret-pass!")
    url = signed_url("r.pdf", owner)
    assert APIClient().get(url).status_code == 403  # leaked link, anonymous
    other = APIClient()
    other.force_login(User.objects.create_user("p@x.tn", "s3cret-pass!"))
    assert other.get(url).status_code == 403
    mine = APIClient()
    mine.force_login(owner)
    assert mine.get(url).status_code == 200
