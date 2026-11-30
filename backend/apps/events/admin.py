from django.contrib import admin

from .models import Evenement, Intervenant, Photo


class PhotoInline(admin.TabularInline):
    model = Photo
    extra = 0


class IntervenantInline(admin.TabularInline):
    model = Intervenant
    extra = 0


@admin.register(Evenement)
class EvenementAdmin(admin.ModelAdmin):
    list_display = ["titre", "type", "date_debut", "organise_par_labo"]
    list_filter = ["type", "organise_par_labo"]
    inlines = [PhotoInline, IntervenantInline]
