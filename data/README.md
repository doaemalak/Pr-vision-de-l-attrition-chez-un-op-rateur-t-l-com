# Données

| Élément | Valeur |
|---|---|
| Jeu | Telco Customer Churn (IBM Sample Data Sets) |
| Source | Kaggle : <https://www.kaggle.com/datasets/blastchar/telco-customer-churn> (copie publique d'IBM : dépôt GitHub `IBM/telco-customer-churn-on-icp4d`, fichier `data/Telco-Customer-Churn.csv`) |
| Licence | Données d'exemple publiées par IBM ; licence indiquée sur la page Kaggle — à recopier ici le jour du téléchargement |
| Date de téléchargement | 6 décembre 2026 (copie IBM GitHub, 970 457 octets, 7 043 lignes) |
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
