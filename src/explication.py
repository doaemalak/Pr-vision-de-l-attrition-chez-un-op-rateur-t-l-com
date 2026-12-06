"""Explications SHAP ramenees aux variables d'origine (une variable = la somme de ses colonnes one-hot).

Utilise par l'etape expliquer (explication globale) et par l'API (3 facteurs pour un client).
"""
import numpy as np
import pandas as pd
import shap

from src.commun import VARIABLES

LIBELLES = {
    "tenure": "Ancienneté (mois)", "MonthlyCharges": "Facture mensuelle", "TotalCharges": "Total facturé",
    "gender": "Genre", "SeniorCitizen": "Client senior", "Partner": "En couple", "Dependents": "Personnes à charge",
    "PhoneService": "Ligne téléphonique", "MultipleLines": "Lignes multiples", "InternetService": "Internet",
    "OnlineSecurity": "Sécurité en ligne", "OnlineBackup": "Sauvegarde en ligne",
    "DeviceProtection": "Protection de l'appareil", "TechSupport": "Support technique",
    "StreamingTV": "TV en streaming", "StreamingMovies": "Films en streaming", "Contract": "Contrat",
    "PaperlessBilling": "Facture électronique", "PaymentMethod": "Moyen de paiement",
}


def _variable_origine(nom_transforme: str) -> str:
    nom = nom_transforme.split("__", 1)[-1]                 # "cat__Contract_One year" -> "Contract_One year"
    for v in sorted(VARIABLES, key=len, reverse=True):      # le plus long d'abord (ex. MultipleLines)
        if nom == v or nom.startswith(v + "_"):
            return v
    return nom


class Explicateur:
    """Construit une seule fois par modele (couteux), puis reutilise pour chaque requete."""

    def __init__(self, modele, fond: pd.DataFrame, taille_fond: int = 100):
        self.prep = modele.named_steps["prep"]
        self.clf = modele.named_steps["clf"]
        fond = fond[VARIABLES].sample(n=min(taille_fond, len(fond)), random_state=0)
        self.noms = [_variable_origine(n) for n in self.prep.get_feature_names_out()]
        self.shap = shap.Explainer(self.clf, self.prep.transform(fond))

    def contributions(self, X: pd.DataFrame) -> pd.DataFrame:
        valeurs = self.shap(self.prep.transform(X[VARIABLES]))
        v = np.asarray(valeurs.values)
        if v.ndim == 3:                                     # (lignes, colonnes, classes) : classe 1 = churn
            v = v[:, :, 1]
        brut = pd.DataFrame(v, columns=self.noms)
        return brut.T.groupby(level=0).sum().T[VARIABLES]  # somme des colonnes one-hot par variable

    def facteurs(self, X: pd.DataFrame, k: int = 3) -> list[list[dict]]:
        resultat = []
        for i, (_, ligne) in enumerate(self.contributions(X).iterrows()):
            top = ligne.abs().sort_values(ascending=False).index[:k]
            resultat.append([{
                "variable": v,
                "libelle": LIBELLES.get(v, v),
                "valeur": _texte(X.iloc[i][v]),
                "contribution": round(float(ligne[v]), 4),
                "sens": "augmente" if ligne[v] > 0 else "diminue",
                "phrase": f"{LIBELLES.get(v, v)} : {_texte(X.iloc[i][v])} "
                          f"({'augmente' if ligne[v] > 0 else 'diminue'} le risque)",
            } for v in top])
        return resultat


def _texte(valeur):
    if isinstance(valeur, (float, np.floating)):
        return f"{valeur:.0f}" if float(valeur).is_integer() else f"{valeur:.2f}"
    return str(valeur)
