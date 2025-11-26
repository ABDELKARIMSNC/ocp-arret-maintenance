from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.db.models import Prefetch
from django.contrib import messages
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
import json



from PIL import Image
import os

from .models import (
    Travail, Arret, Zone, Equipement,
    JourArret, Controle, PDRUtilisee, PhotoTravail
)
from .forms import (
    TravailForm, ZoneForm, EquipementForm,
    JourArretForm, ControleForm, PDRUtiliseeForm,
    PhotoTravailForm
)


# --------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------

def prepare_checklist_image(path):
    """
    Ouvre l'image de check-list.
    Si elle est au format paysage (plus large que haute),
    on la tourne de 90° pour qu'elle devienne verticale (portrait),
    puis on la sauvegarde dans un fichier *_rotated.ext.
    """
    try:
        img = Image.open(path)
    except Exception:
        return path  # en cas de problème, on utilise l'image originale

    if img.width > img.height:
        img = img.rotate(90, expand=True)
        base, ext = os.path.splitext(path)
        temp_path = base + "_rotated" + ext
        img.save(temp_path)
        return temp_path

    return path


# --------------------------------------------------------------------
# Accueil / Dashboard
# --------------------------------------------------------------------


def accueil(request):
    """
    Tableau de bord filtré par 'révision active' (Arret).
    L'utilisateur choisit un arrêt, tout le dashboard se filtre dessus.
    """
    arrets = Arret.objects.all().order_by('-date_debut')

    # --- lecture / mise à jour de l'arrêt actif dans la session ---
    active_id = request.session.get('active_arret_id')

    if request.method == 'POST' and 'arret_actif' in request.POST:
        chosen = request.POST.get('arret_actif')
        if chosen:
            try:
                active_id = int(chosen)
                request.session['active_arret_id'] = active_id
            except ValueError:
                active_id = None
                request.session.pop('active_arret_id', None)
        else:
            active_id = None
            request.session.pop('active_arret_id', None)

    active_arret = Arret.objects.filter(id=active_id).first()

    # Si aucun arrêt choisi, on renvoie un dashboard vide
    travaux_qs = Travail.objects.none()
    controles_qs = Controle.objects.none()

    if active_arret:
        travaux_qs = Travail.objects.filter(jour__arret=active_arret)
        controles_qs = Controle.objects.filter(travail__jour__arret=active_arret)

    # --------- derniers travaux pour le tableau ----------
    travaux = (
        travaux_qs
        .select_related('jour__arret', 'equipement')
        .order_by('-id')[:10]
    )

    # --------- DONUT : Planifié / Imprévu / Contrôles ----------
    stats_types = (
        travaux_qs
        .values('planifie_ou_imprevu')
        .annotate(total=Count('id'))
    )

    total_plan = 0
    total_impr = 0
    for s in stats_types:
        if s['planifie_ou_imprevu'] == 'PLAN':
            total_plan = s['total']
        else:
            total_impr = s['total']

    total_controles = controles_qs.count()
    donut_data = [total_plan, total_impr, total_controles]

    # --------- GRAPHIQUE MULTI-JOURS (7 dernières dates de cet arrêt) ----------
    dates_qs = (
        travaux_qs
        .values('jour__date')
        .distinct()
        .order_by('jour__date')
    )
    dates = [row['jour__date'] for row in dates_qs]
    if len(dates) > 7:
        dates = dates[-7:]

    travaux_par_jour = (
        travaux_qs
        .filter(jour__date__in=dates)
        .values('jour__date')
        .annotate(total=Count('id'))
    )
    controles_par_jour = (
        controles_qs
        .filter(travail__jour__date__in=dates)
        .values('travail__jour__date')
        .annotate(total=Count('id'))
    )

    travaux_dict = {row['jour__date']: row['total'] for row in travaux_par_jour}
    controles_dict = {row['travail__jour__date']: row['total'] for row in controles_par_jour}

    labels = []
    travaux_counts = []
    controles_counts = []
    for d in dates:
        labels.append(d.strftime('%d/%m'))
        travaux_counts.append(travaux_dict.get(d, 0))
        controles_counts.append(controles_dict.get(d, 0))

    context = {
        'arrets': arrets,
        'active_arret': active_arret,

        'travaux': travaux,
        'donut_data_json': json.dumps(donut_data),
        'chart_labels_json': json.dumps(labels),
        'chart_travaux_json': json.dumps(travaux_counts),
        'chart_controles_json': json.dumps(controles_counts),
    }
    return render(request, 'core/accueil.html', context)





