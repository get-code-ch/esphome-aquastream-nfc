#!/usr/bin/env python3
"""Gabarit d'essai du capot NFC, pour SolidCraft (v3).

Écrit le script de commandes SolidCraft (JSON) qui construit le gabarit : un
bloc aux contours de la tête aquastream (tete.py), dont on soustrait la tête
elle-même, avec trois clips qui passent sous le collier noir.

Le dessus du cadre est plat et horizontal : la pente de la tête est rattrapée
par son épaisseur (1,6 mm à l'arrière, près de 4 mm à l'avant). À trancher
retourné (--rotate-x 180), le cadre sur le plateau.

    python3 gabarit.py > gabarit.json
    solidcraft-cli run gabarit.json --save gabarit.sc --out ../stl/capot-nfc-gabarit.stl
"""
from tete import C_AR, DESSUS, JEU_Z, MARGE_TOTALIS, NFC, R_AR, Piece, demi_largeur

JEU, PAROI = 0.6, 1.6              # paroi = 4 cordons de 0,4 : pas de remplissage
GAB_EP, GAB_BORD, GAB_BRAS = 1.6, 8.0, 3.0

p = Piece("Gabarit", JEU, PAROI)
c, GAB = p.c, p.cible
Z_HAUT = max(z for _, z in DESSUS) + JEU_Z + GAB_EP

p.bloc(Z_HAUT)

# Fenêtre, à gab_bord du bord extérieur et du retrait arrière
p.esquisse("fenetre", z=p.z_bas - 1)
p.contour()
p.decalage(JEU + PAROI - GAB_BORD, "dec_fenetre")
c("sketch.circle.center", center=list(C_AR), radius=R_AR + MARGE_TOTALIS + GAB_BORD)
p.extrusion("Fenetre", p.hauteur + 2, "cut", profiles=[{"point": [0, 20]}], **GAB)

# Cible sur le logo NFC et bras qui la portent (la croix centrale de la v2 ne
# donnait que des fils)
x, y = NFC
Z_BRAS = 10.0
def piece(nom, dessin):
    p.esquisse(nom.lower(), z=Z_BRAS)
    dessin()
    p.extrusion(nom, round(Z_HAUT - Z_BRAS, 4), "join", **GAB)
def anneau():
    c("sketch.circle.center", center=[x, y], radius=8.5)
    c("sketch.circle.center", center=[x, y], radius=5.5)
piece("Bras droit", lambda: c("sketch.rectangle.two_point", p0=[x + 7, y - GAB_BRAS / 2],
                              p1=[demi_largeur(y) - 2, y + GAB_BRAS / 2]))
piece("Bras avant", lambda: c("sketch.rectangle.two_point", p0=[x - GAB_BRAS / 2, 4],
                              p1=[x + GAB_BRAS / 2, y - 7]))
piece("Cible", anneau)

p.empreinte()
p.clips()
p.retrait()

# Languette pour décoller la pièce du plateau
p.esquisse("languette", z=Z_HAUT - GAB_EP)
c("sketch.rectangle.rounded", p0=[-7, -(JEU + PAROI) - 9], p1=[7, -(JEU + PAROI) + 1], radius=2)
p.extrusion("Languette", GAB_EP, "join", **GAB)

print(p.json())
