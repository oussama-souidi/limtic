"""Time-based one-time passwords (RFC 6238, SHA-1, 6 digits, 30 s): what authenticator apps
(Aegis, Google Authenticator, FreeOTP…) expect. Standard library only."""

import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote

STEP, DIGITS = 30, 6


def new_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def code_at(secret: str, counter: int) -> str:
    key = base64.b32decode(secret)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10**DIGITS).zfill(DIGITS)


def matching_step(secret: str, code: str, now: float | None = None, window: int = 1) -> int | None:
    """Time step the code belongs to (±`window` steps for clock drift), or None."""
    code = (code or "").strip().replace(" ", "")
    if len(code) != DIGITS or not code.isdigit():
        return None
    current = int((now if now is not None else time.time()) // STEP)
    for step in range(current - window, current + window + 1):
        if hmac.compare_digest(code_at(secret, step), code):
            return step
    return None


def provisioning_uri(secret: str, email: str, issuer: str = "LIMTIC") -> str:
    return (f"otpauth://totp/{quote(issuer)}:{quote(email)}?secret={secret}"
            f"&issuer={quote(issuer)}&digits={DIGITS}&period={STEP}")


def new_recovery_codes(n: int = 8) -> list[str]:
    """Readable one-time codes, e.g. `k3f9-2mxq`."""
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    return ["-".join("".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(2)) for _ in range(n)]


def hash_recovery_code(code: str) -> str:
    return hashlib.sha256((code or "").strip().lower().replace(" ", "").encode()).hexdigest()


def qr_data_uri(uri: str) -> str:
    """The otpauth:// link as an SVG QR code, ready for an <img src>."""
    import segno

    return segno.make(uri, error="m").svg_data_uri(scale=5, border=2, dark="#010101", light="#ffffff")
