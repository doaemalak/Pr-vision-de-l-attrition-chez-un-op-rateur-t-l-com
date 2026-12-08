# Déroulé de la soutenance à deux voix (20 min)

Répétition à blanc faite le 8 décembre 2026 : toutes les commandes ci-dessous ont été lancées et ont donné
le résultat indiqué dans la colonne « On doit voir ».

## Répartition

| Bloc | Durée | Qui | Support |
|---|---|---|---|
| Diapositives 1 à 8 : problème, objectifs, architecture, outils, données, modèle, résultats | 6 min | **Moumen Doae Malak** | présentation |
| Diapositives 9 à 16 : gain net, SHAP, équité, registre, API, applications, surveillance, limites | 6 min | **Laachir Haddi** | présentation |
| Démo 1 et 2 : pipeline, MLflow, site web | 3 min | **Moumen Doae Malak** | terminal, navigateur |
| Démo 3 à 5 : mobile, dérive, retour arrière | 3 min | **Laachir Haddi** | téléphone, terminal |
| Questions | 2 min et plus | selon le domaine (voir en bas) | document questions-réponses |

Celui qui ne parle pas tient le clavier : il prépare la commande suivante pendant que l'autre explique.

## Avant d'entrer dans la salle (15 min avant)

1. Brancher le PC sur le secteur et **désactiver la mise en veille** (Paramètres → Système → Alimentation : écran et veille sur « Jamais ») : une mise en veille fige l'API et toute la démo. Ouvrir Docker Desktop.
2. Se connecter **au partage de connexion d'un des deux téléphones**, PC et téléphone ensemble : le Wi-Fi de l'école
   peut isoler les appareils entre eux, et l'IP du PC y sera différente.
3. Dans un terminal PowerShell, à la racine du dépôt, charger les variables :

   ```powershell
   Get-Content .env | ForEach-Object { if ($_ -match '^([^#=]+)=(.*)$') { Set-Item "env:$($matches[1])" $matches[2] } }
   ```

4. Lancer les services (un terminal chacun) — commandes détaillées dans le README :
   MLflow (port 5000), API Docker (`$env:PORT_API=8001; docker compose up -d`), Django (8002, avec `API_URL=http://127.0.0.1:8001`),
   Prefect (4200), Node-RED (1880, puis `python nodered/construire_flux.py`).
5. Vérifier l'API : `Invoke-RestMethod http://127.0.0.1:8001/health` → `statut ok`, `version_modele 1`.
6. **Mobile** : relever l'IP du PC (`ipconfig`, ligne « Adresse IPv4 » du Wi-Fi), la mettre dans `app_mobile/.env`
   (`EXPO_PUBLIC_API_URL=http://<IP>:8001`), puis dans `app_mobile` : `npx expo start --lan --clear`.
   Ouvrir l'application dans Expo Go (scanner le QR code) et faire **une** évaluation pour remplir le cache.
7. Remettre la surveillance à « stable » : `python -m src.simuler_derive --envoyer normal`.
8. Ouvrir à l'avance les onglets : MLflow `http://127.0.0.1:5000`, site `http://127.0.0.1:8002`,
   Node-RED `http://127.0.0.1:1880`, Prefect `http://127.0.0.1:4200`, et `reports/alertes.log` dans l'éditeur.

## La démonstration

