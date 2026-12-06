"""Metrique metier : gain net d'une campagne de retention ciblee sur les k clients les plus a risque.

Gain net = somme, sur les clients cibles qui allaient vraiment partir,
           de (taux d'acceptation x marge mensuelle x duree conservee)
           - cout de l'offre x nombre de clients cibles.
Le seuil de decision n'est donc pas 0,5 : il est fixe par le budget (k = budget / cout de l'offre).
"""
import numpy as np


def nb_cibles(campagne: dict, nb_clients: int) -> int:
    """Lot reel (API) : autant d'offres que le budget en paie."""
    return int(min(nb_clients, campagne["budget"] // campagne["cout_offre"]))


def nb_cibles_evaluation(campagne: dict, nb_clients: int) -> int:
    """Jeu d'evaluation : le budget est prevu pour tout le portefeuille (clients_base) ; on cible la meme
    PROPORTION de clients dans un jeu de validation ou de test plus petit."""
    part = (campagne["budget"] // campagne["cout_offre"]) / campagne["clients_base"]
    return int(min(nb_clients, round(part * nb_clients)))


def gain_net(y_vrai, proba, mensualites, campagne: dict, k: int | None = None) -> dict:
    y_vrai = np.asarray(y_vrai)
    proba = np.asarray(proba)
    mensualites = np.asarray(mensualites, dtype=float)
    k = nb_cibles_evaluation(campagne, len(proba)) if k is None else int(k)
    ordre = np.argsort(-proba, kind="stable")[:k]       # les k clients au score le plus eleve
    partants = y_vrai[ordre] == 1
    valeur = (campagne["taux_acceptation"] * campagne["taux_marge"] * campagne["duree_mois"]
              * mensualites[ordre][partants]).sum()
    cout = campagne["cout_offre"] * k
    total_partants = max(int(y_vrai.sum()), 1)
    return {
        "k": k,
        "gain_net": round(float(valeur - cout), 2),
        "precision_k": round(float(partants.mean()) if k else 0.0, 4),
        "rappel_k": round(float(partants.sum() / total_partants), 4),
        "seuil": round(float(proba[ordre[-1]]), 4) if k else 1.0,
    }


def ciblage_naif(y_vrai, contrats, mensualites, campagne: dict) -> dict:
    """Regle actuelle a battre : cibler les clients au contrat mensuel, dans l'ordre du fichier,
    dans la meme limite de budget."""
    score = (np.asarray(contrats) == "Month-to-month").astype(float)
    return gain_net(y_vrai, score, mensualites, campagne)
