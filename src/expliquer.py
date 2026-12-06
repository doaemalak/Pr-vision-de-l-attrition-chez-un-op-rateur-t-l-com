"""Etape 5 : explicabilite globale (SHAP), equite (Fairlearn) et recherche de variables proxy.

Sorties : reports/explicabilite.json, reports/importance_shap.png, reports/equite.json.
Ces resultats alimentent la fiche modele (docs/fiche_modele.md).
"""
import json

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from fairlearn.metrics import (MetricFrame, demographic_parity_difference, equalized_odds_difference,
                               selection_rate)
from sklearn.metrics import recall_score

from src.commun import CATEGORIELLES, chemin, params
from src.explication import LIBELLES, Explicateur
from src.gain import nb_cibles_evaluation
from src.modelisation import charger


def cramers_v(a: pd.Series, b: pd.Series) -> float:
    """Association entre deux variables categorielles (0 = aucune, 1 = totale)."""
    table = pd.crosstab(a, b).to_numpy().astype(float)
    if table.shape[0] < 2 or table.shape[1] < 2:
        return 0.0
    n = table.sum()
    attendu = table.sum(1, keepdims=True) @ table.sum(0, keepdims=True) / n
    chi2 = ((table - attendu) ** 2 / attendu).sum()
    return float(np.sqrt(chi2 / (n * (min(table.shape) - 1))))


def main():
    p = params()
    modele = joblib.load(chemin("models/model.joblib"))
    X_test, y_test = charger("test")
    proba = modele.predict_proba(X_test)[:, 1]

    # 1. Explication globale : importance SHAP moyenne par variable d'origine
    explicateur = Explicateur(modele, pd.read_csv(chemin("models/reference.csv")))
    echantillon = X_test.sample(n=min(500, len(X_test)), random_state=0)
    importance = explicateur.contributions(echantillon).abs().mean().sort_values(ascending=False)
    importance.iloc[::-1].rename(LIBELLES).plot.barh(figsize=(7, 6), color="#2E7D9A")
    plt.xlabel("|valeur SHAP| moyenne")
    plt.title("Importance globale des variables")
    plt.tight_layout()
    plt.savefig(chemin("reports/importance_shap.png"), dpi=120)
    exemple = explicateur.facteurs(X_test.head(1))[0]

    # 2. Equite : la decision « cibler » est prise pour les k clients au score le plus eleve
    k = nb_cibles_evaluation(p["campagne"], len(proba))
    cible = np.zeros(len(proba), dtype=int)
    cible[np.argsort(-proba, kind="stable")[:k]] = 1
    equite = {}
    X_all = pd.concat([charger("train")[0], X_test], ignore_index=True)
    for groupe in p["equite"]["groupes"]:
        sensible = X_test[groupe].astype(str)
        mf = MetricFrame(metrics={"taux_ciblage": selection_rate, "rappel": recall_score},
                         y_true=y_test, y_pred=cible, sensitive_features=sensible)
        dpd = float(demographic_parity_difference(y_test, cible, sensitive_features=sensible))
        equite[groupe] = {
            "par_groupe": mf.by_group.round(4).to_dict(orient="index"),
            "ecart_taux_ciblage": round(dpd, 4),
            "ecart_equalized_odds": round(float(equalized_odds_difference(y_test, cible,
                                                                          sensitive_features=sensible)), 4),
            "a_justifier": dpd > p["equite"]["ecart_max"],
        }
        # 3. Variables proxy : d'autres variables qui « contiennent » la variable sensible
        assoc = {v: round(cramers_v(X_all[groupe], X_all[v]), 3)
                 for v in CATEGORIELLES if v != groupe}
        equite[groupe]["proxys_cramers_v"] = dict(sorted(assoc.items(), key=lambda t: -t[1])[:5])

    json.dump({"importance_globale": importance.round(4).to_dict(), "exemple_client_test_0": exemple},
              open(chemin("reports/explicabilite.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    json.dump(equite, open(chemin("reports/equite.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("top 5 SHAP :", list(importance.index[:5]))
    for g, e in equite.items():
        print(f"equite {g} : ecart de taux de ciblage = {e['ecart_taux_ciblage']}"
              f"{'  -> A JUSTIFIER' if e['a_justifier'] else ''}")


if __name__ == "__main__":
    main()
