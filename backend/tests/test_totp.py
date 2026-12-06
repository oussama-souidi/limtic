"""Two-step login (TOTP): RFC 6238 vectors, opt-in with proof, login second step, no replay."""
import time

import pytest
from django.core.management import call_command

from apps.accounts import totp
from apps.accounts.models import User

from .test_gestion import client_, login

pytestmark = pytest.mark.django_db

RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # b32("12345678901234567890")


@pytest.mark.parametrize("t, expected", [(59, "287082"), (1111111109, "081804"),
                                         (2000000000, "279037")])
def test_rfc6238_vectors(t, expected):
    assert totp.code_at(RFC_SECRET, t // 30) == expected


def now_code(secret, offset=0):
    return totp.code_at(secret, int(time.time() // 30) + offset)


@pytest.fixture
def admin_api():
    User.objects.create_user("t@x.tn", "s3cret-pass!", role=User.Role.ADMIN)
    return login(client_(), "t@x.tn")


def test_enable_login_with_code_and_disable(admin_api):
    setup = admin_api.post("/api/auth/2fa/configurer/").json()
    secret = setup["secret"]
    assert setup["uri"].startswith("otpauth://totp/LIMTIC:t%40x.tn?secret=")
    user = User.objects.get(email="t@x.tn")
    assert not user.totp_active and secret not in user.totp_secret_chiffre  # stored encrypted
    assert admin_api.post("/api/auth/2fa/activer/", {"code": "000000"}).status_code == 400
    r = admin_api.post("/api/auth/2fa/activer/", {"code": now_code(secret)})
    assert r.status_code == 200 and r.json()["me"]["totp_active"] is True
    assert len(r.json()["codes_secours"]) == 8
    assert setup["qr"].startswith("data:image/svg+xml")

    fresh = client_()
    fresh.get("/api/auth/csrf/")
    csrf = {"HTTP_X_CSRFTOKEN": fresh.cookies["csrftoken"].value}
    creds = {"email": "t@x.tn", "password": "s3cret-pass!"}
    r = fresh.post("/api/auth/login/", creds, **csrf)
    assert r.status_code == 400 and r.json()["otp_requis"] is True
    assert fresh.get("/api/auth/me/").status_code == 403  # no session yet
    code = now_code(secret, 1)
    assert fresh.post("/api/auth/login/", {**creds, "code": code}, **csrf).status_code == 200
    # The same code cannot be replayed within its window.
    other = client_()
    other.get("/api/auth/csrf/")
    r = other.post("/api/auth/login/", {**creds, "code": code},
                   HTTP_X_CSRFTOKEN=other.cookies["csrftoken"].value)
    assert r.status_code == 400 and "code" in r.json()

    call_command("desactiver_2fa", "t@x.tn")
    user.refresh_from_db()
    assert not user.totp_active and not user.totp_secret_chiffre


def test_cannot_disable_without_a_valid_code(admin_api):
    secret = admin_api.post("/api/auth/2fa/configurer/").json()["secret"]
    admin_api.post("/api/auth/2fa/activer/", {"code": now_code(secret)})
    assert admin_api.post("/api/auth/2fa/desactiver/", {"code": "123456"}).status_code == 400
    assert User.objects.get(email="t@x.tn").totp_active
    r = admin_api.post("/api/auth/2fa/desactiver/", {"code": now_code(secret, 1)})
    assert r.status_code == 200 and r.json()["totp_active"] is False


def test_recovery_code_logs_in_once(admin_api):
    secret = admin_api.post("/api/auth/2fa/configurer/").json()["secret"]
    codes = admin_api.post("/api/auth/2fa/activer/", {"code": now_code(secret)}).json()["codes_secours"]
    user = User.objects.get(email="t@x.tn")
    assert codes[0] not in str(user.totp_codes_secours)  # only hashes are stored

    def attempt(code):
        c = client_()
        c.get("/api/auth/csrf/")
        return c.post("/api/auth/login/", {"email": "t@x.tn", "password": "s3cret-pass!", "code": code},
                      HTTP_X_CSRFTOKEN=c.cookies["csrftoken"].value).status_code

    assert attempt(codes[0].upper()) == 200
    assert attempt(codes[0]) == 400  # used up
    assert len(User.objects.get(email="t@x.tn").totp_codes_secours) == 7


def test_password_change(admin_api):
    url = "/api/auth/mot-de-passe/"
    r = admin_api.post(url, {"ancien": "wrong", "nouveau": "Autre-mot-2026"})
    assert r.status_code == 400 and "ancien" in r.json()
    r = admin_api.post(url, {"ancien": "s3cret-pass!", "nouveau": "12345678"})
    assert r.status_code == 400 and "nouveau" in r.json()
    assert admin_api.post(url, {"ancien": "s3cret-pass!", "nouveau": "Autre-mot-2026"}).status_code == 204
    assert admin_api.get("/api/auth/me/").status_code == 200  # session kept
    assert User.objects.get(email="t@x.tn").check_password("Autre-mot-2026")


def test_django_admin_login_cannot_skip_the_code(client):
    User.objects.create_superuser("s@x.tn", "s3cret-pass!")
    r = client.post("/django-admin/login/", {"username": "s@x.tn", "password": "s3cret-pass!"})
    assert r.status_code in (301, 302) and r["Location"].startswith("/connexion")
    assert "_auth_user_id" not in client.session
