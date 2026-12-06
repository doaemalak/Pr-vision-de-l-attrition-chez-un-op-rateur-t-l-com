"""Etape 1 du pipeline : nettoyer, valider et decouper les donnees.

Sorties : data/prepare/{train,validation,test}.csv (decoupage stratifie, graine fixee).
"""
import json

import pandas as pd
from sklearn.model_selection import train_test_split

from src.commun import CATEGORIELLES, CIBLE, IDENTIFIANT, NUMERIQUES, VARIABLES, chemin, params


def nettoyer(brut: pd.DataFrame) -> pd.DataFrame:
    df = brut.copy()
    df = df.drop(columns=[IDENTIFIANT], errors="ignore")       # aucune donnee identifiante en aval
    # TotalCharges est stocke en texte ; 11 clients de tenure 0 ont une valeur vide -> 0 $ factures
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    df.loc[df["TotalCharges"].isna() & (df["tenure"] == 0), "TotalCharges"] = 0.0
    df[CIBLE] = (df[CIBLE].astype(str).str.strip() == "Yes").astype(int)
    df["SeniorCitizen"] = df["SeniorCitizen"].astype(int)
    return df[VARIABLES + [CIBLE]]


def valider(df: pd.DataFrame) -> dict:
    """Regles de qualite : le pipeline s'arrete plutot que d'entrainer sur des donnees fausses."""
    erreurs = []
    manquantes = [c for c in VARIABLES + [CIBLE] if c not in df.columns]
    if manquantes:
        erreurs.append(f"colonnes manquantes : {manquantes}")
    else:
        if df[VARIABLES].isna().any().any():
            erreurs.append("valeurs manquantes apres nettoyage : "
                           f"{df[VARIABLES].isna().sum()[lambda s: s > 0].to_dict()}")
        for col, valeurs in CATEGORIELLES.items():
            inconnues = set(df[col].unique()) - set(valeurs)
            if inconnues:
                erreurs.append(f"{col} : valeurs inattendues {sorted(map(str, inconnues))}")
        for col in NUMERIQUES:
            if (df[col] < 0).any():
                erreurs.append(f"{col} : valeurs negatives")
        taux = df[CIBLE].mean()
        if not 0.05 <= taux <= 0.60:
            erreurs.append(f"taux de churn implausible : {taux:.3f}")
    if erreurs:
        raise ValueError("Donnees refusees :\n- " + "\n- ".join(erreurs))
    return {"lignes": len(df), "taux_churn": round(float(df[CIBLE].mean()), 4)}


def decouper(df: pd.DataFrame, p: dict):
    graine = p["random_state"]
    reste, test = train_test_split(df, test_size=p["part_test"], stratify=df[CIBLE], random_state=graine)
    part_val = p["part_validation"] / (1 - p["part_test"])
    train, val = train_test_split(reste, test_size=part_val, stratify=reste[CIBLE], random_state=graine)
    return train, val, test


def main():
    p = params()
    df = nettoyer(pd.read_csv(chemin(p["donnees"]["brut"])))
    resume = valider(df)
    sortie = chemin(p["donnees"]["prepare"])
    sortie.mkdir(parents=True, exist_ok=True)
    for nom, part in zip(["train", "validation", "test"], decouper(df, p["preparation"])):
        part.to_csv(sortie / f"{nom}.csv", index=False)
        resume[nom] = len(part)
    chemin("reports").mkdir(exist_ok=True)
    json.dump(resume, open(chemin("reports/donnees.json"), "w", encoding="utf-8"), indent=2)
    print("preparation OK :", resume)


if __name__ == "__main__":
    main()
