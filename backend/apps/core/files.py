"""Private files (PDFs, generated reports): stored under PRIVATE_ROOT, served only by Django.

Flow: a permission-checked API view calls `signed_url(path)` and returns it; the browser then
GETs `/api/files/<token>/`, which `PrivateFileView` serves if the signature is valid (10 min).
Files written with `write_private(..., encrypt=True)` (e.g. reports containing CIN) are stored
encrypted at rest and decrypted on the fly.
"""

import mimetypes
from pathlib import Path

from cryptography.fernet import Fernet
from django.conf import settings
from django.core import signing
from django.http import FileResponse, Http404, HttpResponse, HttpResponseForbidden
from django.urls import reverse
from django.views import View

SIGNER_SALT = "limtic.private-file"
DEFAULT_MAX_AGE = 10 * 60  # §17.4: 10 minutes


def private_path(relative: str) -> Path:
    """Resolve a path inside PRIVATE_ROOT, refusing anything that escapes it."""
    root = Path(settings.PRIVATE_ROOT).resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Path escapes PRIVATE_ROOT")
    return path


def _fernet():
    return Fernet(settings.CIN_ENCRYPTION_KEY)


def write_private(relative: str, data: bytes, *, encrypt=False) -> Path:
    path = private_path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_fernet().encrypt(data) if encrypt else data)
    return path


def read_private(relative: str, *, encrypted=False) -> bytes:
    data = private_path(relative).read_bytes()
    return _fernet().decrypt(data) if encrypted else data


def signed_url(relative: str, user, *, filename: str | None = None, encrypted=False) -> str:
    """Link valid 10 minutes, and only for `user` (anonymous → anyone: public files only)."""
    uid = user.pk if getattr(user, "is_authenticated", False) else None
    token = signing.dumps({"p": relative, "n": filename, "e": encrypted, "u": uid},
                          salt=SIGNER_SALT, compress=True)
    return reverse("private-file", args=[token])


def read_token(token: str, max_age: int | None = None) -> dict:
    return signing.loads(token, salt=SIGNER_SALT,
                         max_age=DEFAULT_MAX_AGE if max_age is None else max_age)


class PrivateFileView(View):
    """Serves a file only for a valid, unexpired token. Expired → 403, forged → 404."""

    def get(self, request, token):
        try:
            data = read_token(token)
        except signing.SignatureExpired:
            return HttpResponseForbidden("Lien expiré.")
        except signing.BadSignature:
            raise Http404
        if data.get("u") is not None and data["u"] != request.user.pk:
            return HttpResponseForbidden("Lien réservé à la personne qui l'a demandé.")
        path = private_path(data["p"])
        if not path.is_file():
            raise Http404
        name = data.get("n") or path.name
        if data.get("e"):
            body = read_private(data["p"], encrypted=True)
            resp = HttpResponse(body, content_type=mimetypes.guess_type(name)[0]
                                or "application/octet-stream")
            resp["Content-Disposition"] = f'attachment; filename="{name}"'
            return resp
        return FileResponse(path.open("rb"), as_attachment=True, filename=name)
