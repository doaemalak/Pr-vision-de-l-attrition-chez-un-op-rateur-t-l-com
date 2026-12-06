"""Chargement du modele servi.

1. Si MODELE_URI est defini (ex. models:/telco-churn@champion) : le champion est lu dans le registre
   MLflow ; changer l'alias puis appeler POST /v1/admin/recharger suffit (retour arriere sans rebuild).
2. Sinon, ou si MLflow est injoignable : repli sur les fichiers locaux models/ (copies dans l'image).
"""
import json
import logging
import os
from pathlib import Path

import joblib
import pandas as pd

from src.explication import Explicateur

RACINE = Path(__file__).resolve().parents[1]
journal = logging.getLogger("churn-api")


class ModeleServi:
    def __init__(self):
        self.modele = None
        self.reference = None
        self.explicateur = None
        self.infos = {}

    def charger(self):
        uri = os.getenv("MODELE_URI")
        if uri:
            try:
                self._depuis_mlflow(uri)
            except Exception as e:                       # registre injoignable : on ne s'arrete pas
                journal.warning("MLflow indisponible (%s) : repli sur les fichiers locaux", e)
                self._depuis_fichiers()
        else:
            self._depuis_fichiers()
        self.explicateur = Explicateur(self.modele, self.reference)
        journal.info("modele charge : %s", self.infos)

    def _depuis_mlflow(self, uri: str):
        import mlflow
        from mlflow import MlflowClient
        mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"))
        nom, alias = uri.removeprefix("models:/").split("@")
        version = MlflowClient().get_model_version_by_alias(nom, alias)
        self.modele = mlflow.sklearn.load_model(uri)
        chemin_ref = mlflow.artifacts.download_artifacts(run_id=version.run_id,
                                                         artifact_path="surveillance/reference.csv")
        self.reference = pd.read_csv(chemin_ref)
        self.infos = {"nom": nom, "version": str(version.version), "alias": alias, "source": "mlflow",
                      "run_id": version.run_id}

    def _depuis_fichiers(self):
        dossier = Path(os.getenv("DOSSIER_MODELE", RACINE / "models"))
        self.modele = joblib.load(dossier / "model.joblib")
        self.reference = pd.read_csv(dossier / "reference.csv")
        infos = dossier / "infos.json"
        self.infos = json.load(open(infos)) if infos.exists() else {"version": "locale"}
        self.infos["source"] = "fichiers"

    @property
    def version(self) -> str:
        return str(self.infos.get("version", "?"))
