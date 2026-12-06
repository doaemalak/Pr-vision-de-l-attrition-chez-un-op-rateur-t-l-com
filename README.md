# Projet 18 — Prévision de l'attrition chez un opérateur télécom

Module MLOps (Déploiement d'applications intelligentes) — EMSI, 2026-2027 — binôme : Moumen Doae Malak et Laachir Haddi.

Chaque mois, le système classe les clients selon leur risque de résiliation et désigne ceux qu'il est
le plus rentable de cibler avec une offre de rétention, dans la limite d'un budget. Le modèle est servi
par **une seule API** utilisée par un **site web** (équipe marketing) et une **application mobile**
(conseiller, utilisable hors ligne). Analyse des besoins : [docs/Analyse_besoins_Projet18_Churn.pdf](docs/Analyse_besoins_Projet18_Churn.pdf).

## Architecture

```
data/raw (DVC) ─► pipeline DVC : preparer ─► entrainer (18 runs) ─► automl (FLAML) ─► evaluer ─► expliquer ─► sensibilite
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
Copy-Item .env.example .env        # puis remplacer API_KEY par une clé aléatoire :
python -c "import secrets; print(secrets.token_urlsafe(24))"
git init
dvc init
```

`requirements.txt` fixe `fastapi==0.150.0` car Prefect 3.9.0 exige fastapi < 0.151 ; l'image Docker de l'API,
qui n'embarque pas Prefect, garde `fastapi==0.162.0` (`api/requirements.txt`).

Télécharger le jeu Telco Customer Churn (voir [data/README.md](data/README.md)) dans
`data/raw/Telco-Customer-Churn.csv`, puis :

```powershell
dvc add data/raw/Telco-Customer-Churn.csv
dvc remote add -d stockage C:\dvcstore
dvc push                                   # copie des données et modèles dans le stockage DVC
git add . ; git commit -m "structure du projet + donnees v1"
```

## Lancer la chaîne complète

Toutes les commandes se lancent depuis la racine, **venv activé** (dvc appelle `python`).

```powershell
# Terminal 1 : serveur MLflow. --host 0.0.0.0 et --allowed-hosts sont nécessaires pour que le conteneur
# Docker de l'API le joigne par host.docker.internal (sinon : connexion refusée ou « Invalid Host header »)
mlflow server --backend-store-uri sqlite:///mlflow.db --host 0.0.0.0 --port 5000 --allowed-hosts "localhost:*,127.0.0.1:*,host.docker.internal:*"

# Terminal 2 : pipeline -> 18 runs + FLAML + challenger au registre + SHAP/Fairlearn
dvc repro
python -m src.promouvoir --forcer          # première version : challenger -> champion
python -m src.automl_h2o                   # facultatif : comparaison H2O (Java requis)

# API locale (champion lu dans MLflow si MODELE_URI est défini dans .env, sinon models/model.joblib)
uvicorn api.main:app --port 8000 --env-file .env

# ou dans Docker (le conteneur télécharge le champion depuis le registre MLflow au démarrage)
docker compose up --build
# port 8000 déjà pris sur le poste : $env:PORT_API=8001 ; docker compose up --build
# (et mettre ce port dans API_URL du .env et EXPO_PUBLIC_API_URL de app_mobile/.env)
```

Interfaces :

```powershell
# Site web : http://127.0.0.1:8001
cd web_django ; python manage.py migrate ; python manage.py runserver 8001

# Application mobile (une fois : npm install puis npx expo install --fix)
# app_mobile/.env (jamais versionné) :
#   EXPO_PUBLIC_API_URL=http://IP_DU_POSTE:8000   (téléphone sur le même wifi ; localhost pour le navigateur)
#   EXPO_PUBLIC_API_KEY=<même valeur que API_KEY du .env>
cd app_mobile ; npx expo start            # scanner le QR code avec Expo Go
cd app_mobile ; npx expo start --web      # ou dans le navigateur : http://localhost:8081
```

Le site web et l'API ne doivent pas partager un port : si l'API tourne sur 8001, lancer Django sur 8002.

## Tests et latence

```powershell
pytest -q                                  # 22 tests : données, gain, dérive, API (sans MLflow ni vraies données)
python -m tests.charge --n 1000            # p50/p95/p99 -> reports/latence.json (API lancée avec LIMITE_PAR_MINUTE=100000)
python -m tests.charge --n 1000 --paralleles 4
```

Latence mesurée le 6 décembre 2026 sur l'API **dans Docker** (champion v1, gradient boosting, 1 000 requêtes
`/v1/predict`, poste de développement Windows) :

