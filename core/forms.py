from django import forms
from .models import (
    Travail, Zone, Equipement, JourArret,
    Controle, PDRUtilisee, PhotoTravail
)


from django import forms
from .models import Travail

class TravailForm(forms.ModelForm):
    class Meta:
        model = Travail
        # On laisse Django gérer tous les champs SAUF 'jour'
        exclude = ['jour']
        # Si tu préfères lister les champs, NE METS PAS 'jour' dans la liste
        # fields = ['equipement', 'description_travaux',
        #           'planifie_ou_imprevu', 'duree_heures', 'difficulte', 'preconisation']

class ZoneForm(forms.ModelForm):
    class Meta:
        model = Zone
        fields = ['nom']


class EquipementForm(forms.ModelForm):
    class Meta:
        model = Equipement
        fields = ['code', 'designation', 'zone']


class JourArretForm(forms.ModelForm):
    class Meta:
        model = JourArret
        fields = ['arret', 'date']


class ControleForm(forms.ModelForm):
    class Meta:
        model = Controle
        fields = [
            'travail',
            'type_controle',
            'valeur_mesuree',
            'valeur_reference',
            'conforme',
            'commentaire',
            'preconisation',
            'checklist_fichier',

        ]


class PDRUtiliseeForm(forms.ModelForm):
    class Meta:
        model = PDRUtilisee
        fields = [
            'travail',
            'reference_pdr',
            'designation_pdr',
            'quantite',
            'type_changement',
        ]


class PhotoTravailForm(forms.ModelForm):
    class Meta:
        model = PhotoTravail
        fields = ['travail', 'image', 'legende']