| # | Qui | Commande / action | On doit voir | Phrase à dire |
|---|---|---|---|---|
| 1a | Doae Malak | `dvc dag` | les 6 étapes du pipeline | « Le pipeline est décrit dans dvc.yaml, chaque étape déclare ses entrées et ses sorties. » |
| 1b | Doae Malak | `dvc repro` | « Data and pipelines are up to date » en 5 s | « Rien n'a changé, donc DVC ne recalcule rien : c'est la preuve que le résultat est reproductible. » |
| 1c | Doae Malak | MLflow : expérience, trier par PR-AUC ; puis Models → telco-churn | 18 runs ; alias champion = 1, challenger = 2 | « Chaque essai est tracé ; l'API charge l'alias champion, pas un fichier. » |
| 2 | Doae Malak | Site : page Campagne, charger `data/simulation/mois_normal.csv`, puis télécharger le CSV | 500 clients ciblés sur 1 409, gain estimé ≈ 12 347 $ | « Le marketing obtient la liste des clients à contacter dans son budget, avec le gain attendu. » |
| 3 | Laachir | Téléphone : évaluer un client (2 mois, mensuel, fibre) ; puis `docker compose stop api` et refaire une évaluation ; `docker compose start api` et refaire une évaluation | risque élevé + 3 raisons ; puis « demande mise en attente » ; puis « 1 demande(s) en attente envoyée(s) » | « Le conseiller n'est jamais bloqué : la demande part dès que le service revient. » |
| 4a | Laachir | `python -m src.simuler_derive --envoyer atypique` | 1 409 clients envoyés | « On simule un mois où les factures montent de 25 %. » |
| 4b | Laachir | attendre ≤ 60 s, montrer `reports/alertes.log` | `ALERTE DERIVE (modele v1) : ... (MonthlyCharges)` | « Node-RED interroge l'API chaque minute et a détecté la dérive. » |
| 4c | Laachir | `python flows/flux_mensuel.py --clients data/simulation/mois_atypique.csv` (≈ 1 min), montrer le flux dans Prefect | `PROMU : version 2 -> champion` puis `API rechargee : avant 1, apres 2` | « Prefect enchaîne scoring, dérive, réentraînement, promotion et rechargement, sans reconstruire l'image. » |
| 5 | Laachir | `python -m src.retour_arriere` puis `Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/v1/admin/recharger -Headers @{"X-API-Key"=$env:API_KEY}` | `champion = version 1 (avant : 2)` ; `avant 2, apres 1` | « Si la nouvelle version pose problème, on revient en arrière en une commande. » |

Après la démo, remettre l'état initial : `python -m src.simuler_derive --envoyer normal`.

**À savoir pour l'étape 4c.** La version 2 est le même modèle réentraîné sur les mêmes données : son gain est égal
à celui du champion (4 958 $). La règle de promotion est « gain du challenger ≥ gain du champion », donc à égalité
on promeut la version la plus récente. Si le jury le relève, c'est la bonne réponse.

## Plans de secours

| Problème | Solution |
|---|---|
| Le téléphone ne joint pas l'API | Vérifier que PC et téléphone sont sur le même partage de connexion et que l'IP de `app_mobile/.env` est la bonne ; sinon montrer l'application dans le navigateur : `npx expo start --web` |
| Expo Go refuse le projet (version du SDK) | Mettre Expo Go à jour depuis le store la veille ; sinon version web ci-dessus |
| Le flux Prefect est lent ou échoue | Montrer `python -m src.promouvoir` puis le rechargement de l'API, et la capture du flux dans l'interface Prefect |
| Une commande Python affiche `KeyError: API_KEY` | Recharger les variables (étape 3 de la préparation) dans ce terminal |
| Démo en direct impossible (réseau, PC) | Passer la vidéo `Demo_Projet18_web_mobile.mp4` (1 min 50, site web puis mobile avec coupure réseau) |
| Le port 8000 est pris | Normal : il est utilisé par un autre projet. Le projet utilise 8001 (`PORT_API`) |

## Qui répond à quelles questions

| Domaine | Répond en premier |
|---|---|
| Métier, gain net, métriques, données, DVC, MLflow, AutoML | Moumen Doae Malak |
| SHAP, équité, API, Docker, sécurité, web, mobile, surveillance | Laachir Haddi |

Celui qui ne répond pas complète en une phrase seulement si un point manque. Réponses détaillées : document
« Soutenance projet 18 — Questions du jury et réponses ».

## Répétition chronométrée (à faire au moins deux fois)

1. Une fois avec chronomètre, présentation seule : viser 12 min pour les diapositives 1 à 16.
2. Une fois en entier avec la démo, en échangeant les rôles de l'oral et du clavier comme prévu ci-dessus.
3. Chacun pose à l'autre cinq questions tirées du document questions-réponses, sans le regarder.
