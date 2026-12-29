#!/usr/bin/env python3
"""Capot NFC et sa trappe, pour SolidCraft.

Le capot se clipse sur la tête aquastream (tete.py, géométrie du gabarit v3).
L'électronique se loge dans une cavité ouverte vers le compteur ; la trappe la
ferme par dessous, posée dans une feuillure parallèle à la pente. L'antenne se
fixe sur la trappe, à moins de 2 mm du compteur, centrée sur le logo NFC. La
carte est à sa gauche, connecteur Grove vers l'avant, posée sur deux longerons.
Le capot s'imprime retourné (--rotate-x 180), la trappe telle quelle, tous deux
sans support : rien ne surplombe à plus de 45°, sauf le pont de 13 mm au-dessus
de la sortie du câble.

    python3 capot.py capot  > capot.json
    python3 capot.py trappe > trappe.json
    solidcraft-cli run capot.json  --save capot.sc  --out ../stl/capot-nfc-capot.stl
    solidcraft-cli run trappe.json --save trappe.sc --out ../stl/capot-nfc-trappe.stl
"""
import math
import sys

from tete import (C_AR, FLECHE_AV, LARG_AR, LARG_AV, MARGE_TOTALIS, NFC, R_AR, R_AV, Y_AR,
                  Piece, demi_largeur, dessus, pt)

JEU, PAROI = 0.3, 1.6              # gabarit : 0,6 par côté donnait ~2 mm de jeu réel
TOIT = 1.6                         # épaisseur du dessus

# Arêtes adoucies. Le dessus est sur le plateau : chanfrein à 45° et non arrondi,
# dont le départ serait en porte-à-faux.
R_COIN_AV, R_COIN_AR = 2.5, 1.5    # coins verticaux (la paroi ne fait que 1,6)
CH_DESSUS = 1.5
CH_JUPE, CH_CABLE = 0.5, 0.6

# --- Grove NFC (Seeed 113020006) : cotes mesurées ---
ANTENNE = (30.6, 28.1)             # épaisseur 2,1
ANTENNE_EP = 2.1
CARTE = (23.8, 42.0)               # hors tout, oreilles et connecteur compris
CIRCUIT = (20.1, 40.1)             # le circuit seul
CIRCUIT_EP, CARTE_EP = 1.6, 7.0    # circuit seul, hauteur totale
CONNECTEUR_AV = 0.7                # le connecteur dépasse le circuit (lu sur la photo)
CARTE_Y = 7.6                      # face du connecteur
ENTRE = 3.0                        # entre la carte et l'antenne
MARGE = 2.0                        # autour de l'électronique : bordure de la trappe comprise
APPUI_H, APPUI_L = 2.0, 1.5        # longerons sous les bords du circuit
JEU_HAUT = 0.8                     # entre la carte et le plafond, au plus juste
JEU_PLOT = 0.3                     # entre les plots du plafond et la carte

# --- Trappe ---
TRAPPE_EP, TRAPPE_JEU = 1.2, 0.2   # épaisseur, jeu par côté
FEUILLURE = 1.2                    # appui de la trappe, tout autour de la cavité
ENFONCE = 0.5                      # la trappe reste en retrait du dessous
R_NERV, BOSSE = 1.2, 0.45          # nervures : rayon, saillie (serrage = BOSSE - TRAPPE_JEU)
BORD_EP, BORD_H = 1.2, 5.0         # bordure qui entre dans la cavité
NERV_H = 4.0                       # nervures sur la bordure : elle se centre avant de serrer
FIL = 6.0                          # passage du fil, au coin avant droit de l'antenne
CABLE_L, CABLE_H = 13.0, 9.0       # passage de la fiche Grove (11 x 8)

ant = (NFC[0] - ANTENNE[0] / 2, NFC[1] - ANTENNE[1] / 2)
carte = (ant[0] - ENTRE - CARTE[0], CARTE_Y)
XC = carte[0] + CARTE[0] / 2                                   # axe de la carte
circuit = (XC - CIRCUIT[0] / 2, CARTE_Y + CONNECTEUR_AV)
X0, X1 = carte[0] - MARGE, ant[0] + ANTENNE[0] + MARGE         # cavité
Y0 = CARTE_Y - MARGE
Y1 = max(CARTE_Y + CARTE[1], ant[1] + ANTENNE[1]) + MARGE
FX0, FX1, FY0, FY1 = X0 - FEUILLURE, X1 + FEUILLURE, Y0 - FEUILLURE, Y1 + FEUILLURE

