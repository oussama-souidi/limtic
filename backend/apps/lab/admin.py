from django.contrib import admin

from .models import AxeRecherche, Encadrement, Etablissement, Membre

admin.site.register(Etablissement)


@admin.register(AxeRecherche)
class AxeAdmin(admin.ModelAdmin):
    list_display = ["intitule", "actif", "ordre"]
    prepopulated_fields = {"slug": ["intitule"]}


@admin.register(Membre)
class MembreAdmin(admin.ModelAdmin):
    list_display = ["nom", "prenom", "categorie", "grade", "statut"]
    list_filter = ["categorie", "grade", "statut"]
    search_fields = ["nom", "prenom"]
    filter_horizontal = ["axes"]
    exclude = ["cin_chiffre", "cin_hash"]


@admin.register(Encadrement)
class EncadrementAdmin(admin.ModelAdmin):
    list_display = ["etudiant", "type", "statut", "annee_premiere_inscription"]
    list_filter = ["type", "statut"]
    filter_horizontal = ["encadrants"]
