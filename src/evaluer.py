"""Etape 4 : choisir le candidat (grille ou AutoML), l'evaluer UNE fois sur le test, l'enregistrer.

- Le candidat est celui qui a la meilleure PR-AUC de validation (le test ne sert pas a choisir).
- Il est enregistre au registre MLflow avec l'alias « challenger » ; la promotion en « champion »
  est une decision separee (src/promouvoir.py), prise seulement s'il bat le champion actuel.
"""
import json
from datetime import datetime

import joblib
import mlflow
import skops.io
from mlflow import MlflowClient
from sklearn.linear_model import LogisticRegression

from src.commun import chemin, params, tracking_uri
from src.gain import ciblage_naif
from src.modelisation import charger, metriques, pipeline


def types_de_confiance(modele) -> list[str]:
    """MLflow enregistre au format skops (sur) : il refuse par defaut les types qu'il ne connait pas,
    par exemple sklearn.tree._tree.Tree des forets et du gradient boosting. Le modele vient d'etre
    entraine ici meme : on declare ses propres types comme fiables, et seulement ceux-la."""
    types = skops.io.get_untrusted_types(data=skops.io.dumps(modele))
    print("types declares fiables pour skops :", types or "aucun")
    return types


def main():
    p = params()
    X_train, y_train = charger("train")
    X_test, y_test = charger("test")

    manuel = json.load(open(chemin("reports/entrainement.json")))
    automl = json.load(open(chemin("reports/automl.json")))
    if automl["pr_auc"] > manuel["meilleur"]["pr_auc"]:
        origine, famille, modele = "automl", f"flaml-{automl['meilleur_estimateur']}", \
            joblib.load(chemin("models/automl.joblib"))
    else:
        origine, famille, modele = "grille", manuel["meilleur"]["famille"], \
            joblib.load(chemin("models/manuel.joblib"))

    m_test = metriques(y_test, modele.predict_proba(X_test)[:, 1], X_test, p["campagne"])
    ref_h = manuel["reference"]["hyper"]
    reference = pipeline(LogisticRegression(max_iter=2000, random_state=p["preparation"]["random_state"],
                                            **ref_h)).fit(X_train, y_train)
    m_ref = metriques(y_test, reference.predict_proba(X_test)[:, 1], X_test, p["campagne"])
    naif = ciblage_naif(y_test, X_test["Contract"], X_test["MonthlyCharges"], p["campagne"])

    # Echantillon de reference (distribution d'entrainement) : sert a la surveillance de la derive
    # et de fond pour les explications SHAP. Aucune colonne identifiante.
    ref_csv = chemin("models/reference.csv")
    X_train.sample(n=min(1000, len(X_train)), random_state=0).to_csv(ref_csv, index=False)

    mlflow.set_tracking_uri(tracking_uri())
    mlflow.set_experiment(p["mlflow"]["experience"])
    nom = p["mlflow"]["modele_enregistre"]
    with mlflow.start_run(run_name=f"evaluation-{famille}") as run:
        mlflow.set_tags({"famille": famille, "etape": "evaluation", "origine": origine})
        mlflow.log_metrics({f"test_{k}": v for k, v in m_test.items()})
        mlflow.log_metrics({f"test_reference_{k}": v for k, v in m_ref.items()})
        mlflow.log_metric("test_gain_naif", naif["gain_net"])
        mlflow.log_artifact(str(ref_csv), artifact_path="surveillance")
        info = mlflow.sklearn.log_model(modele, name="modele", registered_model_name=nom,
                                        input_example=X_test.head(3),
                                        skops_trusted_types=types_de_confiance(modele))
    version = str(info.registered_model_version)
    client = MlflowClient()
    client.set_registered_model_alias(nom, "challenger", version)
    client.set_model_version_tag(nom, version, "test_gain_net", str(m_test["gain_net"]))
    client.set_model_version_tag(nom, version, "test_pr_auc", str(m_test["pr_auc"]))

    joblib.dump(modele, chemin("models/model.joblib"))
    infos = {"nom": nom, "version": version, "alias": "challenger", "famille": famille,
             "run_id": run.info.run_id, "date": datetime.now().isoformat(timespec="seconds")}
    json.dump(infos, open(chemin("models/infos.json"), "w", encoding="utf-8"), indent=2)
    json.dump({**m_test, "famille": famille, "origine": origine, "version": version,
               "reference_pr_auc": m_ref["pr_auc"], "reference_gain_net": m_ref["gain_net"],
               "gain_naif": naif["gain_net"]},
              open(chemin("reports/metrics.json"), "w", encoding="utf-8"), indent=2)
    print(f"candidat {famille} -> version {version} (challenger) | test PR-AUC={m_test['pr_auc']} "
          f"gain={m_test['gain_net']} | reference gain={m_ref['gain_net']} | naif gain={naif['gain_net']}")


if __name__ == "__main__":
    main()
