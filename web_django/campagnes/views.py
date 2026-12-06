import csv
import io

from django.http import Http404, HttpResponse
from django.shortcuts import render

from . import service
from .forms import ClientForm, LotForm
from .models import Scoring

NUMERIQUES = {"tenure": int, "MonthlyCharges": float, "TotalCharges": float, "SeniorCitizen": int}
COLONNES = list(ClientForm.base_fields)


def client(request):
    """Un client : risque, fourchette, 3 raisons en langage courant, version du modele."""
    form = ClientForm(request.POST or None)
    resultat = erreur = None
    if form.is_valid():
        try:
            resultat = service.expliquer(form.cleaned_data)
            Scoring.objects.create(type="individuel", probabilite=resultat["probabilite"],
                                   niveau=resultat["niveau"], version_modele=resultat["version_modele"],
                                   id_requete=resultat["id_requete"])
        except service.ErreurService as e:
            erreur = str(e)
    return render(request, "campagnes/client.html", {"form": form, "resultat": resultat, "erreur": erreur})


def lire_csv(fichier) -> list[dict]:
    """Lit le CSV et ne garde que les colonnes du modele (customerID, Churn... sont ignores)."""
    texte = fichier.read().decode("utf-8-sig")
    lignes = list(csv.DictReader(io.StringIO(texte)))
    if not lignes:
        raise ValueError("le fichier est vide")
    manquantes = [c for c in COLONNES if c not in lignes[0]]
    if manquantes:
        raise ValueError(f"colonnes manquantes : {', '.join(manquantes)}")
    clients = []
    for n, ligne in enumerate(lignes, start=2):
        try:
            clients.append({c: (NUMERIQUES[c](float(ligne[c].strip() or 0)) if c in NUMERIQUES
                                else ligne[c].strip()) for c in COLONNES})
        except ValueError:
            raise ValueError(f"ligne {n} : valeur numérique invalide")
    return clients


def lot(request):
    """Campagne mensuelle : scoring du fichier, ciblage selon le budget, gain estimé, fichier de ciblage."""
    form = LotForm(request.POST or None, request.FILES or None)
    resultat = erreur = scoring = None
    if form.is_valid():
        try:
            clients = lire_csv(form.cleaned_data["fichier"])
            resultat = service.scorer_lot(clients, form.cleaned_data["budget"])
            sortie = io.StringIO()
            ecrire = csv.writer(sortie)
            ecrire.writerow(["rang", "ligne_du_fichier", "probabilite", "niveau"])
            for c in resultat["cibles"]:
                ecrire.writerow([c["rang"], c["index"] + 2, c["probabilite"], c["niveau"]])
            scoring = Scoring.objects.create(
                type="lot", nb_clients=resultat["nb_clients"], nb_cibles=resultat["nb_cibles"],
                budget=resultat["budget"], gain_estime=resultat["gain_estime"],
                version_modele=resultat["version_modele"], id_requete=resultat["id_requete"],
                ciblage_csv=sortie.getvalue())
        except ValueError as e:
            erreur = f"Fichier mal formé : {e}"
        except service.ErreurService as e:
            erreur = str(e)
    return render(request, "campagnes/lot.html", {"form": form, "resultat": resultat, "erreur": erreur,
                                                  "scoring": scoring})


def ciblage(request, pk: int):
    s = Scoring.objects.filter(pk=pk, type="lot").first()
    if s is None:
        raise Http404
    r = HttpResponse(s.ciblage_csv, content_type="text/csv")
    r["Content-Disposition"] = f'attachment; filename="ciblage_{s.date:%Y%m%d}_{s.id_requete}.csv"'
    return r


def historique(request):
    return render(request, "campagnes/historique.html", {"scorings": Scoring.objects.all()[:200]})


def surveillance(request):
    try:
        contexte = {"derive": service.derive(), "infos": service.infos_modele()}
    except service.ErreurService as e:
        contexte = {"erreur": str(e)}
    return render(request, "campagnes/surveillance.html", contexte)
