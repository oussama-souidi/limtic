from django.contrib import admin

from .models import Document, DocumentFichier, RequeteLog, TraitementJob


class FichierInline(admin.TabularInline):
    model = DocumentFichier
    extra = 0


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ["titre", "type", "annee", "statut", "visibilite", "cree_le"]
    list_filter = ["statut", "visibilite", "type"]
    search_fields = ["titre"]
    inlines = [FichierInline]


@admin.register(TraitementJob)
class TraitementJobAdmin(admin.ModelAdmin):
    list_display = ["document", "etape", "statut", "tentative", "cree_le"]
    list_filter = ["statut", "etape"]


admin.site.register(RequeteLog)