| Mode | p50 | p95 | p99 | Erreurs |
|---|---|---|---|---|
| une requête à la fois (`reports/latence.json`) | 20,7 ms | **43,0 ms** | 74,0 ms | 0 |
| 4 requêtes simultanées (`reports/latence_4.json`) | 63,8 ms | 105,5 ms | 176,4 ms | 0 |

Objectif O4 (p95 < 100 ms pour une prédiction) **atteint**. Sous charge, un seul processus uvicorn met les
requêtes en file ; on monterait en charge avec plusieurs workers (`uvicorn --workers 4`) ou plusieurs conteneurs.

## Résultats (jeu de test, vraies données)

| Objectif | Résultat | Atteint |
|---|---|---|
| O1 précision parmi les clients ciblés ≥ 0,70 | 0,80 (100 clients ciblés) | oui |
| O2 PR-AUC > référence et ≥ 0,60 | 0,658 contre 0,629 (régression logistique) | oui |
| O3 gain net > ciblage naïf | 4 958 $ contre 1 633 $ | oui |
| O4 latence p95 < 100 ms | 43 ms | oui |
| O6 écart de ciblage ≤ 0,10 | genre 0,004 ; seniors 0,076 (expliqué dans la fiche modèle) | oui |

Analyse de sensibilité (`reports/sensibilite.json`, `reports/sensibilite_gain.png`) : 53 scénarios rentables
sur 60, le modèle bat le ciblage naïf dans 55 ; rentable dès 9 % d'acceptation ; le budget actuel est trop
petit (gain maximal en ciblant environ 510 clients du test au lieu de 100). Détails : [docs/fiche_modele.md](docs/fiche_modele.md).

## Surveillance, réentraînement, retour arrière

```powershell
python -m src.simuler_derive --envoyer normal      # lot normal -> journal de l'API
python -m src.simuler_derive --envoyer atypique    # factures +25 %, contrats mensuels -> dérive
python nodered/construire_flux.py                  # Node-RED lancé : alerte toutes les 60 s -> reports/alertes.log
python flows/flux_mensuel.py --clients data/simulation/mois_atypique.csv   # Prefect : scoring, dérive, dvc repro, promotion
python flows/flux_mensuel.py --clients data/simulation/mois_normal.csv --forcer-reentrainement   # nouvelle version même sans dérive
python -m src.promouvoir                           # challenger -> champion si son gain >= celui du champion
python -m src.retour_arriere                       # champion = version précédente
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/admin/recharger -Headers @{"X-API-Key"=$env:API_KEY}
```

## Déroulé de la démonstration (20 min)

| Temps | Contenu | Commandes / écran |
|---|---|---|
| 3 min | problème, métrique (gain net, PR-AUC, précision dans le budget), critère de succès, sensibilité | `docs/` |
| 4 min | `dvc repro`, comparaison des 18 runs + FLAML dans MLflow, promotion | `dvc repro`, MLflow UI, `src.promouvoir` |
| 4 min | site web (client, campagne CSV, historique) et mobile ; erreur provoquée : API coupée, mode avion | `web_django`, Expo Go |
| 3 min | lot atypique → alerte Node-RED → flux Prefect → nouveau champion → retour arrière | section ci-dessus |
| 2 min | explication SHAP d'un client, écarts d'équité, fiche modèle | `/v1/explain`, `reports/equite.json` |
| 4 min | questions | |
