# Fiche modèle — Prévision de l'attrition (projet 18)

> Les valeurs entre crochets sont remplies à partir de `reports/metrics.json`, `reports/equite.json`
> et `reports/explicabilite.json` après `dvc repro` sur les vraies données.

## 1. Identité

| Élément | Valeur |
|---|---|
| Nom au registre MLflow | `telco-churn` |
| Version servie | [version de l'alias `champion`] |
| Famille de modèle | [famille du champion : grille ou FLAML] |
| Date d'entraînement | [date de `models/infos.json`] |
| Équipe | [binôme] — module MLOps, EMSI, 2026-2027 |

## 2. Usage prévu

- **Prévu :** classer chaque mois les clients actifs selon leur risque de résiliation, pour **prioriser**
  les offres de rétention dans la limite d'un budget. Afficher au conseiller les trois raisons principales.
- **Interdit :** refuser un service, augmenter un tarif, ou prendre toute décision défavorable à un client
  sur la base du score ; utiliser le score hors du périmètre télécom pour lequel il a été entraîné.
- **Revue humaine :** le modèle produit une liste priorisée ; l'équipe marketing (site web) ou le conseiller
  (application mobile) décide de contacter ou non le client.

## 3. Données

Telco Customer Churn (IBM), 7 043 clients, 19 variables explicatives. Découpage stratifié 60/20/20,
graine 42. `customerID` supprimé (loi 09-08). Voir `data/README.md`.

## 4. Métriques (jeu de test, utilisé une seule fois)

| Métrique | Champion | Référence (régression logistique) | Ciblage naïf (contrat mensuel) |
|---|---|---|---|
| PR-AUC | [ ] | [ ] | — |
| ROC-AUC | [ ] | — | — |
| Rappel dans le budget (k clients) | [ ] | — | — |
| Gain net estimé ($) | [ ] | [ ] | [ ] |

Hypothèses du gain net : marge 30 % de la facture mensuelle, offre à 20 $, taux d'acceptation 30 %,
12 mois conservés (`params.yaml`, section `campagne`). Une analyse de sensibilité figure dans le rapport.

## 5. Explicabilité

- **Globale :** variables les plus influentes (SHAP) : [top 5 de `reports/explicabilite.json`],
  figure `reports/importance_shap.png`.
- **Locale :** chaque prédiction de l'API (`/v1/explain`) renvoie ses trois facteurs principaux en phrase simple.

## 6. Équité

| Groupe | Écart de taux de ciblage | Écart equalized odds | À justifier (> 0,10) |
|---|---|---|---|
| Genre | [ ] | [ ] | [ ] |
| Client senior | [ ] | [ ] | [ ] |

**Variables proxy** (V de Cramér avec la variable sensible) : [liste de `reports/equite.json`].
Analyse et décision : [à rédiger — ex. l'écart sur les seniors s'explique par un taux de départ réel
plus élevé ; les variables sensibles ne sont pas retirées car … / sont retirées et l'écart devient …].

## 7. Limites connues

- Le score mesure un **risque**, pas l'**effet de l'offre** : certains clients partiront quoi qu'on fasse.
  Une modélisation d'uplift demanderait une expérience A/B (groupe ciblé contre groupe témoin).
- Jeu de données ancien et américain : la transposition à un opérateur marocain doit être validée.
- Les hypothèses économiques du gain net sont à confirmer avec le service marketing.

## 8. Surveillance

Dérive mesurée sur le journal de l'API (PSI, Kolmogorov-Smirnov) ; alerte Node-RED si plus de 30 %
des variables dérivent ou si une variable numérique dérive. Réentraînement par le flux Prefect, promotion
seulement si le challenger bat le champion, retour arrière par l'alias `precedent`.
