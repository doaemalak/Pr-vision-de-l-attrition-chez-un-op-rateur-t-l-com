# Projet 18 — Prévision de l'attrition chez un opérateur télécom

Module MLOps (Déploiement d'applications intelligentes) — EMSI, 2026-2027 — binôme : _à compléter_.

Chaque mois, le système classe les clients selon leur risque de résiliation et désigne ceux qu'il est
le plus rentable de cibler avec une offre de rétention, dans la limite d'un budget. Le modèle est servi
par **une seule API** utilisée par un **site web** (équipe marketing) et une **application mobile**
(conseiller, utilisable hors ligne). Analyse des besoins : [docs/Analyse_besoins_Projet18_Churn.pdf](docs/Analyse_besoins_Projet18_Churn.pdf).

## Architecture

```
data/raw (DVC) ─► pipeline DVC : preparer ─► entrainer (18 runs) ─► automl (FLAML) ─► evaluer ─► expliquer
                                                     │                                   │
                                                     └──────── MLflow : runs, registre, alias champion/challenger
                                                                                         │
                         API FastAPI (Docker) ◄── charge le « champion » ────────────────┘
                     /v1/predict  /v1/explain  /v1/predict/batch  /v1/surveillance/derive
                        │                 │                               │
              site Django (web)   app Expo (mobile)          Node-RED (alerte) + Prefect (réentraînement)
```

## Un outil par phase (tous vus en TP)

| Phase | Outil | Où dans le dépôt | TP |
|---|---|---|---|
| 1. Fondamentaux | cadrage, métrique métier (gain net) | `docs/`, `params.yaml`, `src/gain.py` | 1, 2 |
| 2. Boîte à outils | Git, venv, requirements figés | `requirements.txt` | 1 |
| 3. MLflow | suivi, registre, alias, retour arrière | `src/entrainer.py`, `src/evaluer.py`, `src/promouvoir.py`, `src/retour_arriere.py` | 1, 3, 6 |
| 4. DVC | données versionnées, pipeline rejouable | `dvc.yaml`, `data/` | 4 |
| 5. AutoML | référence logistique vs FLAML (+ H2O facultatif) | `src/automl.py`, `src/automl_h2o.py` | 5, 6 |
| 6. Explicabilité | SHAP, Fairlearn, fiche modèle | `src/explication.py`, `src/expliquer.py`, `docs/fiche_modele.md` | 8 |
| 7. Docker | image ordonnée pour le cache | `api/Dockerfile`, `docker-compose.yml` | 9 |
| 8. API | FastAPI, Pydantic, clé API, pytest, latence | `api/`, `tests/` | 10 |
| 9. Web et mobile | Django + Expo (React Native) | `web_django/`, `app_mobile/` | 11 |
| 10. Industrialisation | dérive (PSI, KS), Prefect, Node-RED | `src/derive.py`, `flows/`, `nodered/` | 7 |

## Installation (une fois)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env        # puis changer API_KEY dans .env
git init
dvc init
```

Télécharger le jeu Telco Customer Churn (voir [data/README.md](data/README.md)) dans
`data/raw/Telco-Customer-Churn.csv`, puis :

```powershell
dvc add data/raw/Telco-Customer-Churn.csv
dvc remote add -d stockage C:\dvcstore
git add . ; git commit -m "structure du projet + donnees v1"
```

## Lancer la chaîne complète

Toutes les commandes se lancent depuis la racine, **venv activé** (dvc appelle `python`).

```powershell
# Terminal 1 : serveur MLflow (comme aux TP)
mlflow server --backend-store-uri sqlite:///mlflow.db --port 5000

# Terminal 2 : pipeline -> 18 runs + FLAML + challenger au registre + SHAP/Fairlearn
dvc repro
python -m src.promouvoir --forcer          # première version : challenger -> champion
python -m src.automl_h2o                   # facultatif : comparaison H2O (Java requis)

# API locale (champion lu dans MLflow si MODELE_URI est défini dans .env, sinon models/model.joblib)
uvicorn api.main:app --port 8000 --env-file .env

# ou dans Docker
docker compose up --build
```

Interfaces :

```powershell
# Site web : http://127.0.0.1:8001
cd web_django ; python manage.py migrate ; python manage.py runserver 8001

# Application mobile (une fois : npm install puis npx expo install --fix)
cd app_mobile ; npx expo start            # scanner le QR code avec Expo Go ; régler src/config.js
```

## Tests et latence

```powershell
pytest -q                                  # 22 tests : données, gain, dérive, API (sans MLflow ni vraies données)
python -m tests.charge --n 1000            # p50/p95/p99 -> reports/latence.json (API lancée avec LIMITE_PAR_MINUTE=100000)
```

## Surveillance, réentraînement, retour arrière

```powershell
python -m src.simuler_derive --envoyer normal      # lot normal -> journal de l'API
python -m src.simuler_derive --envoyer atypique    # factures +25 %, contrats mensuels -> dérive
python nodered/construire_flux.py                  # Node-RED lancé : alerte toutes les 60 s -> reports/alertes.log
python flows/flux_mensuel.py --clients data/simulation/mois_atypique.csv   # Prefect : scoring, dérive, dvc repro, promotion
python -m src.retour_arriere                       # champion = version précédente
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/admin/recharger -Headers @{"X-API-Key"=$env:API_KEY}
```

## Déroulé de la démonstration (20 min)

| Temps | Contenu | Commandes / écran |
|---|---|---|
| 3 min | problème, métrique (gain net, PR-AUC, rappel dans le budget), critère de succès | `docs/` |
| 4 min | `dvc repro`, comparaison des 18 runs + FLAML dans MLflow, promotion | `dvc repro`, MLflow UI, `src.promouvoir` |
| 4 min | site web (client, campagne CSV, historique) et mobile ; erreur provoquée : API coupée, mode avion | `web_django`, Expo Go |
| 3 min | lot atypique → alerte Node-RED → flux Prefect → nouveau champion → retour arrière | section ci-dessus |
| 2 min | explication SHAP d'un client, écarts d'équité, fiche modèle | `/v1/explain`, `reports/equite.json` |
| 4 min | questions | |
