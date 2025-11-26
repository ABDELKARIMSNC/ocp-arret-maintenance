from django.contrib import admin
from .models import (
    Arret, Zone, Equipement, JourArret,
    Travail, Controle, PDRUtilisee, PhotoTravail
)


@admin.register(Arret)
class ArretAdmin(admin.ModelAdmin):
    list_display = ('nom', 'ligne_production', 'date_debut', 'date_fin_reelle')


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ('nom',)


@admin.register(Equipement)
class EquipementAdmin(admin.ModelAdmin):
    list_display = ('code', 'designation', 'zone')
    list_filter = ('zone',)


@admin.register(JourArret)
class JourArretAdmin(admin.ModelAdmin):
    list_display = ('arret', 'date')
    list_filter = ('arret',)


@admin.register(Travail)
class TravailAdmin(admin.ModelAdmin):
    list_display = ('jour', 'equipement', 'planifie_ou_imprevu', 'duree_heures')
    list_filter = ('planifie_ou_imprevu', 'equipement', 'jour__arret')


@admin.register(Controle)
class ControleAdmin(admin.ModelAdmin):
    list_display = ('travail', 'type_controle', 'conforme')


@admin.register(PDRUtilisee)
class PDRUtiliseeAdmin(admin.ModelAdmin):
    list_display = ('travail', 'reference_pdr', 'designation_pdr', 'quantite', 'type_changement')


@admin.register(PhotoTravail)
class PhotoTravailAdmin(admin.ModelAdmin):
    list_display = ('travail', 'legende')
