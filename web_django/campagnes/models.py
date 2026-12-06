from django.db import models


class Scoring(models.Model):
    """Historique : un scoring individuel ou une campagne (lot). Aucune donnee identifiante stockee."""
    TYPES = [("individuel", "Client individuel"), ("lot", "Campagne (lot)")]

    date = models.DateTimeField(auto_now_add=True)
    type = models.CharField(max_length=12, choices=TYPES)
    nb_clients = models.IntegerField(default=1)
    nb_cibles = models.IntegerField(default=0)
    budget = models.FloatField(null=True, blank=True)
    gain_estime = models.FloatField(null=True, blank=True)
    probabilite = models.FloatField(null=True, blank=True)     # scoring individuel
    niveau = models.CharField(max_length=10, blank=True)
    version_modele = models.CharField(max_length=20)
    id_requete = models.CharField(max_length=16)               # meme identifiant que le journal de l'API
    ciblage_csv = models.TextField(blank=True)                 # fichier de ciblage telechargeable

    class Meta:
        ordering = ["-date"]
