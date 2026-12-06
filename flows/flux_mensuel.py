"""Flux Prefect mensuel (comme au TP7) : scoring de la campagne, controle de derive, reentrainement.

1. scorer       : envoie le fichier des clients du mois a l'API -> reports/ciblage_<date>.csv
2. derive       : interroge /v1/surveillance/derive (journal des predictions vs entrainement)
3. si alerte    : dvc repro (reessais automatiques) -> nouveau challenger dans MLflow
4. promouvoir   : le challenger devient champion seulement s'il bat le champion (src/promouvoir.py)
5. recharger    : l'API charge le nouveau champion sans redemarrer

Politique : on ne reentraine pas a chaque alerte si de nouvelles etiquettes ne sont pas disponibles ;
--forcer-reentrainement sert a la demonstration.

Usage : python flows/flux_mensuel.py --clients data/simulation/mois_atypique.csv [--forcer-reentrainement]
"""
import argparse
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv
from prefect import flow, get_run_logger, task

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
load_dotenv(RACINE / ".env")
from src.commun import VARIABLES  # noqa: E402

API = os.getenv("API_URL", "http://127.0.0.1:8000")
ENTETES = {"X-API-Key": os.getenv("API_KEY", "")}


def executer(commande: list[str]) -> str:
    r = subprocess.run(commande, cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(commande)} a echoue :\n{r.stderr[-800:]}")
    return r.stdout


@task(retries=2, retry_delay_seconds=10)
def scorer(fichier: str) -> dict:
    clients = pd.read_csv(RACINE / fichier)[VARIABLES]
    r = requests.post(f"{API}/v1/predict/batch", headers=ENTETES, timeout=300,
                      json={"clients": clients.to_dict(orient="records")})
    r.raise_for_status()
    res = r.json()
    sortie = RACINE / "reports" / f"ciblage_{date.today():%Y%m}.csv"
    pd.DataFrame(res["cibles"]).to_csv(sortie, index=False)
    get_run_logger().info(f"{res['nb_cibles']} clients cibles sur {res['nb_clients']}, "
                          f"gain estime {res['gain_estime']} $ -> {sortie.name}")
    return res


@task(retries=2, retry_delay_seconds=5)
def controler_derive() -> dict:
    r = requests.get(f"{API}/v1/surveillance/derive", headers=ENTETES, timeout=30)
    r.raise_for_status()
    rapport = r.json()
    get_run_logger().info(rapport["message"])
    return rapport


@task(retries=2, retry_delay_seconds=30)
def reentrainer(forcer: bool = False) -> str:
    # dvc ne rejoue que les etapes dont les donnees, le code ou les parametres ont change.
    # forcer : reevalue le candidat et l'enregistre comme nouvelle version (demo promotion / retour arriere)
    if forcer:
        get_run_logger().info(executer([sys.executable, "-m", "dvc", "repro", "-f", "-s", "evaluer"])[-800:])
    sortie = executer([sys.executable, "-m", "dvc", "repro"])     # le dvc du meme environnement
    get_run_logger().info(sortie[-800:])
    return "pipeline rejoue"


@task
def promouvoir() -> str:
    sortie = executer([sys.executable, "-m", "src.promouvoir"])
    get_run_logger().info(sortie)
    return sortie


@task(retries=2, retry_delay_seconds=5)
def recharger_api() -> dict:
    r = requests.post(f"{API}/v1/admin/recharger", headers=ENTETES, timeout=120)
    r.raise_for_status()
    get_run_logger().info(f"API rechargee : {r.json()}")
    return r.json()


@flow(name="campagne-mensuelle-churn", log_prints=True)
def campagne_mensuelle(clients: str, forcer_reentrainement: bool = False):
    scorer(clients)
    rapport = controler_derive()
    if rapport["alerte"] or forcer_reentrainement:
        reentrainer(forcer_reentrainement)
        if "PROMU" in promouvoir():
            recharger_api()
    else:
        get_run_logger().info("pas de derive : le champion actuel est conserve")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--clients", required=True)
    a.add_argument("--forcer-reentrainement", action="store_true")
    args = a.parse_args()
    campagne_mensuelle(args.clients, args.forcer_reentrainement)
