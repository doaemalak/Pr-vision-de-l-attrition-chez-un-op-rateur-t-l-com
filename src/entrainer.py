"""Etape 2 : grille d'experimentations, chaque configuration = une execution MLflow comparable.

Toutes les executions sont evaluees sur le MEME jeu de validation avec les MEMES metriques.
Le meilleur modele (PR-AUC de validation) est sauvegarde dans models/manuel.joblib.
"""
import itertools
import json

import joblib
import mlflow
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression

from src.commun import chemin, params, tracking_uri
from src.modelisation import charger, metriques, pipeline

FAMILLES = {
    "regression_logistique": lambda h, g: LogisticRegression(max_iter=2000, random_state=g, **h),
    "foret_aleatoire": lambda h, g: RandomForestClassifier(random_state=g, n_jobs=-1,
                                                           class_weight="balanced", **h),
    "gradient_boosting": lambda h, g: GradientBoostingClassifier(random_state=g, **h),
}


def configurations(grille: dict):
    for famille, hyper in grille.items():
        noms = list(hyper)
        for valeurs in itertools.product(*(hyper[n] for n in noms)):
            yield famille, dict(zip(noms, valeurs))


def main():
    p = params()
    graine = p["preparation"]["random_state"]
    X_train, y_train = charger("train")
    X_val, y_val = charger("validation")

    mlflow.set_tracking_uri(tracking_uri())
    mlflow.set_experiment(p["mlflow"]["experience"])

    resultats, meilleur = [], None
    for famille, hyper in configurations(p["entrainement"]):
        modele = pipeline(FAMILLES[famille](hyper, graine)).fit(X_train, y_train)
        m = metriques(y_val, modele.predict_proba(X_val)[:, 1], X_val, p["campagne"])
        with mlflow.start_run(run_name=f"{famille}-{len(resultats) + 1:02d}"):
            mlflow.set_tags({"famille": famille, "etape": "grille", "reference": famille ==
                             "regression_logistique"})
            mlflow.log_params({"famille": famille, **{k: str(v) for k, v in hyper.items()}})
            mlflow.log_metrics({f"val_{k}": v for k, v in m.items()})
        resultats.append({"famille": famille, "hyper": hyper, **m})
        print(f"{famille:22s} {hyper}  PR-AUC={m['pr_auc']}  gain={m['gain_net']}")
        if meilleur is None or m["pr_auc"] > meilleur[1]["pr_auc"]:
            meilleur = (modele, resultats[-1])

    chemin("models").mkdir(exist_ok=True)
    joblib.dump(meilleur[0], chemin("models/manuel.joblib"))
    reference = max((r for r in resultats if r["famille"] == "regression_logistique"),
                    key=lambda r: r["pr_auc"])
    json.dump({"executions": len(resultats), "meilleur": meilleur[1], "reference": reference,
               "toutes": resultats}, open(chemin("reports/entrainement.json"), "w", encoding="utf-8"), indent=2, default=str)
    print(f"{len(resultats)} executions ; meilleur : {meilleur[1]['famille']} PR-AUC={meilleur[1]['pr_auc']}")


if __name__ == "__main__":
    main()