# Plan de la feuillure : parallèle à la corde du dessus entre ses deux bords
PENTE = (dessus(FY1) - dessus(FY0)) / (FY1 - FY0)
ANGLE = math.degrees(math.atan(PENTE))
_prof = (TRAPPE_EP + ENFONCE) / math.cos(math.atan(PENTE))
def feuillure(y):
    # le dessus est bombé : le retrait est compté depuis la corde, son point le plus bas
    return dessus(FY0) + PENTE * (y - FY0) + _prof

# Repère de la trappe : v le long de la pente depuis le bord avant de la feuillure,
# w perpendiculaire. La cavité est creusée selon w, pour que la bordure y glisse droit.
COS, SIN = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
LONG = (FY1 - FY0) / COS
CAV_H = APPUI_H + CARTE_EP + JEU_HAUT
Z_PLAFOND = feuillure(FY0) + (LONG - FEUILLURE) * SIN + CAV_H * COS      # au plus haut, à l'arrière
Z_HAUT = round(Z_PLAFOND + TOIT, 4)


def incline(w):
    return {"origin": [0, round(FY0 - w * SIN, 6), round(feuillure(FY0) + w * COS, 6)],
            "x_dir": [1, 0, 0], "y_dir": [0, round(COS, 9), round(SIN, 9)]}


