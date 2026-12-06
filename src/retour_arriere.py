"""Retour arriere : l'alias « champion » revient sur la version precedente (alias « precedent »).

Usage : python -m src.retour_arriere              (revient a la version « precedent »)
        python -m src.retour_arriere --version 3  (revient a une version precise)
Ensuite : POST /v1/admin/recharger sur l'API (ou redemarrer le conteneur). Aucune reconstruction.
"""
import sys

from mlflow import MlflowClient

from src.commun import params, tracking_uri
from src.promouvoir import version_alias


def main():
    nom = params()["mlflow"]["modele_enregistre"]
    client = MlflowClient(tracking_uri=tracking_uri())
    actuel = version_alias(client, nom, "champion")
    if "--version" in sys.argv:
        cible = sys.argv[sys.argv.index("--version") + 1]
    else:
        precedent = version_alias(client, nom, "precedent")
        if precedent is None:
            sys.exit("aucune version « precedent » : preciser --version N")
        cible = precedent.version
    client.set_registered_model_alias(nom, "champion", cible)
    if actuel is not None:
        client.set_registered_model_alias(nom, "precedent", actuel.version)
    print(f"RETOUR ARRIERE : champion = version {cible} (avant : {actuel.version if actuel else 'aucune'})")


if __name__ == "__main__":
    main()
