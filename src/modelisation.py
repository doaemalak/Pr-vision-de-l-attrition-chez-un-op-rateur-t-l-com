"""Construction des pipelines scikit-learn et calcul des metriques, partages par entrainer, automl et evaluer."""
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import average_precision_score, f1_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.commun import CATEGORIELLES, CIBLE, NUMERIQUES, VARIABLES, chemin, params
from src.gain import gain_net


def preprocesseur() -> ColumnTransformer:
    return ColumnTransformer([
        ("num", StandardScaler(), NUMERIQUES),
        ("cat", OneHotEncoder(categories=[CATEGORIELLES[c] for c in CATEGORIELLES],
                              handle_unknown="ignore", sparse_output=False), list(CATEGORIELLES)),
    ])


def pipeline(classifieur) -> Pipeline:
    return Pipeline([("prep", preprocesseur()), ("clf", classifieur)])


def charger(nom: str):
    df = pd.read_csv(chemin(params()["donnees"]["prepare"]) / f"{nom}.csv")
    return df[VARIABLES], df[CIBLE]


def metriques(y, proba, X, campagne: dict) -> dict:
    """PR-AUC et ROC-AUC (classement), rappel et F1 au seuil 0,5 (pour information),
    et surtout les metriques au seuil fixe par le budget (gain net, rappel_k, precision_k)."""
    m = {
        "pr_auc": round(float(average_precision_score(y, proba)), 4),
        "roc_auc": round(float(roc_auc_score(y, proba)), 4),
        "rappel_05": round(float(recall_score(y, proba >= 0.5)), 4),
        "f1_05": round(float(f1_score(y, proba >= 0.5)), 4),
    }
    g = gain_net(y, proba, X["MonthlyCharges"], campagne)
    m.update({"gain_net": g["gain_net"], "rappel_k": g["rappel_k"], "precision_k": g["precision_k"],
              "k": g["k"], "seuil_budget": g["seuil"]})
    return m
