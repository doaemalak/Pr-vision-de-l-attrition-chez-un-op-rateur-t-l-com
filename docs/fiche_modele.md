# Fiche modèle — Prévision de l'attrition (projet 18)

> Chiffres issus de `reports/metrics.json`, `reports/equite.json`, `reports/explicabilite.json` et
> `reports/sensibilite.json` après `dvc repro` sur les vraies données (6 décembre 2026).

## 1. Identité

| Élément | Valeur |
|---|---|
| Nom au registre MLflow | `telco-churn` |
| Version servie | 1 (alias `champion`) |
| Famille de modèle | Gradient boosting (scikit-learn, grille manuelle : learning_rate 0,05, profondeur 2) |
| Choix du candidat | meilleure PR-AUC en validation parmi la grille (18 exécutions) et FLAML |
| Date d'entraînement | 6 décembre 2026 (exécution MLflow `c273933674004d009e15c3612c6998ef`) |
| Équipe | Moumen Doae Malak et Laachir Haddi — module MLOps, EMSI, 2026-2027 |

## 2. Usage prévu

- **Prévu :** classer chaque mois les clients actifs selon leur risque de résiliation, pour **prioriser**
  les offres de rétention dans la limite d'un budget. Afficher au conseiller les trois raisons principales.
- **Interdit :** refuser un service, augmenter un tarif, ou prendre toute décision défavorable à un client
  sur la base du score ; utiliser le score hors du périmètre télécom pour lequel il a été entraîné.
- **Revue humaine :** le modèle produit une liste priorisée ; l'équipe marketing (site web) ou le conseiller
  (application mobile) décide de contacter ou non le client.

## 3. Données

Telco Customer Churn (IBM), 7 043 clients, 19 variables explicatives, 26,5 % de départs.
Découpage stratifié 60/20/20 (4 225 / 1 409 / 1 409), graine 42. `customerID` supprimé (loi 09-08).
Voir `data/README.md`.

## 4. Métriques (jeu de test, utilisé une seule fois)

Budget de 10 000 $ à 20 $ l'offre = 500 clients sur 7 043, soit **k = 100 clients** sur les 1 409 du test.

| Métrique | Champion | Référence (régression logistique) | Ciblage naïf (contrat mensuel) |
|---|---|---|---|
| PR-AUC | **0,658** | 0,629 | — |
| ROC-AUC | 0,844 | — | — |
| Précision parmi les k ciblés | **0,80** | — | — |
| Rappel dans le budget (k = 100) | 0,21 | — | — |
| Gain net estimé ($) | **4 958** | 4 588 | 1 633 |

Au seuil 0,5 (hors budget) : rappel 0,48, F1 0,56. Le rappel dans le budget est plafonné par le budget
lui-même : 100 offres pour environ 374 partants dans le test, soit au mieux 27 %. C'est pourquoi
l'objectif O1 de l'analyse des besoins porte sur la **précision** des clients ciblés (≥ 0,70, atteint : 0,80).

Hypothèses du gain net : marge 30 % de la facture mensuelle, offre à 20 $, taux d'acceptation 30 %,
12 mois conservés (`params.yaml`, section `campagne`).

### Analyse de sensibilité (`reports/sensibilite.json`, `reports/sensibilite_gain.png`)

- 60 scénarios (acceptation 10–50 % × coût de l'offre 10–40 $ × marge 20–40 %) : **53 rentables** ;
  le modèle bat le ciblage naïf dans **55**.
- Avec les autres hypothèses de base, la campagne reste rentable dès **9 % d'acceptation**.
- Le budget actuel est **trop petit** : le gain maximal est atteint en ciblant environ 430 / 510 / 760 clients
  du test (acceptation 20 / 30 / 40 %), pour un gain de 5 426 / 12 810 / 20 514 $ contre 4 958 $ à k = 100.
  Recommandation au marketing : augmenter le budget, ou au moins tester un budget plus large.

## 5. Explicabilité

- **Globale (SHAP, agrégé par variable d'origine) :** type de contrat (0,557), ancienneté (0,338),
  type d'internet (0,250), sécurité en ligne (0,199), facture mensuelle (0,154). Figure `reports/importance_shap.png`.
- **Locale :** chaque prédiction de l'API (`/v1/explain`) renvoie ses trois facteurs principaux en phrase simple.
  Exemple : client à 2 mois d'ancienneté, contrat mensuel, fibre → risque élevé ; contrat de deux ans,
  60 mois d'ancienneté → risque faible. Ces facteurs sont cohérents avec la connaissance métier.

## 6. Équité (seuil de tolérance : écart ≤ 0,10)

| Groupe | Taux de ciblage | Rappel | Écart de ciblage | Écart equalized odds | À justifier |
|---|---|---|---|---|---|
| Femmes / hommes | 7,3 % / 6,9 % | 0,21 / 0,22 | 0,004 | 0,003 | non |
| Non seniors / seniors | 5,9 % / 13,5 % | 0,21 / 0,22 | 0,076 | 0,051 | non, mais à surveiller |

**Variables proxy** (V de Cramér) — senior : type d'internet 0,26, support technique 0,22,
sécurité en ligne 0,21, personnes à charge 0,21, moyen de paiement 0,19. Genre : aucune (toutes ≤ 0,02).

**Analyse et décision.** Les seniors sont ciblés plus de deux fois plus souvent (13,5 % contre 5,9 %), mais
leur **taux de départ réel** est lui aussi bien plus élevé (41,7 % contre 23,6 %) et le **rappel est le même**
dans les deux groupes (0,22 contre 0,21) : le modèle ne repère pas mieux les partants d'un groupe que
de l'autre, l'écart de ciblage reflète une différence réelle de comportement. Les deux écarts restent sous 0,10.
Comme le score sert à **offrir un avantage** (et non à refuser un service), être plus ciblé n'est pas
défavorable au client. Nous **gardons** les variables sensibles : les retirer ne supprimerait pas
l'information (elle passe par les proxys, notamment le type d'internet) et rendrait l'écart moins visible.
Vérification : le même modèle réentraîné sans `SeniorCitizen` donne un écart de ciblage de 0,071 (contre 0,076)
et une PR-AUC de 0,660 (contre 0,658) ; l'écart ne disparaît pas.
L'écart est recalculé à chaque réentraînement (étape `expliquer` du pipeline).

## 7. Limites connues

- Le score mesure un **risque**, pas l'**effet de l'offre** : certains clients partiront quoi qu'on fasse.
  Une modélisation d'uplift demanderait une expérience A/B (groupe ciblé contre groupe témoin).
- Jeu de données ancien et américain : la transposition à un opérateur marocain doit être validée.
- Les hypothèses économiques du gain net sont à confirmer avec le service marketing (voir la sensibilité).

## 8. Surveillance

Dérive mesurée sur le journal de l'API (PSI, Kolmogorov-Smirnov) ; alerte Node-RED si plus de 30 %
des variables dérivent ou si une variable numérique dérive. Réentraînement par le flux Prefect, promotion
seulement si le challenger bat le champion, retour arrière par l'alias `precedent`.
