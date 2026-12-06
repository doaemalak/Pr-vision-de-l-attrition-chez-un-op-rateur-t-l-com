"""Etape 3 : recherche automatique avec FLAML (TP5/TP6), comparee a la reference de la grille.

FLAML travaille sur les donnees deja transformees ; le meilleur estimateur est ensuite remis dans le
meme pipeline que les modeles manuels, pour etre servi et explique de la meme facon.
"""
import json

import joblib
import mlflow
from flaml import AutoML
from sklearn.pipeline import Pipeline

from src.commun import chemin, params, tracking_uri
from src.modelisation import charger, metriques, preprocesseur


def main():
    p = params()
    X_train, y_train = charger("train")
    X_val, y_val = charger("validation")
    prep = preprocesseur().fit(X_train)

    automl = AutoML()
    automl.fit(prep.transform(X_train), y_train.to_numpy(), task="classification",
               metric=p["automl"]["metrique"], time_budget=p["automl"]["budget_secondes"],
               estimator_list=["lgbm", "rf", "extra_tree", "lrl1"],
               seed=p["preparation"]["random_state"], verbose=0,
               log_file_name=str(chemin("reports/flaml.log")))
    modele = Pipeline([("prep", prep), ("clf", automl.model.estimator)])
    m = metriques(y_val, modele.predict_proba(X_val)[:, 1], X_val, p["campagne"])

    mlflow.set_tracking_uri(tracking_uri())
    mlflow.set_experiment(p["mlflow"]["experience"])
    with mlflow.start_run(run_name=f"flaml-{automl.best_estimator}"):
        mlflow.set_tags({"famille": f"automl-{automl.best_estimator}", "etape": "automl"})
        mlflow.log_params({"famille": "flaml", "meilleur_estimateur": automl.best_estimator,
                           "budget_secondes": p["automl"]["budget_secondes"],
                           **{f"hp_{k}": str(v) for k, v in automl.best_config.items()}})
        mlflow.log_metrics({f"val_{k}": v for k, v in m.items()})

    joblib.dump(modele, chemin("models/automl.joblib"))
    resume = {"meilleur_estimateur": automl.best_estimator, "config": automl.best_config,
              "essais_temps_s": round(automl.best_config_train_time, 2), **m}
    json.dump(resume, open(chemin("reports/automl.json"), "w", encoding="utf-8"), indent=2, default=str)
    print("FLAML :", automl.best_estimator, "PR-AUC =", m["pr_auc"], "gain =", m["gain_net"])


if __name__ == "__main__":
    main()