# --------------------------------------------------------------------
# Travaux
# --------------------------------------------------------------------
def nouveau_travail(request):
    """
    Création d'un travail lié à :
    - la 'révision active' (Arret) choisie sur la page d'accueil,
    - un JourArret créé automatiquement à partir de la date choisie,
    - une PDR optionnelle,
    - une photo optionnelle.
    """
    active_id = request.session.get('active_arret_id')
    active_arret = Arret.objects.filter(id=active_id).first()

    if not active_arret:
        from django.contrib import messages
        messages.warning(request, "Veuillez d'abord choisir un arrêt de révision sur la page d'accueil.")
        return redirect('accueil')

    if request.method == 'POST':
        form = TravailForm(request.POST)
        if form.is_valid():
            travail = form.save(commit=False)

            # Date saisie depuis l'input type="date"
            date_str = request.POST.get('date_travail')
            if not date_str:
                from django.contrib import messages
                messages.error(request, "Veuillez choisir une date pour le jour d'arrêt.")
                return render(request, 'core/nouveau_travail.html', {
                    'form': form,
                    'active_arret': active_arret,
                })

            from datetime import date
            try:
                d = date.fromisoformat(date_str)
            except ValueError:
                from django.contrib import messages
                messages.error(request, "Date invalide.")
                return render(request, 'core/nouveau_travail.html', {
                    'form': form,
                    'active_arret': active_arret,
                })

            # Créer ou récupérer le JourArret
            jour_obj, created = JourArret.objects.get_or_create(
                arret=active_arret,
                date=d
            )

            travail.jour = jour_obj
            travail.save()

            # ---------- PDR ----------
            ref_pdr = request.POST.get('pdr_reference', '').strip()
            des_pdr = request.POST.get('pdr_designation', '').strip()
            qte_pdr = request.POST.get('pdr_quantite', '').strip()
            type_pdr = request.POST.get('pdr_type', '').strip()

            if ref_pdr or des_pdr or qte_pdr or type_pdr:
                try:
                    qte_val = int(qte_pdr) if qte_pdr else 1
                except ValueError:
                    qte_val = 1

                PDRUtilisee.objects.create(
                    travail=travail,
                    reference_pdr=ref_pdr,
                    designation_pdr=des_pdr,
                    quantite=qte_val,
                    type_changement=type_pdr
                )

            # ---------- PHOTO ----------
            photo_file = request.FILES.get('photo_image')
            photo_legende = request.POST.get('photo_legende', '').strip()

            if photo_file:
                PhotoTravail.objects.create(
                    travail=travail,
                    image=photo_file,
                    legende=photo_legende
                )

            from django.contrib import messages
            messages.success(request, "Travail enregistré pour l'arrêt : {}".format(active_arret.nom))
            return redirect('accueil')
    else:
        form = TravailForm()

    return render(request, 'core/nouveau_travail.html', {
        'form': form,
        'active_arret': active_arret,
    })
def nouveau_travail_atelier(request):
    """
    Version plein écran 'atelier' du formulaire de nouveau travail.
    Même logique que nouveau_travail, mais template différent et interface épurée.
    """
    active_id = request.session.get('active_arret_id')
    active_arret = Arret.objects.filter(id=active_id).first()

    if not active_arret:
        messages.warning(request, "Veuillez d'abord choisir un arrêt de révision sur la page d'accueil.")
        return redirect('accueil')

    if request.method == 'POST':
        form = TravailForm(request.POST)
        if form.is_valid():
            travail = form.save(commit=False)

            date_str = request.POST.get('date_travail')
            if not date_str:
                messages.error(request, "Veuillez choisir une date pour le jour d'arrêt.")
                return render(request, 'core/nouveau_travail_atelier.html', {
                    'form': form,
                    'active_arret': active_arret,
                })

            from datetime import date
            try:
                d = date.fromisoformat(date_str)
            except ValueError:
                messages.error(request, "Date invalide.")
                return render(request, 'core/nouveau_travail_atelier.html', {
                    'form': form,
                    'active_arret': active_arret,
                })

            jour_obj, created = JourArret.objects.get_or_create(
                arret=active_arret,
                date=d
            )

            travail.jour = jour_obj
            travail.save()

            # ---------- PDR ----------
            ref_pdr = request.POST.get('pdr_reference', '').strip()
            des_pdr = request.POST.get('pdr_designation', '').strip()
            qte_pdr = request.POST.get('pdr_quantite', '').strip()
            type_pdr = request.POST.get('pdr_type', '').strip()

            if ref_pdr or des_pdr or qte_pdr or type_pdr:
                try:
                    qte_val = int(qte_pdr) if qte_pdr else 1
                except ValueError:
                    qte_val = 1

                PDRUtilisee.objects.create(
                    travail=travail,
                    reference_pdr=ref_pdr,
                    designation_pdr=des_pdr,
                    quantite=qte_val,
                    type_changement=type_pdr
                )

            # ---------- PHOTO ----------
            photo_file = request.FILES.get('photo_image')
            photo_legende = request.POST.get('photo_legende', '').strip()

            if photo_file:
                PhotoTravail.objects.create(
                    travail=travail,
                    image=photo_file,
                    legende=photo_legende
                )

            messages.success(request, "Travail enregistré (mode atelier) pour : {}".format(active_arret.nom))
            return redirect('nouveau_travail_atelier')  # on reste en mode atelier
    else:
        form = TravailForm()

    return render(request, 'core/nouveau_travail_atelier.html', {
        'form': form,
        'active_arret': active_arret,
    })


