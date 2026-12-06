"""Etape 6 : analyse de sensibilite du gain net aux hypotheses economiques (annoncee dans l'analyse des besoins).

Les hypotheses de params.yaml (acceptation 30 %, offre 20 $, marge 30 %) ne sont pas confirmees par le
marketing : on mesure comment le gain et la taille de campagne optimale changent quand elles varient.

Sorties : reports/sensibilite.json, reports/sensibilite_gain.png
"""
import json
from itertools import product

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.commun import chemin, params
from src.gain import ciblage_naif, gain_net, nb_cibles_evaluation
from src.modelisation import charger

ACCEPTATIONS = [0.10, 0.20, 0.30, 0.40, 0.50]
COUTS = [10, 20, 30, 40]
MARGES = [0.20, 0.30, 0.40]


def main():
    p = params()
    base = p["campagne"]
    modele = joblib.load(chemin("models/model.joblib"))
    X, y = charger("test")
    proba = modele.predict_proba(X)[:, 1]
    mens = X["MonthlyCharges"].to_numpy()
    k_budget = nb_cibles_evaluation(base, len(X))

    # 1. Grille acceptation x cout x marge, a budget fixe (meme proportion de clients cibles)
    grille = []
    for acc, cout, marge in product(ACCEPTATIONS, COUTS, MARGES):
        camp = dict(base, taux_acceptation=acc, cout_offre=cout, taux_marge=marge)
        g = gain_net(y, proba, mens, camp, k=k_budget)["gain_net"]
        n = ciblage_naif(y, X["Contract"], mens, dict(camp, budget=base["budget"], cout_offre=base["cout_offre"]))
        grille.append({"acceptation": acc, "cout_offre": cout, "marge": marge, "gain_modele": g,
                       "gain_naif": n["gain_net"], "rentable": g > 0})

    # 2. Seuil de rentabilite : taux d'acceptation minimal pour un gain positif (hypotheses de base sinon)
    seuil = None
    for acc in np.arange(0.01, 1.0, 0.01):
        if gain_net(y, proba, mens, dict(base, taux_acceptation=acc), k=k_budget)["gain_net"] > 0:
            seuil = round(float(acc), 2)
            break

    # 3. Taille de campagne optimale : gain en fonction du nombre de clients cibles
    ks = list(range(10, len(X) + 1, 10))
    courbes = {acc: [gain_net(y, proba, mens, dict(base, taux_acceptation=acc), k=k)["gain_net"] for k in ks]
               for acc in [0.2, 0.3, 0.4]}
    k_opt = {str(acc): ks[int(np.argmax(c))] for acc, c in courbes.items()}
    gain_opt = {str(acc): max(c) for acc, c in courbes.items()}

    # Figures : carte acceptation x cout (marge de base) et courbes gain(k)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8))
    tableau = np.array([[next(r["gain_modele"] for r in grille if r["acceptation"] == acc and r["cout_offre"] == c
                                and r["marge"] == base["taux_marge"]) for c in COUTS] for acc in ACCEPTATIONS])
    im = a1.imshow(tableau, cmap="RdYlGn", aspect="auto", vmin=-abs(tableau).max(), vmax=abs(tableau).max())
    a1.set_xticks(range(len(COUTS)), [f"{c} $" for c in COUTS])
    a1.set_yticks(range(len(ACCEPTATIONS)), [f"{int(a * 100)} %" for a in ACCEPTATIONS])
    for i in range(len(ACCEPTATIONS)):
        for j in range(len(COUTS)):
            a1.text(j, i, f"{tableau[i, j]:,.0f}".replace(",", " "), ha="center", va="center", fontsize=8)
    a1.set_xlabel("coût de l'offre")
    a1.set_ylabel("taux d'acceptation")
    a1.set_title(f"Gain net ($) sur le jeu de test, k = {k_budget}, marge {int(base['taux_marge'] * 100)} %")
    fig.colorbar(im, ax=a1)
    for acc, c in courbes.items():
        a2.plot(ks, c, label=f"acceptation {int(acc * 100)} %")
    a2.axvline(k_budget, color="grey", ls="--", label=f"budget actuel (k = {k_budget})")
    a2.axhline(0, color="black", lw=0.8)
    a2.set_xlabel("nombre de clients ciblés (jeu de test)")
    a2.set_ylabel("gain net ($)")
    a2.set_title("Gain selon la taille de la campagne")
    a2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(chemin("reports/sensibilite_gain.png"), dpi=120)

    rentables = sum(r["rentable"] for r in grille)
    bat_naif = sum(r["gain_modele"] > r["gain_naif"] for r in grille)
    resume = {
        "k_budget_test": k_budget,
        "scenarios": len(grille),
        "scenarios_rentables": rentables,
        "scenarios_ou_le_modele_bat_le_naif": bat_naif,
        "acceptation_minimale_rentable": seuil,
        "k_optimal_par_acceptation": k_opt,
        "gain_optimal_par_acceptation": gain_opt,
        "grille": grille,
    }
    json.dump(resume, open(chemin("reports/sensibilite.json"), "w", encoding="utf-8"), indent=2)
    print(f"{rentables}/{len(grille)} scenarios rentables ; le modele bat le ciblage naif dans {bat_naif}/{len(grille)} ;"
          f" acceptation minimale rentable : {seuil} ; k optimal : {k_opt}")


if __name__ == "__main__":
    main()
