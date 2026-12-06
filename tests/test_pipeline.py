"""Tests des donnees, de la metrique metier et de la detection de derive."""
import numpy as np
import pandas as pd
import pytest

from src.commun import VARIABLES
from src.derive import rapport
from src.gain import gain_net, nb_cibles, nb_cibles_evaluation
from src.preparer import nettoyer, valider
from tests.donnees_fictives import generer

CAMPAGNE = {"budget": 100, "cout_offre": 20, "taux_marge": 0.3, "duree_mois": 12, "taux_acceptation": 0.3,
            "clients_base": 1000}
SURV = {"seuil_psi": 0.2, "seuil_part_derive": 0.3, "min_observations": 50}


def test_nettoyage_totalcharges_vides():
    df = nettoyer(generer(300, brut=True))
    assert df["TotalCharges"].dtype.kind == "f" and not df["TotalCharges"].isna().any()
    assert "customerID" not in df.columns              # minimisation des donnees
    assert set(df["Churn"].unique()) <= {0, 1}


def test_validation_accepte_donnees_propres():
    assert valider(nettoyer(generer(300, brut=True)))["lignes"] == 300


def test_validation_refuse_categorie_inconnue():
    df = nettoyer(generer(300, brut=True))
    df.loc[0, "Contract"] = "Weekly"
    with pytest.raises(ValueError, match="Contract"):
        valider(df)


def test_nb_cibles_fixe_par_le_budget():
    assert nb_cibles(CAMPAGNE, 1000) == 5
    assert nb_cibles(CAMPAGNE, 3) == 3


def test_nb_cibles_proportionnel_sur_un_jeu_de_test():
    # 5 offres pour un portefeuille de 1000 clients -> 0,5 % des clients d'un jeu de 400 = 2
    assert nb_cibles_evaluation(CAMPAGNE, 400) == 2


def test_gain_net():
    y = np.array([1, 0, 1, 0, 0, 0, 0])
    proba = np.array([0.9, 0.8, 0.7, 0.1, 0.1, 0.1, 0.1])
    mens = np.full(7, 100.0)
    g = gain_net(y, proba, mens, CAMPAGNE, k=3)
    # 2 partants cibles x 0,3 x 0,3 x 12 x 100 $ - 3 x 20 $ = 216 - 60
    assert g["gain_net"] == pytest.approx(156.0)
    assert g["rappel_k"] == 1.0 and g["precision_k"] == pytest.approx(2 / 3, abs=1e-4)


def test_modele_qui_ne_cible_personne_ne_gagne_rien():
    y = np.array([1, 1, 0])
    assert gain_net(y, np.zeros(3), np.full(3, 50.0), CAMPAGNE, k=0)["gain_net"] == 0


def test_pas_de_derive_sur_la_meme_distribution():
    ref = generer(1000, graine=1)[VARIABLES]
    cur = generer(500, graine=2)[VARIABLES]
    assert rapport(ref, cur, SURV)["alerte"] is False


def test_derive_detectee():
    ref = generer(1000, graine=1)[VARIABLES]
    cur = generer(500, graine=2)[VARIABLES]
    cur["MonthlyCharges"] = cur["MonthlyCharges"] * 1.5
    cur["Contract"] = "Month-to-month"
    r = rapport(ref, cur, SURV)
    assert r["alerte"] is True and "MonthlyCharges" in r["variables_derive"]


def test_derive_trop_peu_d_observations():
    ref = generer(1000)[VARIABLES]
    assert rapport(ref, ref.head(10), SURV)["statut"] == "insuffisant"
