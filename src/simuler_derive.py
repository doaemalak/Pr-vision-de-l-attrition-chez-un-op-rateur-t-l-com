"""Prepare les lots de la demonstration de surveillance, et peut les envoyer a l'API.

- data/simulation/mois_normal.csv   : clients du jeu de test, sans modification
- data/simulation/mois_atypique.csv : hausse de 25 % des factures et bascule de 40 % des contrats
                                      annuels vers le contrat mensuel

Usage : python -m src.simuler_derive                      (cree les deux fichiers)
        python -m src.simuler_derive --envoyer atypique   (les envoie a l'API -> journal de predictions)
"""
import argparse
import os

import numpy as np
import pandas as pd
import requests

from src.commun import VARIABLES, chemin
from src.modelisation import charger


def creer():
    X, _ = charger("test")
    dossier = chemin("data/simulation")
    dossier.mkdir(parents=True, exist_ok=True)
    X.to_csv(dossier / "mois_normal.csv", index=False)
    rng = np.random.default_rng(0)
    atypique = X.copy()
    atypique["MonthlyCharges"] = (atypique["MonthlyCharges"] * 1.25).round(2)
    atypique["TotalCharges"] = (atypique["TotalCharges"] * 1.25).round(2)
    annuels = atypique.index[atypique["Contract"] != "Month-to-month"]
    bascule = rng.choice(annuels, size=int(0.4 * len(annuels)), replace=False)
    atypique.loc[bascule, "Contract"] = "Month-to-month"
    atypique.to_csv(dossier / "mois_atypique.csv", index=False)
    print("lots crees dans", dossier)


def envoyer(nom: str):
    url = os.getenv("API_URL", "http://127.0.0.1:8000")
    cle = os.environ["API_KEY"]
    df = pd.read_csv(chemin(f"data/simulation/mois_{nom}.csv"))[VARIABLES]
    r = requests.post(f"{url}/v1/predict/batch", headers={"X-API-Key": cle}, timeout=120,
                      json={"clients": df.to_dict(orient="records")})
    r.raise_for_status()
    print(f"{len(df)} clients envoyes ({nom}) ; {r.json()['nb_cibles']} cibles ; "
          f"gain estime {r.json()['gain_estime']} $")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--envoyer", choices=["normal", "atypique"])
    args = a.parse_args()
    if not chemin("data/simulation/mois_atypique.csv").exists() or not args.envoyer:
        creer()
    if args.envoyer:
        envoyer(args.envoyer)
