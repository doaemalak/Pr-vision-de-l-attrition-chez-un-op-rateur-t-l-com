"""Promotion : le challenger devient champion seulement s'il fait au moins aussi bien sur le test.

Usage : python -m src.promouvoir            (decision automatique sur le gain net de test)
        python -m src.promouvoir --forcer   (promotion manuelle, ex. premiere version)
L'API recharge le champion via POST /v1/admin/recharger, sans reconstruire l'image Docker.
"""
import sys

from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from src.commun import params, tracking_uri


def version_alias(client, nom, alias):
    try:
        return client.get_model_version_by_alias(nom, alias)
    except MlflowException:
        return None


def gain(version) -> float:
    return float(version.tags.get("test_gain_net", "-inf"))


def main():
    nom = params()["mlflow"]["modele_enregistre"]
    client = MlflowClient(tracking_uri=tracking_uri())
    challenger = version_alias(client, nom, "challenger")
    champion = version_alias(client, nom, "champion")
    if challenger is None:
        sys.exit("aucun challenger : lancer d'abord dvc repro")
    if champion is not None and champion.version == challenger.version:
        print(f"la version {champion.version} est deja champion")
        return
    forcer = "--forcer" in sys.argv
    if champion is None or forcer or gain(challenger) >= gain(champion):
        if champion is not None:
            client.set_registered_model_alias(nom, "precedent", champion.version)   # pour le retour arriere
        client.set_registered_model_alias(nom, "champion", challenger.version)
        print(f"PROMU : version {challenger.version} -> champion "
              f"(gain {gain(challenger)} contre {gain(champion) if champion else 'aucun champion'})")
    else:
        print(f"REFUSE : challenger v{challenger.version} (gain {gain(challenger)}) "
              f"ne bat pas champion v{champion.version} (gain {gain(champion)})")


if __name__ == "__main__":
    main()
