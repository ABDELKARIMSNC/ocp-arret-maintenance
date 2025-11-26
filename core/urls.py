from django.urls import path
from . import views

urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('travaux/nouveau/', views.nouveau_travail, name='nouveau_travail'),

    path('arrets/', views.liste_arrets, name='liste_arrets'),
    path('arrets/<int:arret_id>/rapport-word/', views.rapport_arret_word, name='rapport_arret_word'),

    path('zones/', views.zones, name='zones'),
    path('equipements/', views.equipements, name='equipements'),
    path('equipements/<int:equipement_id>/', views.recap_equipement, name='recap_equipement'),

    path('jours/', views.jours_arret, name='jours_arret'),

    path('controles/nouveau/', views.nouveau_controle, name='nouveau_controle'),
    path('pdrs/nouvelle/', views.nouvelle_pdr, name='nouvelle_pdr'),
    path('pdrs/liste/', views.liste_pdr_par_travail, name='liste_pdr_par_travail'),

    path('photos/nouvelle/', views.nouvelle_photo, name='nouvelle_photo'),

    path('travaux/atelier/', views.nouveau_travail_atelier, name='nouveau_travail_atelier'),
    path('photos/scan/', views.mode_scan_photo, name='mode_scan_photo'),

    

]
