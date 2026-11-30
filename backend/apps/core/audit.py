"""Single entry point for the audit log. Both devs call `audit(...)`; never write AuditLog directly."""

from .models import AuditLog

SENSITIVE_KEYS = {"cin", "cin_chiffre", "cin_hash", "password"}


def _mask(diff):
    if isinstance(diff, dict):
        return {k: "***" if k in SENSITIVE_KEYS else _mask(v) for k, v in diff.items()}
    if isinstance(diff, list):
        return [_mask(v) for v in diff]
    return diff


def audit(user, action: str, obj=None, *, entity: str = "", diff: dict | None = None):
    """Record an action. `obj` is a model instance (or None with an explicit `entity`).

    Examples: audit(request.user, "update", membre, diff={"grade": ["MA", "MC"]})
              audit(request.user, "download", rapport, diff={"format": "docx"})
    """
    return AuditLog.objects.create(
        user=user if getattr(user, "is_authenticated", False) else None,
        action=action,
        entity=entity or (obj._meta.label if obj is not None else ""),
        entity_id=str(obj.pk) if obj is not None else "",
        label=str(obj)[:255] if obj is not None else "",
        diff=_mask(diff) if diff else None,
    )