def mode_scan_photo(request):
    """
    Page 'mode scan' pour ajouter rapidement une photo à un travail,
    surtout depuis téléphone / tablette (caméra).
    """
    active_id = request.session.get('active_arret_id')
    active_arret = Arret.objects.filter(id=active_id).first()

    travaux = Travail.objects.all().order_by('-id')
    if active_arret:
        travaux = travaux.filter(jour__arret=active_arret)

    last_photo = None

    if request.method == 'POST':
        travail_id = request.POST.get('travail')
        image = request.FILES.get('image')
        legende = request.POST.get('legende', '').strip()

        if not travail_id or not image:
            messages.error(request, "Sélectionne un travail et prends une photo.")
        else:
            travail = get_object_or_404(Travail, id=travail_id)
            last_photo = PhotoTravail.objects.create(
                travail=travail,
                image=image,
                legende=legende
            )
            messages.success(request, "Photo enregistrée pour le travail #{}.".format(travail.id))

    return render(request, 'core/mode_scan_photo.html', {
        'active_arret': active_arret,
        'travaux': travaux,
        'last_photo': last_photo,
    })

# --------------------------------------------------------------------
# Arrêts & rapport Word
# --------------------------------------------------------------------

def liste_arrets(request):
    """Liste des arrêts avec lien vers le rapport Word."""
    arrets = Arret.objects.all().order_by('-date_debut')
    return render(request, 'core/liste_arrets.html', {'arrets': arrets})


def rapport_arret_word(request, arret_id):
    """Génère un rapport Word détaillé pour un arrêt donné."""
    arret = get_object_or_404(Arret, id=arret_id)

    document = Document()

    # Titre principal
    document.add_heading(f"Rapport d'arrêt - {arret.nom}", level=1)
    document.add_paragraph(f"Ligne de production : {arret.ligne_production}")
    document.add_paragraph(f"Date début : {arret.date_debut}")
    document.add_paragraph(f"Date fin réelle : {arret.date_fin_reelle}")
    if arret.commentaire_general:
        document.add_paragraph(f"Commentaire général : {arret.commentaire_general}")

    document.add_heading("Travaux par jour", level=2)

    # Parcours des jours de l'arrêt
    jours = arret.jourarret_set.all().order_by('date')
    for jour in jours:
        document.add_heading(f"Jour : {jour.date}", level=3)

        travaux = jour.travail_set.all()
        if not travaux:
            document.add_paragraph("Aucun travail saisi pour ce jour.")
            continue

        for travail in travaux:
            # Résumé du travail
            p = document.add_paragraph(style='List Bullet')
            p.add_run(f"Équipement : {travail.equipement} | ")
            p.add_run(f"Type : {'Planifié' if travail.planifie_ou_imprevu == 'PLAN' else 'Imprévu'} | ")
            p.add_run(f"Durée (h) : {travail.duree_heures} | ")
            p.add_run(f"Travaux : {travail.description_travaux}")

            if travail.difficulte:
                document.add_paragraph(f"Difficultés : {travail.difficulte}")
            if getattr(travail, 'preconisation', None):
                # Même si on n'affiche plus ce champ dans le formulaire,
                # on le garde s'il existe dans le modèle.
                document.add_paragraph(f"Préconisations (travail) : {travail.preconisation}")

            # PDR utilisées
            pdrs = travail.pdrs.all()
            if pdrs:
                document.add_paragraph("PDR utilisées :")
                for pdr in pdrs:
                    document.add_paragraph(
                        f" - {pdr.reference_pdr} : {pdr.designation_pdr} "
                        f"(x{pdr.quantite}) - {pdr.type_changement}"
                    )

            # Contrôles réalisés
            controles = travail.controles.all()
            if controles:
                document.add_paragraph("Contrôles réalisés :")
                for c in controles:
                    document.add_paragraph(
                        f" - {c.type_controle} : mesuré={c.valeur_mesuree}, "
                        f"référence={c.valeur_reference}, conforme={c.conforme}"
                    )
                    if c.commentaire:
                        document.add_paragraph(f"   Commentaire : {c.commentaire}")
                    if getattr(c, 'preconisation', None):
                        document.add_paragraph(f"   Préconisation contrôle : {c.preconisation}")

                    # Si une check-list image est jointe, on crée une page dédiée
                    if c.checklist_fichier:
                        document.add_page_break()

                        try:
                            original_path = c.checklist_fichier.path
                            image_path = prepare_checklist_image(original_path)

                            paragraphe = document.add_paragraph()
                            run = paragraphe.add_run()
                            pic = run.add_picture(image_path)

                            # Dimensions maximales pour remplir la page
                            max_width = Inches(6.7)
                            max_height = Inches(9.2)

                            ratio = pic.height / pic.width if pic.width else 1
                            pic.width = max_width
                            pic.height = int(max_width * ratio)

                            if pic.height > max_height:
                                pic.height = max_height
                                pic.width = int(max_height / ratio)

                            paragraphe.alignment = WD_ALIGN_PARAGRAPH.CENTER

                        except Exception as e:
                            document.add_paragraph(f"(Erreur insertion check-list : {e})")

            # Photos de travail
            photos = travail.photos.all()
            if photos:
                document.add_paragraph("Photos du travail :")
                for photo in photos:
                    try:
                        document.add_picture(photo.image.path, width=Inches(2))
                    except Exception:
                        document.add_paragraph(f"[Photo non disponible : {photo.image.url}]")
                    if photo.legende:
                        document.add_paragraph(photo.legende)

    # Retour du fichier Word
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    )
    filename = f"rapport_arret_{arret.id}.docx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    document.save(response)
    return response


