"""Visibility rules (§23). Every read path goes through `visible_documents` or `search_scope`."""

from django.db.models import Exists, OuterRef, Q

from .models import Document, DocumentAuteur, Visibilite


def is_admin(user) -> bool:
    return bool(user and user.is_authenticated and user.is_admin)


def owner_q(user) -> Q:
    """Documents the user uploaded or is an author of."""
    q = Q(cree_par=user)
    if user.membre_id:
        authored = DocumentAuteur.objects.filter(document=OuterRef("pk"), membre_id=user.membre_id)
        q |= Q(Exists(authored))
    return q


def public_levels(user) -> list[str]:
    levels = [Visibilite.PUBLIC, Visibilite.PUBLIC_RESUME]
    if user and user.is_authenticated:
        levels.append(Visibilite.INTERNE)
    return levels


def visible_documents(user):
    """Documents the user may see (detail, file, similar…).

    Visitors: published PUBLIC / PUBLIC_RESUME. Members: + INTERNE. Authors and uploaders: their
    own documents at any status. Admins: everything.
    """
    qs = Document.objects.all()
    if is_admin(user):
        return qs
    q = Q(statut=Document.Statut.PUBLIE, visibilite__in=public_levels(user))
    if user and user.is_authenticated:
        q |= owner_q(user)
    return qs.filter(q)


def search_scope(user) -> tuple[list[str], list[int]]:
    """For search (published documents only): allowed levels, plus ids of the user's own
    published documents at other levels. Used in the raw BM25 SQL."""
    if is_admin(user):
        return [v.value for v in Visibilite], []
    levels = [str(v) for v in public_levels(user)]
    if not (user and user.is_authenticated):
        return levels, []
    own = Document.objects.filter(owner_q(user), statut=Document.Statut.PUBLIE)
    return levels, list(own.exclude(visibilite__in=levels).values_list("id", flat=True))


def searchable_documents(user):
    """ORM twin of `search_scope`: published documents visible to the user."""
    levels, own = search_scope(user)
    return Document.objects.filter(
        Q(visibilite__in=levels) | Q(id__in=own), statut=Document.Statut.PUBLIE
    )


def can_edit(user, doc: Document) -> bool:
    if is_admin(user):
        return True
    if not (user and user.is_authenticated) or doc.statut == Document.Statut.PUBLIE:
        return False
    return Document.objects.filter(owner_q(user), pk=doc.pk).exists()


def can_download(user, doc: Document) -> bool:
    """PUBLIC_RESUME files are never downloadable, except by admins and owners."""
    if is_admin(user):
        return True
    if user and user.is_authenticated and Document.objects.filter(owner_q(user), pk=doc.pk).exists():
        return True
    levels = [Visibilite.PUBLIC] + ([Visibilite.INTERNE] if user and user.is_authenticated else [])
    return doc.statut == Document.Statut.PUBLIE and doc.visibilite in levels
