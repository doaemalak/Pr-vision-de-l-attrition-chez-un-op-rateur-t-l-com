"""Couche service : toute la communication avec l'API est ici, et nulle part ailleurs (comme au TP11)."""
import requests
from django.conf import settings


class ErreurService(Exception):
    pass


MESSAGES = {
    401: "Site non autorisé par l'API (clé invalide).",
    422: "Données refusées par l'API : vérifiez les valeurs (colonnes, catégories, bornes).",
    429: "Trop de demandes, patientez une minute.",
}


def _appel(methode: str, chemin: str, delai: float = 10, **kwargs):
    try:
        r = requests.request(methode, f"{settings.API_URL}{chemin}", timeout=delai,
                             headers={"X-API-Key": settings.API_KEY}, **kwargs)
    except requests.Timeout:
        raise ErreurService("Le service de prédiction ne répond pas, réessayez.")
    except requests.RequestException:
        raise ErreurService("Service de prédiction indisponible, réessayez plus tard.")
    if r.ok:
        return r.json()
    raise ErreurService(MESSAGES.get(r.status_code, f"Erreur du service ({r.status_code})."))


def expliquer(client: dict) -> dict:
    return _appel("POST", "/v1/explain", json=client)


def scorer_lot(clients: list[dict], budget: float) -> dict:
    return _appel("POST", "/v1/predict/batch", delai=120, json={"clients": clients, "budget": budget})


def derive() -> dict:
    return _appel("GET", "/v1/surveillance/derive")


def infos_modele() -> dict:
    return _appel("GET", "/v1/model-info")