# --------------------------------------------------------------------
# Zones / Équipements / Jours d'arrêt
# --------------------------------------------------------------------

def zones(request):
    """Liste + création de zones."""
    zones_qs = Zone.objects.all().order_by('nom')

    if request.method == 'POST':
        form = ZoneForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('zones')
    else:
        form = ZoneForm()

    return render(request, 'core/zones.html', {'zones': zones_qs, 'form': form})


def equipements(request):
    """Liste + création d'équipements."""
    equipements_qs = (
        Equipement.objects
        .select_related('zone')
        .all()
        .order_by('zone__nom', 'code')
    )

    if request.method == 'POST':
        form = EquipementForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('equipements')
    else:
        form = EquipementForm()

    return render(request, 'core/equipements.html', {'equipements': equipements_qs, 'form': form})


def jours_arret(request):
    """Liste + création de jours d'arrêt."""
    jours = (
        JourArret.objects
        .select_related('arret')
        .all()
        .order_by('-date')
    )

    if request.method == 'POST':
        form = JourArretForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('jours_arret')
    else:
        form = JourArretForm()

    return render(request, 'core/jours_arret.html', {'jours': jours, 'form': form})


# --------------------------------------------------------------------
# Contrôles / PDR / Photos
# --------------------------------------------------------------------

def nouveau_controle(request):
    """
    Formulaire de création d'un contrôle.
    Peut recevoir ?travail=<id> pour pré-remplir le travail.
    """
    if request.method == 'POST':
        form = ControleForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('accueil')
    else:
        initial = {}
        travail_id = request.GET.get('travail')
        if travail_id:
            initial['travail'] = travail_id
        form = ControleForm(initial=initial)

    return render(request, 'core/nouveau_controle.html', {'form': form})


def nouvelle_pdr(request):
    """Formulaire de création d'une PDR utilisée."""
    if request.method == 'POST':
        form = PDRUtiliseeForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('accueil')
    else:
        form = PDRUtiliseeForm()

    return render(request, 'core/nouvelle_pdr.html', {'form': form})


def nouvelle_photo(request):
    """Formulaire d'ajout d'une photo liée à un travail."""
    if request.method == 'POST':
        form = PhotoTravailForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('accueil')
    else:
        form = PhotoTravailForm()

    return render(request, 'core/nouvelle_photo.html', {'form': form})


def liste_pdr_par_travail(request):
    """
    Affiche les PDR utilisées, regroupées par travail.
    """
    travaux = (
        Travail.objects
        .select_related('jour__arret', 'equipement')
        .prefetch_related('pdrs')  # related_name='pdrs' sur PDRUtilisee
        .order_by('-jour__date', 'equipement__zone__nom', 'equipement__code')
    )

    return render(request, 'core/liste_pdr_par_travail.html', {'travaux': travaux})
def recap_equipement(request, equipement_id):
    """
    Page récapitulative pour un équipement :
    - infos équipement
    - liste des travaux
    - contrôles / PDR liés
    """
    equipement = get_object_or_404(Equipement, id=equipement_id)

    travaux = (
        Travail.objects
        .filter(equipement=equipement)
        .select_related('jour__arret')
        .prefetch_related('controles', 'pdrs', 'photos')
        .order_by('-jour__date')
    )

    context = {
        'equipement': equipement,
        'travaux': travaux,
    }
    return render(request, 'core/recap_equipement.html', context)
