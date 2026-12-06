"""Tests du service d'inference : cas nominal, validation, authentification, lot, explication, derive."""
from tests.donnees_fictives import generer
from src.commun import VARIABLES


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["modele_charge"]


def test_prediction(client, entetes, un_client):
    r = client.post("/v1/predict", json=un_client, headers=entetes)
    assert r.status_code == 200
    corps = r.json()
    assert 0 <= corps["probabilite"] <= 1
    assert corps["niveau"] in {"faible", "moyen", "élevé"}
    assert corps["version_modele"] == "test"            # l'interface peut afficher la version


def test_prediction_deterministe(client, entetes, un_client):
    p1 = client.post("/v1/predict", json=un_client, headers=entetes).json()["probabilite"]
    p2 = client.post("/v1/predict", json=un_client, headers=entetes).json()["probabilite"]
    assert p1 == p2


def test_sans_cle(client, un_client):
    assert client.post("/v1/predict", json=un_client).status_code == 401


def test_mauvaise_cle(client, un_client):
    assert client.post("/v1/predict", json=un_client, headers={"X-API-Key": "faux"}).status_code == 401


def test_valeur_hors_bornes(client, entetes, un_client):
    r = client.post("/v1/predict", json=dict(un_client, tenure=-3), headers=entetes)
    assert r.status_code == 422


def test_categorie_inconnue(client, entetes, un_client):
    r = client.post("/v1/predict", json=dict(un_client, Contract="Weekly"), headers=entetes)
    assert r.status_code == 422


def test_champ_manquant(client, entetes, un_client):
    corps = {k: v for k, v in un_client.items() if k != "Contract"}
    assert client.post("/v1/predict", json=corps, headers=entetes).status_code == 422


def test_champ_inconnu(client, entetes, un_client):
    r = client.post("/v1/predict", json=dict(un_client, customerID="1234-ABCD"), headers=entetes)
    assert r.status_code == 422                         # aucun identifiant accepte (loi 09-08)


def test_explication_trois_facteurs(client, entetes, un_client):
    r = client.post("/v1/explain", json=un_client, headers=entetes)
    assert r.status_code == 200
    facteurs = r.json()["facteurs"]
    assert len(facteurs) == 3 and all(f["variable"] in VARIABLES for f in facteurs)


def test_lot_respecte_le_budget(client, entetes):
    clients = generer(300, graine=7)[VARIABLES].to_dict(orient="records")
    r = client.post("/v1/predict/batch", json={"clients": clients, "budget": 1000}, headers=entetes)
    assert r.status_code == 200
    corps = r.json()
    assert corps["nb_cibles"] == 50                     # 1000 $ / 20 $ par offre
    probas = [c["probabilite"] for c in corps["cibles"]]
    assert probas == sorted(probas, reverse=True)       # les plus a risque d'abord


def test_derive_disponible(client, entetes):
    r = client.get("/v1/surveillance/derive", headers=entetes)
    assert r.status_code == 200 and "alerte" in r.json()
