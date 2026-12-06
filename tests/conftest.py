"""Prepare un petit modele sur donnees fictives : les tests de l'API ne dependent ni de MLflow ni du vrai jeu."""
import json
import os
import sys
from pathlib import Path

import joblib
import pytest
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.commun import CIBLE, VARIABLES  # noqa: E402
from src.modelisation import pipeline  # noqa: E402
from tests.donnees_fictives import generer  # noqa: E402

CLE = "cle-de-test"


@pytest.fixture(scope="session")
def dossier_modele(tmp_path_factory):
    d = tmp_path_factory.mktemp("modele")
    df = generer(800)
    modele = pipeline(LogisticRegression(max_iter=1000)).fit(df[VARIABLES], df[CIBLE])
    joblib.dump(modele, d / "model.joblib")
    df[VARIABLES].to_csv(d / "reference.csv", index=False)
    json.dump({"nom": "telco-churn", "version": "test"}, open(d / "infos.json", "w"))
    return d


@pytest.fixture(scope="session")
def client(dossier_modele, tmp_path_factory):
    os.environ.update({"API_KEY": CLE, "DOSSIER_MODELE": str(dossier_modele),
                       "JOURNAL_PREDICTIONS": str(tmp_path_factory.mktemp("logs") / "predictions.jsonl"),
                       "LIMITE_PAR_MINUTE": "100000"})
    os.environ.pop("MODELE_URI", None)
    from fastapi.testclient import TestClient
    from api.main import app
    with TestClient(app) as c:                          # declenche le chargement du modele
        yield c


@pytest.fixture
def entetes():
    return {"X-API-Key": CLE}


@pytest.fixture
def un_client():
    ligne = generer(1, graine=3)[VARIABLES].iloc[0].to_dict()
    return {k: (v.item() if hasattr(v, "item") else v) for k, v in ligne.items()}
