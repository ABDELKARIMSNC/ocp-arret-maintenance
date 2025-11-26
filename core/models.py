from django.db import models


class Arret(models.Model):
    nom = models.CharField(max_length=200)
    ligne_production = models.CharField(max_length=200)
    date_debut = models.DateField()
    date_fin_reelle = models.DateField(null=True, blank=True)
    commentaire_general = models.TextField(blank=True)

    def __str__(self):
        return f"{self.nom} - {self.ligne_production}"


class Zone(models.Model):
    nom = models.CharField(max_length=200)

    def __str__(self):
        return self.nom


class Equipement(models.Model):
    code = models.CharField(max_length=100)
    designation = models.CharField(max_length=200)
    zone = models.ForeignKey(Zone, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.code} - {self.designation}"


class JourArret(models.Model):
    arret = models.ForeignKey(Arret, on_delete=models.CASCADE)
    date = models.DateField()

    def __str__(self):
        return f"{self.arret.nom} - {self.date}"


class Travail(models.Model):
    PLANIFIE = 'PLAN'
    IMPREVU = 'IMP'
    TYPE_PLANIF = [
        (PLANIFIE, 'Planifié'),
        (IMPREVU, 'Imprévu'),
    ]

    jour = models.ForeignKey(JourArret, on_delete=models.CASCADE)
    equipement = models.ForeignKey(Equipement, on_delete=models.CASCADE)
    description_travaux = models.TextField()
    planifie_ou_imprevu = models.CharField(max_length=4, choices=TYPE_PLANIF)
    duree_heures = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    difficulte = models.TextField(blank=True)
    preconisation = models.TextField(blank=True)

    def __str__(self):
        return f"Travail {self.id} - {self.equipement}"


class Controle(models.Model):
    travail = models.ForeignKey(Travail, on_delete=models.CASCADE, related_name='controles')
    type_controle = models.CharField(max_length=100)
    valeur_mesuree = models.CharField(max_length=100, blank=True)
    valeur_reference = models.CharField(max_length=100, blank=True)
    conforme = models.BooleanField(default=True)
    commentaire = models.TextField(blank=True)
    preconisation = models.TextField(blank=True)
    checklist_fichier = models.FileField(upload_to='checklists_controle/', null=True, blank=True)  # <-- NOUVEAU

    def __str__(self):
        return f"{self.type_controle} - {self.travail}"


class PDRUtilisee(models.Model):
    travail = models.ForeignKey(Travail, on_delete=models.CASCADE, related_name='pdrs')
    reference_pdr = models.CharField(max_length=100)
    designation_pdr = models.CharField(max_length=200)
    quantite = models.IntegerField(default=1)
    type_changement = models.CharField(max_length=100, blank=True)  # préventif / correctif …

    def __str__(self):
        return f"{self.reference_pdr} x{self.quantite}"


class PhotoTravail(models.Model):
    travail = models.ForeignKey(Travail, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField(upload_to='photos_travaux/')
    legende = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"Photo travail {self.travail.id}"
