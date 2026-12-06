"""Detection de derive : compare des donnees recentes a l'echantillon de reference (entrainement).

- PSI (Population Stability Index) pour chaque variable : < 0,1 stable, 0,1-0,2 a surveiller, > 0,2 derive.
- Test de Kolmogorov-Smirnov (scipy) en complement pour les variables numeriques.
- Alerte si la part de variables en derive depasse le seuil de params.yaml,
  ou si une variable numerique (tenure, MonthlyCharges, TotalCharges) derive a elle seule.

Usage : python -m src.derive --courant data/simulation/mois_atypique.csv
"""
import argparse
import json

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from src.commun import CATEGORIELLES, NUMERIQUES, chemin, params

EPS = 1e-4


def psi(attendu: np.ndarray, observe: np.ndarray) -> float:
    attendu = np.clip(attendu, EPS, None)
    observe = np.clip(observe, EPS, None)
    return float(np.sum((observe - attendu) * np.log(observe / attendu)))


def psi_numerique(ref: pd.Series, cur: pd.Series, nb_classes: int = 10) -> float:
    bornes = np.unique(np.quantile(ref, np.linspace(0, 1, nb_classes + 1)))
    bornes[0], bornes[-1] = -np.inf, np.inf
    a = np.histogram(ref, bornes)[0] / len(ref)
    o = np.histogram(cur, bornes)[0] / len(cur)
    return psi(a, o)


def psi_categoriel(ref: pd.Series, cur: pd.Series, categories) -> float:
    a = ref.astype(str).value_counts(normalize=True).reindex(map(str, categories), fill_value=0)
    o = cur.astype(str).value_counts(normalize=True).reindex(map(str, categories), fill_value=0)
    return psi(a.to_numpy(), o.to_numpy())


def rapport(reference: pd.DataFrame, courant: pd.DataFrame, cfg: dict | None = None) -> dict:
    cfg = cfg or params()["surveillance"]
    n = len(courant)
    if n < cfg["min_observations"]:
        return {"observations": n, "alerte": False, "statut": "insuffisant",
                "message": f"seulement {n} observations (minimum {cfg['min_observations']})"}
    variables = {}
    for v in NUMERIQUES:
        valeur = psi_numerique(reference[v], courant[v])
        variables[v] = {"psi": round(valeur, 4), "ks_pvalue": round(float(ks_2samp(reference[v], courant[v]).pvalue), 4),
                        "derive": valeur > cfg["seuil_psi"]}
    for v, cats in CATEGORIELLES.items():
        valeur = psi_categoriel(reference[v], courant[v], cats)
        variables[v] = {"psi": round(valeur, 4), "derive": valeur > cfg["seuil_psi"]}
    derivees = [v for v, r in variables.items() if r["derive"]]
    part = len(derivees) / len(variables)
    alerte = part > cfg["seuil_part_derive"] or any(variables[v]["derive"] for v in NUMERIQUES)
    return {
        "observations": n,
        "part_variables_derive": round(part, 3),
        "variables_derive": derivees,
        "alerte": bool(alerte),
        "statut": "alerte" if alerte else "stable",
        "message": (f"DERIVE : {len(derivees)} variable(s) en derive ({', '.join(derivees)})" if alerte
                    else f"stable ({len(derivees)} variable(s) au-dessus du seuil)"),
        "variables": variables,
    }


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--courant", required=True, help="CSV des donnees recentes")
    a.add_argument("--reference", default="models/reference.csv")
    args = a.parse_args()
    r = rapport(pd.read_csv(chemin(args.reference)), pd.read_csv(chemin(args.courant)))
    json.dump(r, open(chemin("reports/derive.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(r["message"])


if __name__ == "__main__":
    main()