def capot():
    p = Piece("Capot", JEU, PAROI)
    c, cible = p.c, p.cible
    p.bloc(Z_HAUT)
    p.retrait()
    # Coins du contour extérieur : le côté décalé de d, coupé par l'arc avant puis le retrait
    d, zm = JEU + PAROI, Z_HAUT / 2
    pente = (LARG_AV - LARG_AR) / 2 / (Y_AR - FLECHE_AV)
    def bord(y):
        return demi_largeur(y) + d * math.hypot(1, pente)
    def intersection(ya, yb, dehors):
        for _ in range(60):
            ym = (ya + yb) / 2
            ya, yb = (ya, ym) if dehors(bord(ym), ym) else (ym, yb)
        return bord(ya), ya
    xv, yv = intersection(20, -5, lambda x, y: math.hypot(x, y - R_AV) > R_AV + d)
    xr, yr = intersection(40, 80, lambda x, y: math.hypot(x, y - C_AR[1]) < R_AR + MARGE_TOTALIS)
    def paire(x, y, z):
        return [round(x, 4), round(y, 4), round(z, 4)], [round(-x, 4), round(y, 4), round(z, 4)]
    p.conge("Coins avant", R_COIN_AV, *paire(xv, yv, zm))
    p.conge("Coins arriere", R_COIN_AR, *paire(xr, yr, zm))
    p.chanfrein("Bord du dessus", CH_DESSUS, [0, round(-d, 4), Z_HAUT])
    p.chanfrein("Bas de la jupe", CH_JUPE, [0, round(-d, 4), round(p.z_bas, 4)])
    p.empreinte()
    p.clips()

    p.esquisse("cavite", plan=incline(-1))
    c("sketch.rectangle.two_point", p0=pt(X0, FEUILLURE), p1=pt(X1, LONG - FEUILLURE))
    p.extrusion("Cavite", round(CAV_H + 1, 4), "cut", **cible)

    milieu = {"origin": [round((FX0 + FX1) / 2, 4), 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}
    p.esquisse("feuillure", plan=milieu)
    c("sketch.line", points=[pt(FY0, 10), pt(FY1, 10), pt(FY1, feuillure(FY1)), pt(FY0, feuillure(FY0))],
      closed=True)
    p.extrusion("Feuillure", round(FX1 - FX0, 4), "cut", direction="symmetric", **cible)

    # Plots du plafond : retiennent les deux coins arrière du circuit et le connecteur
    def plot(nom, x0, x1, y0, y1, h):
        w = APPUI_H + h + JEU_PLOT
        p.esquisse(nom, plan=incline(w))
        c("sketch.rectangle.two_point", p0=pt(x0, y0 - FY0), p1=pt(x1, y1 - FY0))
        p.extrusion(nom, round(CAV_H + 0.5 - w, 4), "join", **cible)
    ya = circuit[1] + CIRCUIT[1]
    plot("Plot arriere gauche", circuit[0] - 0.8, circuit[0] + 2.2, ya - 3.5, ya - 0.5, CIRCUIT_EP)
    plot("Plot arriere droit", circuit[0] + CIRCUIT[0] - 2.2, circuit[0] + CIRCUIT[0] + 0.8, ya - 3.5, ya - 0.5,
         CIRCUIT_EP)
    plot("Plot connecteur", XC - 4, XC + 4, CARTE_Y + 2, CARTE_Y + 5, CARTE_EP)

    # Sortie du câble à l'avant, dans l'axe du connecteur, assez grande pour la fiche
    # centré sur le connecteur, 0,2 mm plus bas : la fiche suit la pente de la trappe
    zb = feuillure(CARTE_Y) + APPUI_H + (CIRCUIT_EP + CARTE_EP) / 2 - CABLE_H / 2 - 0.2
    zh = zb + CABLE_H
    p.esquisse("cable", z=zb)
    c("sketch.rectangle.two_point", p0=pt(XC - CABLE_L / 2, -20), p1=pt(XC + CABLE_L / 2, CARTE_Y + 0.4))
    p.extrusion("Sortie du cable", CABLE_H, "cut", **cible)
    def avant(x):
        return R_AV - math.sqrt((R_AV + d) ** 2 - x * x)
    xa, xb = XC - CABLE_L / 2, XC + CABLE_L / 2
    p.chanfrein("Sortie du cable adoucie", CH_CABLE, *[[round(x, 4), round(avant(x), 4), round(z, 4)]
                for x, z in ((xa, (zb + zh) / 2), (xb, (zb + zh) / 2), (XC, zb), (XC, zh))])
    return p


def trappe():
    """À plat, dans sa position d'impression ; x et y du compteur, y = 0 au bord avant."""
    p = Piece("Trappe", JEU, PAROI)
    c, cible = p.c, p.cible
    x0, x1 = FX0 + TRAPPE_JEU, FX1 - TRAPPE_JEU
    long_y = LONG - 2 * TRAPPE_JEU
    dy = FY0 + TRAPPE_JEU                      # y du compteur au bord avant de la trappe
    p.esquisse("plaque")
    c("sketch.rectangle.two_point", p0=pt(x0, 0), p1=pt(x1, long_y))
    p.extrusion("Plaque", TRAPPE_EP, "new", body_name="Trappe")
    zm = TRAPPE_EP / 2
    # le coin avant droit, plus rond, passe devant la paroi bombée du capot au montage
    p.conge("Coin avant droit", 4.5, [round(x1, 4), 0, zm])
    p.conge("Coins", 1.5, *[[round(x, 4), round(y, 4), zm] for x, y in ((x0, 0), (x0, long_y), (x1, long_y))])
    # chanfreins : entrée dans la feuillure en haut, patte d'éléphant en bas
    p.chanfrein("Bords", 0.3, [0, 0, TRAPPE_EP], [0, 0, 0])
    # Bordure, corps à part puis réuni : un bloc, ses nervures, puis l'intérieur évidé
    bx0, bx1 = X0 + TRAPPE_JEU, X1 - TRAPPE_JEU
    by0, by1 = FEUILLURE, long_y - FEUILLURE
    p.esquisse("bordure")
    c("sketch.rectangle.two_point", p0=pt(bx0, by0), p1=pt(bx1, by1))
    p.extrusion("Bordure", TRAPPE_EP + BORD_H, "new", body_name="Bordure")
    p.corps, bord = "Bordure", {"targets": ["Bordure"]}
    zb = TRAPPE_EP + BORD_H / 2
    p.conge("Coin avant droit de la bordure", 3.3, [round(bx1, 4), round(by0, 4), zb])
    p.conge("Coins de la bordure", 1.0,
            *[[round(x, 4), round(y, 4), zb] for x, y in ((bx0, by0), (bx0, by1), (bx1, by1))])
    p.chanfrein("Entree de la bordure", 0.4, [0, round(by0, 4), TRAPPE_EP + BORD_H])
    e = R_NERV - BOSSE
    places = [(x, by0 + e) for x in (bx0 + 3, 4, 24)]      # devant : hors du passage du câble
    places += [(x, by1 - e) for x in (bx0 + 9, (bx0 + bx1) / 2, bx1 - 9)]
    places += [(x, by0 + (by1 - by0) * t) for x in (bx0 + e, bx1 - e) for t in (0.4, 0.8)]
    for i, (x, y) in enumerate(places, 1):
        p.esquisse(f"serrage {i}")
        c("sketch.circle.center", center=pt(x, y), radius=R_NERV)
        p.extrusion(f"Serrage {i}", TRAPPE_EP + NERV_H, "join", **bord)
    def evide(nom, x0, x1, y0, y1):
        p.esquisse(nom, z=TRAPPE_EP)
        c("sketch.rectangle.two_point", p0=pt(x0, y0), p1=pt(x1, y1))
        p.extrusion(nom, BORD_H + 1, "cut", **bord)
    p.esquisse("interieur", z=TRAPPE_EP)       # pan coupé derrière le coin très arrondi
    ix0, ix1, iy0, iy1 = bx0 + BORD_EP, bx1 - BORD_EP, by0 + BORD_EP, by1 - BORD_EP
    c("sketch.line", points=[pt(ix0, iy0), pt(ix1 - 1.8, iy0), pt(ix1, iy0 + 1.8), pt(ix1, iy1), pt(ix0, iy1)],
      closed=True)
    p.extrusion("Interieur de la bordure", BORD_H + 1, "cut", **bord)
    evide("Passage de la fiche", XC - CABLE_L / 2 - 0.5, XC + CABLE_L / 2 + 0.5, by0 - 1, by0 + BORD_EP + 1)
    p.corps = "Trappe"
    c("solid.combine", target="Trappe", tools=["Bordure"], operation="join", name="Bordure reunie")
    # Flèche sous la carte : le connecteur va de ce côté
    ya = circuit[1] - dy + 6
    p.esquisse("fleche")
    c("sketch.line", points=[pt(XC, ya), pt(XC + 6, ya + 9), pt(XC - 6, ya + 9)], closed=True)
    p.extrusion("Fleche avant", TRAPPE_EP + 0.6, "join", **cible)
    # Longerons : le circuit repose dessus par ses deux grands bords
    for nom, x in (("gauche", circuit[0]), ("droit", circuit[0] + CIRCUIT[0] - APPUI_L)):
        p.esquisse("appui " + nom)
        c("sketch.rectangle.two_point", p0=pt(x, circuit[1] - dy), p1=pt(x + APPUI_L, circuit[1] - dy + CIRCUIT[1]))
        p.extrusion("Appui " + nom, TRAPPE_EP + APPUI_H, "join", **cible)
    # Butées en équerre aux coins, 0,3 mm de jeu ; l : longueurs en x et en y
    def butees(nom, coin, dim, h, e, l, sans=None):
        for i in (0, 1):
            for j in (0, 1):
                sx, sy = (1 if i else -1), (1 if j else -1)
                cx, cy = coin[0] + i * dim[0] + sx * 0.3, coin[1] - dy + j * dim[1] + sy * 0.3
                if (i, j) != sans:
                    p.esquisse(f"butee {nom} {i}{j}")
                q = [(0, 0), (-l[0], 0), (-l[0], e), (e, e), (e, -l[1]), (0, -l[1])]
                if (i, j) == sans:                         # le fil passe ici : la branche en x recule
                    q = [(0, 0), (0, -l[1]), (e, -l[1]), (e, 0)]
                    p.esquisse(f"butee {nom} recul")
                    c("sketch.rectangle.two_point", p0=pt(cx - sx * (FIL + 0.3), cy),
                      p1=pt(cx - sx * (FIL + 0.3 + l[0]), cy + sy * e))
                    p.extrusion(f"Butee {nom} reculee", TRAPPE_EP + h, "join", **cible)
                    p.esquisse(f"butee {nom} {i}{j}")
                c("sketch.line", points=[pt(cx + sx * a, cy + sy * b) for a, b in q], closed=True)
                p.extrusion(f"Butee {nom} {i}{j}", TRAPPE_EP + h, "join", **cible)
    butees("antenne", ant, ANTENNE, ANTENNE_EP, 0.8, (4.0, 4.0), sans=(1, 0))
    butees("carte", circuit, CIRCUIT, APPUI_H + CIRCUIT_EP + 0.8, 1.2, (3.0, 5.0))
    return p


if __name__ == "__main__":
    print({"capot": capot, "trappe": trappe}[sys.argv[1]]().json())
