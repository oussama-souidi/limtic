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


def _plain(value):
    if hasattr(value, "pk"):
        return value.pk
    if isinstance(value, (list, tuple, set)) or hasattr(value, "all"):
        items = value.all() if hasattr(value, "all") else value
        return sorted(_plain(v) for v in items)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "name") and hasattr(value, "url"):  # file fields
        return value.name or None
    return value if isinstance(value, (str, int, float, bool, type(None))) else str(value)


class AuditedViewSetMixin:
    """DRF mixin: logs create / update / destroy with a field-level diff. CIN is masked."""

    def perform_create(self, serializer):
        obj = serializer.save()
        audit(self.request.user, "create", obj,
              diff={k: _plain(v) for k, v in serializer.validated_data.items()})

    def perform_update(self, serializer):
        before = {k: _plain(getattr(serializer.instance, k, None))
                  for k in serializer.validated_data}
        obj = serializer.save()
        after = {k: _plain(v) for k, v in serializer.validated_data.items()}
        diff = {k: [before.get(k), after[k]] for k in after if before.get(k) != after[k]}
        audit(self.request.user, "update", obj, diff=diff or None)

    def perform_destroy(self, instance):
        audit(self.request.user, "delete", instance)
        instance.delete()
