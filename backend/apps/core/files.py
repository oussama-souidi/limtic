"""Private files (PDFs, generated reports): stored under PRIVATE_ROOT, served only by Django.

Flow: a permission-checked API view calls `signed_url(path)` and returns it; the browser then
GETs `/api/files/<token>/`, which `PrivateFileView` serves if the signature is valid (10 min).
"""

from pathlib import Path

from django.conf import settings
from django.core import signing
from django.http import FileResponse, Http404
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


def signed_url(relative: str, *, filename: str | None = None) -> str:
    token = signing.dumps({"p": relative, "n": filename}, salt=SIGNER_SALT, compress=True)
    return reverse("private-file", args=[token])


def read_token(token: str, max_age: int = DEFAULT_MAX_AGE) -> dict:
    return signing.loads(token, salt=SIGNER_SALT, max_age=max_age)


class PrivateFileView(View):
    """Serves a file only for a valid, unexpired token. Expired or forged tokens give 403/404."""

    def get(self, request, token):
        try:
            data = read_token(token)
        except signing.SignatureExpired:
            from django.http import HttpResponseForbidden

            return HttpResponseForbidden("Lien expiré.")
        except signing.BadSignature:
            raise Http404
        path = private_path(data["p"])
        if not path.is_file():
            raise Http404
        return FileResponse(path.open("rb"), as_attachment=True, filename=data.get("n") or path.name)
