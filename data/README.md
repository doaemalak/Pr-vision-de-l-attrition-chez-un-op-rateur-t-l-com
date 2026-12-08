# Données

| Élément | Valeur |
|---|---|
| Jeu | Telco Customer Churn (IBM Sample Data Sets) |
| Source | Dépôt GitHub d'IBM `IBM/telco-customer-churn-on-icp4d`, fichier `data/Telco-Customer-Churn.csv` (<https://github.com/IBM/telco-customer-churn-on-icp4d>, version du 30 septembre 2019, commit `1fd6fd7090`). Le même jeu est republié sur Kaggle (<https://www.kaggle.com/datasets/blastchar/telco-customer-churn>) |
| Licence | **Apache 2.0**, licence du dépôt IBM d'où provient notre copie : utilisation, modification et redistribution autorisées, y compris à des fins pédagogiques, à condition de citer la source et de conserver la licence. Il s'agit de données d'exemple fictives créées par IBM, pas de vrais clients |
| Date de téléchargement | 6 décembre 2026 (970 457 octets, 7 043 lignes) |
| Contrôle d'intégrité | empreinte Git `3de7a612d1609f25f21a455bda77948729369002`, identique à celle du fichier du dépôt IBM (`git hash-object data/raw/Telco-Customer-Churn.csv`) |
| Volume | 7 043 clients × 21 colonnes ; cible `Churn` (Yes/No), environ 26,5 % de Yes |
| Fichier attendu | `data/raw/Telco-Customer-Churn.csv` |

## Mise sous DVC

```powershell
dvc add data/raw/Telco-Customer-Churn.csv
git add data/raw/Telco-Customer-Churn.csv.dvc data/raw/.gitignore
git commit -m "donnees : Telco Customer Churn v1"
dvc push
```

## Données personnelles (loi 09-08)

Le jeu ne contient pas de nom ni de coordonnées. La colonne `customerID` est supprimée dès l'étape
`preparer` (minimisation) et l'API refuse toute requête qui contient un identifiant.
Le journal de prédictions de l'API ne contient que les variables du modèle et le score.

## Qualité connue

`TotalCharges` est stocké en texte, avec 11 valeurs vides pour des clients de `tenure` 0 :
elles sont converties en 0 $ (client qui n'a encore rien payé) dans `src/preparer.py`.
