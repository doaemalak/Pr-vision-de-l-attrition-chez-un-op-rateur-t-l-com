"""Mesure de latence de l'API en marche (locale ou conteneur) : p50, p95, p99 sur N requetes.

Usage : python -m tests.charge --n 1000        (API_URL et API_KEY lus dans l'environnement)
Lancer l'API avec LIMITE_PAR_MINUTE=100000 pendant la mesure, sinon la limite de debit renvoie des 429.
Resultat : reports/latence.json, a reporter dans le README (objectif O4 : p95 < 100 ms).
"""
import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests

from src.commun import VARIABLES, chemin
from tests.donnees_fictives import generer


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--n", type=int, default=1000)
    a.add_argument("--paralleles", type=int, default=1,
                   help="1 = latence d'une requete ; >1 = test de charge (un seul processus uvicorn)")
    args = a.parse_args()
    url = os.getenv("API_URL", "http://127.0.0.1:8000") + "/v1/predict"
    entetes = {"X-API-Key": os.environ["API_KEY"]}
    clients = generer(args.n, graine=11)[VARIABLES].to_dict(orient="records")
    session = requests.Session()

    def appel(corps):
        debut = time.perf_counter()
        r = session.post(url, json={k: (v.item() if hasattr(v, "item") else v) for k, v in corps.items()},
                         headers=entetes, timeout=10)
        return (time.perf_counter() - debut) * 1000, r.status_code

    with ThreadPoolExecutor(args.paralleles) as pool:
        resultats = list(pool.map(appel, clients))
    durees = np.array([d for d, _ in resultats])
    codes = [c for _, c in resultats]
    if 429 in codes:
        print("ATTENTION : reponses 429 -> relancer l'API avec LIMITE_PAR_MINUTE=100000 pour la mesure")
    mesure = {"requetes": args.n, "paralleles": args.paralleles, "erreurs": sum(c != 200 for c in codes),
              "codes": {str(c): codes.count(c) for c in sorted(set(codes))},
              "p50_ms": round(float(np.percentile(durees, 50)), 1),
              "p95_ms": round(float(np.percentile(durees, 95)), 1),
              "p99_ms": round(float(np.percentile(durees, 99)), 1)}
    chemin("reports").mkdir(exist_ok=True)
    json.dump(mesure, open(chemin("reports/latence.json"), "w", encoding="utf-8"), indent=2)
    print(mesure)


if __name__ == "__main__":
    main()
