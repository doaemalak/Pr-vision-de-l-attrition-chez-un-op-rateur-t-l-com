"""Comparaison facultative avec H2O AutoML (TP6), hors pipeline DVC car elle demande Java.

Meme jeu d'entrainement, meme jeu de validation et memes metriques que la grille et FLAML :
le resultat est journalise dans la meme experience MLflow pour etre compare dans l'interface.
Usage : python -m src.automl_h2o
"""
import json

import h2o
import mlflow
from h2o.automl import H2OAutoML

from src.commun import CIBLE, chemin, params, tracking_uri
from src.modelisation import charger, metriques


def main():
    p = params()
    X_train, y_train = charger("train")
    X_val, y_val = charger("validation")
    h2o.init(nthreads=-1, verbose=False)
    train = h2o.H2OFrame(X_train.assign(**{CIBLE: y_train.astype(str)}))
    train[CIBLE] = train[CIBLE].asfactor()
    aml = H2OAutoML(max_runtime_secs=p["automl"]["budget_secondes"], seed=p["preparation"]["random_state"],
                    sort_metric="AUCPR", exclude_algos=["DeepLearning"], verbosity=None)
    aml.train(y=CIBLE, training_frame=train)
    proba = aml.leader.predict(h2o.H2OFrame(X_val))["p1"].as_data_frame()["p1"].to_numpy()
    m = metriques(y_val, proba, X_val, p["campagne"])

    mlflow.set_tracking_uri(tracking_uri())
    mlflow.set_experiment(p["mlflow"]["experience"])
    with mlflow.start_run(run_name=f"h2o-{aml.leader.algo}"):
        mlflow.set_tags({"famille": f"automl-h2o-{aml.leader.algo}", "etape": "automl"})
        mlflow.log_params({"famille": "h2o", "meilleur_modele": aml.leader.model_id,
                           "budget_secondes": p["automl"]["budget_secondes"]})
        mlflow.log_metrics({f"val_{k}": v for k, v in m.items()})
    json.dump({"meilleur_modele": aml.leader.model_id, **m},
              open(chemin("reports/automl_h2o.json"), "w", encoding="utf-8"), indent=2)
    print("H2O :", aml.leader.model_id, "PR-AUC =", m["pr_auc"], "gain =", m["gain_net"])
    h2o.cluster().shutdown()


if __name__ == "__main__":
    main()
