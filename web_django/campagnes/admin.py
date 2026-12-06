from django.contrib import admin

from .models import Scoring


@admin.register(Scoring)
class ScoringAdmin(admin.ModelAdmin):
    list_display = ("date", "type", "nb_clients", "nb_cibles", "gain_estime", "niveau", "version_modele")
    list_filter = ("type", "version_modele")
