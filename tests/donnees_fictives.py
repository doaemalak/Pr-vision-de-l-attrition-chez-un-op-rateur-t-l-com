"""Generateur de donnees fictives au format Telco : tests rapides, sans dependre du vrai jeu de donnees."""
import numpy as np
import pandas as pd

from src.commun import CATEGORIELLES


def generer(n: int = 800, graine: int = 0, brut: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(graine)
    df = pd.DataFrame({c: rng.choice(v, size=n) for c, v in CATEGORIELLES.items()})
    df["tenure"] = rng.integers(0, 73, size=n)
    df["MonthlyCharges"] = rng.uniform(18, 119, size=n).round(2)
    df["TotalCharges"] = (df["tenure"] * df["MonthlyCharges"]).round(2)
    # coherence : sans internet, les services internet valent « No internet service »
    sans_net = df["InternetService"] == "No"
    for c in ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
              "StreamingMovies"]:
        df.loc[sans_net, c] = "No internet service"
        df.loc[~sans_net & (df[c] == "No internet service"), c] = "No"
    df.loc[df["PhoneService"] == "No", "MultipleLines"] = "No phone service"
    df.loc[(df["PhoneService"] == "Yes") & (df["MultipleLines"] == "No phone service"), "MultipleLines"] = "No"
    # le risque depend du contrat, de l'anciennete et de la facture (comme dans le vrai jeu)
    logit = (-1.2 + 1.6 * (df["Contract"] == "Month-to-month") - 0.04 * df["tenure"]
             + 0.015 * (df["MonthlyCharges"] - 65) + 0.5 * (df["InternetService"] == "Fiber optic"))
    df["Churn"] = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    if brut:                                            # comme le CSV d'origine
        df.insert(0, "customerID", [f"{i:04d}-FAKE" for i in range(n)])
        df["Churn"] = df["Churn"].map({1: "Yes", 0: "No"})
        df["TotalCharges"] = df["TotalCharges"].astype(str)
        df.loc[df["tenure"] == 0, "TotalCharges"] = " "
    return df
