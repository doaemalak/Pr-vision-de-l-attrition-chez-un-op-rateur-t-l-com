"""API d'inference du projet 18 : une seule API pour le site web (Django) et l'application mobile (Expo).

Reprend les pratiques du TP10/TP11 : cle d'API dans l'en-tete X-API-Key, limite de debit,
validation stricte des entrees, CORS lu dans l'environnement, journal sans donnee personnelle.
"""
import json
import logging
import math
import os
import secrets
import threading
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader

from api.modele import ModeleServi
from api.schemas import Cible, Client, Explication, Lot, Prediction, ResultatLot
from src.commun import VARIABLES, params
from src.derive import rapport

CLE_API = os.environ["API_KEY"]                                  # secret lu dans l'environnement
LIMITE = int(os.getenv("LIMITE_PAR_MINUTE", "120"))
JOURNAL_PREDICTIONS = Path(os.getenv("JOURNAL_PREDICTIONS", "logs/predictions.jsonl"))
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
journal = logging.getLogger("churn-api")

servi = ModeleServi()
verrou = threading.Lock()


@asynccontextmanager
async def demarrage(app: FastAPI):
    servi.charger()                                              # une seule fois, au demarrage
    yield


app = FastAPI(title="API de prevision de l'attrition", version="1.0.0", lifespan=demarrage)
ORIGINES = [o.strip() for o in os.getenv("ORIGINES_WEB", "").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=ORIGINES, allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type", "X-API-Key"])

schema_cle = APIKeyHeader(name="X-API-Key", auto_error=False)
appels = defaultdict(deque)


def verifier_cle(cle: str | None = Security(schema_cle)):
    if not cle or not secrets.compare_digest(cle, CLE_API):     # comparaison a temps constant
        raise HTTPException(status_code=401, detail="cle d'API absente ou invalide")
    return cle


def limiter_debit(cle: str = Depends(verifier_cle)):
    maintenant = time.time()
    fenetre = appels[cle]
    while fenetre and maintenant - fenetre[0] > 60:
        fenetre.popleft()
    if len(fenetre) >= LIMITE:
        raise HTTPException(status_code=429, detail="trop de requetes, reessayez dans une minute")
    fenetre.append(maintenant)


def niveau(p: float) -> str:
    return "faible" if p < 0.3 else "moyen" if p < 0.6 else "élevé"


def fourchette(p: float) -> str:
    bas = min(math.floor(p * 10) * 10, 90)
    return f"{bas} % - {bas + 10} %"


def tableau(clients: list[Client]) -> pd.DataFrame:
    return pd.DataFrame([c.model_dump() for c in clients])[VARIABLES]


def journaliser(X: pd.DataFrame, proba: np.ndarray, rid: str, duree_ms: float):
    """Une ligne par client : variables d'entree + score. Aucun identifiant (loi 09-08)."""
    JOURNAL_PREDICTIONS.parent.mkdir(parents=True, exist_ok=True)
    horodatage = datetime.now().isoformat(timespec="seconds")
    with verrou, open(JOURNAL_PREDICTIONS, "a", encoding="utf-8") as f:
        for ligne, p in zip(X.to_dict(orient="records"), proba):
            f.write(json.dumps({**ligne, "proba": round(float(p), 4), "version": servi.version,
                                "date": horodatage, "id_requete": rid}) + "\n")
    journal.info("prediction id=%s version=%s clients=%d duree_ms=%.1f", rid, servi.version, len(X), duree_ms)


def predire(X: pd.DataFrame) -> tuple[np.ndarray, str]:
    debut = time.perf_counter()
    proba = servi.modele.predict_proba(X)[:, 1]
    rid = uuid.uuid4().hex[:8]
    journaliser(X, proba, rid, (time.perf_counter() - debut) * 1000)
    return proba, rid


def reponse(p: float, rid: str) -> dict:
    return {"churn_probable": p >= 0.5, "probabilite": round(float(p), 4), "fourchette": fourchette(p),
            "niveau": niveau(p), "version_modele": servi.version, "id_requete": rid}


@app.get("/health")
def health():
    return {"statut": "ok", "modele_charge": servi.modele is not None, "version_modele": servi.version}


@app.get("/v1/model-info", dependencies=[Depends(limiter_debit)])
def model_info():
    return {**servi.infos, "variables": VARIABLES, "campagne": params()["campagne"]}


@app.post("/v1/predict", response_model=Prediction, dependencies=[Depends(limiter_debit)])
def predict(client: Client):
    proba, rid = predire(tableau([client]))
    return reponse(proba[0], rid)


@app.post("/v1/explain", response_model=Explication, dependencies=[Depends(limiter_debit)])
def explain(client: Client):
    X = tableau([client])
    proba, rid = predire(X)
    return {**reponse(proba[0], rid), "facteurs": servi.explicateur.facteurs(X, k=3)[0]}


@app.post("/v1/predict/batch", response_model=ResultatLot, dependencies=[Depends(limiter_debit)])
def predict_batch(lot: Lot):
    """Scoring mensuel : les k clients au score le plus eleve, k etant fixe par le budget."""
    camp = params()["campagne"]
    budget = lot.budget or camp["budget"]
    X = tableau(lot.clients)
    proba, rid = predire(X)
    k = int(min(len(X), budget // camp["cout_offre"]))
    ordre = np.argsort(-proba, kind="stable")[:k]
    valeur = (proba[ordre] * camp["taux_acceptation"] * camp["taux_marge"] * camp["duree_mois"]
              * X["MonthlyCharges"].to_numpy()[ordre]).sum()        # esperance : p x valeur conservee
    return ResultatLot(
        nb_clients=len(X), nb_cibles=k, budget=budget,
        gain_estime=round(float(valeur - k * camp["cout_offre"]), 2),
        seuil=round(float(proba[ordre[-1]]), 4) if k else 1.0,
        cibles=[Cible(rang=r + 1, index=int(i), probabilite=round(float(proba[i]), 4), niveau=niveau(proba[i]))
                for r, i in enumerate(ordre)],
        version_modele=servi.version, id_requete=rid)


@app.get("/v1/surveillance/derive", dependencies=[Depends(limiter_debit)])
def surveillance_derive(dernieres: int = 1000):
    """Compare les dernieres requetes journalisees a la distribution d'entrainement (PSI, KS)."""
    if not JOURNAL_PREDICTIONS.exists():
        return {"observations": 0, "alerte": False, "statut": "insuffisant", "message": "aucune requete"}
    with verrou:
        lignes = JOURNAL_PREDICTIONS.read_text(encoding="utf-8").splitlines()[-dernieres:]
    courant = pd.DataFrame([json.loads(l) for l in lignes])
    r = rapport(servi.reference, courant)
    r["version_modele"] = servi.version
    if "proba" in courant:
        r["score_moyen"] = round(float(courant["proba"].mean()), 4)
    return r


@app.post("/v1/admin/recharger", dependencies=[Depends(limiter_debit)])
def recharger():
    """Apres une promotion ou un retour arriere dans MLflow : recharge le champion sans redemarrer."""
    avant = servi.version
    servi.charger()
    return {"avant": avant, "apres": servi.version, "source": servi.infos.get("source")}
