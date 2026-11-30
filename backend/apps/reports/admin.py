from django.contrib import admin

from . import models

for m in (models.Campagne, models.Brevet, models.ObtentionVegetale, models.Habilitation,
          models.Convention, models.Projet, models.TableCorrespondance, models.GabaritRapport):
    admin.site.register(m)
