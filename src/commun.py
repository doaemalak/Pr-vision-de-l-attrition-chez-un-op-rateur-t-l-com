"""Elements partages par tout le projet : schema des donnees, lecture des parametres, chemins."""
import os
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]

CIBLE = "Churn"
IDENTIFIANT = "customerID"           # retire des la preparation (loi 09-08 : minimisation)

NUMERIQUES = ["tenure", "MonthlyCharges", "TotalCharges"]
CATEGORIELLES = {
    "gender": ["Female", "Male"],
    "SeniorCitizen": [0, 1],
    "Partner": ["No", "Yes"],
    "Dependents": ["No", "Yes"],
    "PhoneService": ["No", "Yes"],
    "MultipleLines": ["No", "No phone service", "Yes"],
    "InternetService": ["DSL", "Fiber optic", "No"],
    "OnlineSecurity": ["No", "No internet service", "Yes"],
    "OnlineBackup": ["No", "No internet service", "Yes"],
    "DeviceProtection": ["No", "No internet service", "Yes"],
    "TechSupport": ["No", "No internet service", "Yes"],
    "StreamingTV": ["No", "No internet service", "Yes"],
    "StreamingMovies": ["No", "No internet service", "Yes"],
    "Contract": ["Month-to-month", "One year", "Two year"],
    "PaperlessBilling": ["No", "Yes"],
    "PaymentMethod": ["Bank transfer (automatic)", "Credit card (automatic)",
                      "Electronic check", "Mailed check"],
}
VARIABLES = NUMERIQUES + list(CATEGORIELLES)


def params():
    with open(RACINE / "params.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def chemin(relatif):
    return RACINE / relatif


def tracking_uri():
    """L'environnement l'emporte sur params.yaml (utile pour les tests et Docker)."""
    return os.getenv("MLFLOW_TRACKING_URI", params()["mlflow"]["tracking_uri"])
