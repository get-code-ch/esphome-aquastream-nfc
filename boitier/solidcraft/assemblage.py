#!/usr/bin/env python3
"""Assemblage du boîtier ESP, de sa carte et des pinces sous l'étagère, pour SolidCraft.

Reprend telles quelles les recettes boitier-esp.json et pinces-etagere.json, puis
place chaque pièce dans sa position réelle. Les placements sont des expressions :
ils suivent les paramètres (te_sous, planche...).

  python3 assemblage.py > assemblage.json
  solidcraft-cli run assemblage.json --save assemblage.sc

Repère : x = profondeur depuis le chant de la planche, y = le long du chant,
z = 0 sous la planche.
"""
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent

PLANCHE_X, PLANCHE_Y = 150, 260   # morceau d'étagère représenté

# Carte simplifiée : x, y, largeur, longueur, hauteur au-dessus du circuit.
# Positions : plan DXF officiel ; Qwiic mesuré, autres hauteurs usuelles.
COMPOSANTS = {
    "USB-C": (-0.97, 4.25, 8.18, 9.94, 3.2),
    "Module ESP32": (2.39, 66.64, 26.32, 19.45, 3.1),
    "Qwiic": (11.71, 8.63, 6.9, 4.35, 4.3),
    "Interrupteur": (25.23, 4.97, 7.31, 8.58, 5),
}


def lire(nom):
    cmds = json.loads((ICI / nom).read_text())["commands"]
    return [c for c in cmds if not c["command"].startswith("file.")]


def valeurs(cmds):
    """Valeur numérique des paramètres (expressions simples)."""
    v = {}
    for c in cmds:
        if c["command"] == "parameters.add":
            p = c["params"]
            v[p["name"]] = eval(p["expression"], {"__builtins__": {}}, v)
    return v


boitier = lire("boitier-esp.json")
pinces = lire("pinces-etagere.json")

# Paramètres communs : ceux du boîtier font foi, les pinces les suivent.
vb, vp = valeurs(boitier), valeurs(pinces)
communs = vb.keys() & vp.keys()
for n in sorted(communs):
    if abs(vb[n] - vp[n]) > 1e-6:
        sys.exit(f"{n} : {vb[n]} dans boitier-esp.json, {vp[n]} dans pinces-etagere.json")
pinces = [c for c in pinces
          if not (c["command"] == "parameters.add" and c["params"]["name"] in communs)]

cmds = []


def cmd(command, **params):
    cmds.append({"command": command, "params": params})


def param(name, expression, comment):
    cmd("parameters.add", name=name, expression=str(expression), unit="mm", comment=comment)


def place(piece, *matrice):
    cmd("occurrence.move", occurrence=f"{piece}:1", space="world", matrix=list(matrice))


cmd("component.create", name="Montage", parent="root", activate=True)
cmds += boitier + pinces
param("z_fond", "-(bras_bas + couv + ext_h)", "dessous du boîtier, sous la planche")
param("pile_h", 21.95, "support de pile sous le circuit : 23,1 - 1,15 mesurés")
param("y_avant", "rebord_deb", "pince avant, au début des rebords")
param("y_arriere", "ext_lg - rebord_fin - larg + 2", "pince arrière")

cmd("solid.box", name="Circuit", corner=["org", "org", "fond + te_sous"],
    length="te_l", width="te_lg", height="te_pcb", operation="new", body_name="Carte")
cmd("solid.box", name="Support de pile", corner=["org + 4.05", "org + 1.07", "fond + te_sous - pile_h"],
    length=21.13, width=89.2, height="pile_h", operation="join", targets=["Carte"])
for nom, (x, y, l, lg, h) in COMPOSANTS.items():
    cmd("solid.box", name=nom, corner=[f"org + {x}" if x >= 0 else f"org - {-x}", f"org + {y}", "z_pcb"],
        length=l, width=lg, height=h, operation="join", targets=["Carte"])

PIECES = ["Boitier", "Couvercle", "Pince A", "Pince B", "Carte"]
cmd("component.from_bodies", bodies=PIECES)

for p in ("Boitier", "Carte"):
    place(p, 1, 0, 0, "xb", 0, 1, 0, 0, 0, 0, 1, "z_fond")
# Retourné : la lèvre descend dans le boîtier.
place("Couvercle", 1, 0, 0, "xb - xc", 0, -1, 0, "ext_lg", 0, 0, -1, "-bras_bas")
# Imprimées sur le flanc : redressées, une à chaque bout des rebords.
place("Pince A", 1, 0, 0, 0, 0, 0, -1, "y_arriere + larg", 0, 1, 0, 0)
place("Pince B", -1, 0, 0, "-2 * ame - 10", 0, 0, 1, "y_avant", 0, 1, 0, 0)

cmd("component.create", name="Planche", parent="root", activate=True)
cmd("solid.box", name="Planche", corner=[0, f"ext_lg / 2 - {PLANCHE_Y / 2:g}", 0],
    length=PLANCHE_X, width=PLANCHE_Y, height="planche", operation="new", body_name="Etagere")
cmd("component.activate", component="root")

cmd("occurrence.ground", occurrence="Montage:1", grounded=False)
cmd("occurrence.ground", occurrence="Planche:1", grounded=True)
# 0 = en place ; positif = le montage sort de la planche.
cmd("joint.as_built", type="slider", name="Enfilage", a="Planche:1", b="Montage:1",
    at={"occurrence": "Planche:1", "point": [0, 0, 0], "z": [-1, 0, 0]}, limits=[[0, 60]])

for corps, couleur, opacite in [("Boitier", "#3f6fb5", 1), ("Couvercle", "#8fb3e0", 1),
                                ("Pince A", "#e08a2e", 1), ("Pince B", "#e08a2e", 1),
                                ("Carte", "#2f7d4f", 1),
                                ("Etagere", "#c9a36a", 0.35)]:
    cmd("appearance.assign", bodies=[corps], color=couleur, opacity=opacite)

for p in ("Pince A", "Pince B"):
    cmd("assembly.intended_contact.add", a=p, b="Etagere", reason="bossage de serrage sur la planche")
for p in ("Pince A", "Pince B"):
    cmd("assembly.intended_contact.add", a=p, b="Boitier", reason="crans des mâchoires sur les rebords")
cmd("assembly.intended_contact.add", a="Boitier", b="Couvercle", reason="nervures de serrage du couvercle")

cmd("explode.create", name="Eclate", moves=[
    # Les deux pinces entrent par l'arrière : à l'avant, l'interrupteur dépasse.
    {"occurrence": "Pince A:1", "translate": [0, 75, 0]},
    {"occurrence": "Pince B:1", "translate": [0, 90, 0]},
    {"occurrence": "Couvercle:1", "translate": [0, 0, -20]},
    {"occurrence": "Carte:1", "translate": [0, 0, -45]},
    {"occurrence": "Boitier:1", "translate": [0, 0, -95]}])

print('{"commands": [\n ' + ",\n ".join(json.dumps(c, ensure_ascii=False) for c in cmds) + "\n]}")
