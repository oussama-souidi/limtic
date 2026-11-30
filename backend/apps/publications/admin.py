from django.contrib import admin

from .models import MotCle, Publication, PublicationAuteur, Venue

admin.site.register(Venue)
admin.site.register(MotCle)


class AuteurInline(admin.TabularInline):
    model = PublicationAuteur
    extra = 1


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):
    list_display = ["titre", "type", "annee", "statut"]
    list_filter = ["type", "statut", "annee"]
    search_fields = ["titre", "doi"]
    inlines = [AuteurInline]
    filter_horizontal = ["axes", "mots_cles"]
