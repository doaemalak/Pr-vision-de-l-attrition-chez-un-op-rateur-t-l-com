"""Construit le flux Node-RED de surveillance et le deploie par l'API d'administration (comme au TP7).

Flux « Surveillance churn » :
  inject (toutes les 60 s) -> GET /v1/surveillance/derive (cle API) -> switch payload.alerte
     vrai -> message d'alerte -> debug + reports/alertes.log
     faux -> debug « stable »
  catch (API injoignable) -> message horodate -> debug + reports/alertes.log

Usage : node-red (dans un autre terminal), puis : python nodered/construire_flux.py
Le flux deploye est aussi ecrit dans nodered/flows.json (importable a la main dans Node-RED).
"""
import json
import os
import pathlib

import requests
from dotenv import load_dotenv

RACINE = pathlib.Path(__file__).resolve().parents[1]
load_dotenv(RACINE / ".env")
NR = os.getenv("NODE_RED_URL", "http://127.0.0.1:1880")
API = os.getenv("API_URL", "http://127.0.0.1:8000")
CLE = os.getenv("API_KEY", "")
ALERTES = str(RACINE / "reports" / "alertes.log")


def change(id, nom, valeur, x, y, fil):
    return {"id": id, "type": "change", "z": "surv", "name": nom,
            "rules": [{"t": "set", "p": "payload", "pt": "msg", "to": valeur, "tot": "jsonata"}],
            "x": x, "y": y, "wires": [fil]}


def debug(id, nom, x, y):
    return {"id": id, "type": "debug", "z": "surv", "name": nom, "active": True, "tosidebar": True,
            "console": False, "tostatus": True, "complete": "payload", "targetType": "msg",
            "statusVal": "payload", "statusType": "auto", "x": x, "y": y, "wires": []}


fichier = {"id": "s_fichier", "type": "file", "z": "surv", "name": "reports/alertes.log", "filename": ALERTES,
           "filenameType": "str", "appendNewline": True, "createDir": True, "overwriteFile": "false",
           "encoding": "utf8", "x": 830, "y": 200, "wires": [[]]}

flux = [
    {"id": "surv", "type": "tab", "label": "Surveillance churn", "disabled": False, "info": ""},
    {"id": "s_inject", "type": "inject", "z": "surv", "name": "Toutes les 60 s", "props": [{"p": "payload"}],
     "repeat": "60", "once": True, "onceDelay": 2, "payload": "", "payloadType": "date",
     "x": 140, "y": 100, "wires": [["s_http"]]},
    {"id": "s_http", "type": "http request", "z": "surv", "name": "API : /v1/surveillance/derive",
     "method": "GET", "ret": "obj", "paytoqs": "ignore", "url": f"{API}/v1/surveillance/derive",
     "tls": "", "persist": False, "proxy": "", "authType": "", "senderr": True,
     "headers": [{"keyType": "other", "keyValue": "X-API-Key", "valueType": "other", "valueValue": CLE}],
     "x": 370, "y": 100, "wires": [["s_switch"]]},
    {"id": "s_switch", "type": "switch", "z": "surv", "name": "Dérive ?", "property": "payload.alerte",
     "propertyType": "msg", "rules": [{"t": "true"}, {"t": "false"}], "checkall": "true", "repair": False,
     "outputs": 2, "x": 580, "y": 100, "wires": [["s_alerte"], ["s_stable"]]},
    change("s_alerte", "Message d'alerte",
           "$now() & ' ALERTE DERIVE (modele v' & payload.version_modele & ') : ' & payload.message",
           760, 80, ["s_dbg_alerte", "s_fichier"]),
    debug("s_dbg_alerte", "Alerte dérive", 990, 60),
    change("s_stable", "Stable", "'stable : ' & payload.message", 760, 140, ["s_dbg_stable"]),
    debug("s_dbg_stable", "Données stables", 990, 140),
    {"id": "s_catch", "type": "catch", "z": "surv", "name": "API injoignable", "scope": ["s_http"],
     "uncaught": False, "x": 140, "y": 220, "wires": [["s_panne"]]},
    change("s_panne", "Horodater l'incident",
           "$now() & ' ALERTE service de prediction indisponible : ' & error.message", 380, 220,
           ["s_dbg_panne", "s_fichier"]),
    debug("s_dbg_panne", "Alerte service", 620, 260),
    fichier,
]

if __name__ == "__main__":
    (RACINE / "nodered" / "flows.json").write_text(
        json.dumps([dict(n, headers=[{"keyType": "other", "keyValue": "X-API-Key", "valueType": "other",
                                      "valueValue": "A_REMPLIR"}]) if n["id"] == "s_http" else n
                    for n in flux], indent=2, ensure_ascii=False), encoding="utf-8")  # sans la vraie cle
    r = requests.post(f"{NR}/flows", json={"flows": flux}, timeout=30,
                      headers={"Node-RED-Deployment-Type": "full", "Node-RED-API-Version": "v2"})
    r.raise_for_status()
    print(f"flux deploye ({len(flux) - 1} noeuds), revision {r.json().get('rev')} ; "
          f"alertes ecrites dans {ALERTES}")
