from rest_framework.permissions import SAFE_METHODS, BasePermission


def _auth(request):
    return bool(request.user and request.user.is_authenticated)


class ReadPublicWriteAdmin(BasePermission):
    """Default: anyone can read, only ADMIN / SUPER_ADMIN can write."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return _auth(request) and request.user.is_admin


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return _auth(request) and request.user.is_admin


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return _auth(request) and request.user.is_super_admin


class IsStaffRole(BasePermission):
    """Researchers and admins (back-office users who produce content)."""

    def has_permission(self, request, view):
        return _auth(request) and (request.user.is_admin or request.user.role == "CHERCHEUR")
