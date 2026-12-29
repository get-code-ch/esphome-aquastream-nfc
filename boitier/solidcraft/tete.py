"""Tête du module aquastream AQS-W8 et outils communs aux pièces SolidCraft.

Vue de côté du plan fabricant (9-730-TD-EN-09, p. 4), de haut en bas :
  - le capot blanc, 8 mm à l'arrière, 6 mm à l'avant : le dessus descend ;
  - le collier noir, 11 mm, de la même largeur que le blanc ;
  - le ressaut : le corps rentre de 2 mm. C'est là que les clips accrochent.

Repère : x = largeur (0 au milieu), y = profondeur depuis le bord avant
(bombé), z = 0 au ressaut, sous le collier.
Cotes validées sur un compteur réel par le gabarit (gabarit.py).
"""
import json
import math

# --- Cotes de la tête (plan du fabricant) ---
LARG_AV, LARG_AR = 89.0, 73.0     # largeur aux coins avant / arrière
FLECHE_AV, FLECHE_AR = 9.5, 9.5   # flèches du bord avant bombé / arrière concave
PROF = 58.0                        # profondeur au milieu
NFC = (17.0, 35.0)                 # centre du logo NFC
# Dessus : (y, hauteur au-dessus du ressaut), au milieu de la largeur
DESSUS = [(1.3, 16.9), (39.5, 18.79), (65.8, 19.0)]
DEPOUILLE = 0.45                   # le bas du collier est en retrait de sa partie la plus large

JEU_Z = 0.2                        # entre le dessus et la pièce
MARGE_TOTALIS = 3.0                # la pièce s'arrête avant le totalisateur
# Clips : rampes à 45°, donc imprimables sans support, et sans fente (celles de
# la v2 amorçaient une rupture) : c'est la paroi, haute de 19 mm, qui fléchit.
CLIP_IN = 1.2                      # saillie vers l'intérieur du contour
CLIP_AV, CLIP_COTE = 24.0, 12.0    # longueurs
CLIP_JEU = 0.15                    # entre la rampe et l'arête du collier


def rayon(corde, fleche):
    return ((corde / 2) ** 2 + fleche ** 2) / (2 * fleche)


R_AV = rayon(LARG_AV, FLECHE_AV)
R_AR = rayon(LARG_AR, FLECHE_AR)
C_AR = (0.0, PROF + R_AR)          # centre de l'arc arrière (côté totalisateur)
Y_AR = PROF + FLECHE_AR            # y des coins arrière

(_y0, _z0), (_y1, _z1), (_y2, _z2) = [(y, z + JEU_Z) for y, z in DESSUS]
_k = ((_z2 - _z1) / (_y2 - _y1) - (_z1 - _z0) / (_y1 - _y0)) / (_y2 - _y0)


def dessus(y):
    """Dessous de la pièce : dessus de la tête + JEU_Z (parabole par les 3 points)."""
    return _z0 + (_z1 - _z0) / (_y1 - _y0) * (y - _y0) + _k * (y - _y0) * (y - _y1)


def demi_largeur(y):
    return LARG_AV / 2 - (LARG_AV - LARG_AR) / 2 / (Y_AR - FLECHE_AV) * (y - FLECHE_AV)


def pt(a, b):
    return [round(a, 4), round(b, 4)]


class Piece:
    """Accumule les commandes SolidCraft d'une pièce clipsée sur la tête."""

    def __init__(self, corps, jeu, paroi):
        self.cmds, self.corps, self.jeu, self.paroi = [], corps, jeu, paroi
        self.cible = {"targets": [corps]}
        self.rampe = jeu + DEPOUILLE - CLIP_JEU           # z où la rampe quitte la paroi
        self.z_pointe = self.rampe - jeu - CLIP_IN        # z où elle atteint sa saillie
        self.z_entree = self.z_pointe - 0.5 - jeu - CLIP_IN   # fin du biseau d'entrée
        self.z_bas = self.z_entree - 0.2

    def c(self, command, **params):
        self.cmds.append({"command": command, "params": params})

    def contour(self):
        """Le contour de la tête : arc avant, côté droit, arc arrière, côté gauche."""
        a, b, c = LARG_AV / 2, LARG_AR / 2, self.c
        c("sketch.arc.three_point", start=[-a, FLECHE_AV], through=[0, 0], end=[a, FLECHE_AV],
          construction=True, id="avant")
        c("sketch.line", points=[[a, FLECHE_AV], [b, Y_AR]], construction=True, id="droite")
        c("sketch.arc.three_point", start=[b, Y_AR], through=[0, PROF], end=[-b, Y_AR],
          construction=True, id="arriere")
        c("sketch.line", points=[[-b, Y_AR], [-a, FLECHE_AV]], construction=True, id="gauche")

    def decalage(self, distance, nom):
        """Un contour décalé (réel) : distance > 0 vers l'extérieur."""
        side = [0, -30] if distance > 0 else [0, 30]
        self.c("sketch.offset", curves=["avant"], distance=abs(distance), side=side, param=nom)

    def esquisse(self, nom, plan="XY", z=0):
        self.c("sketch.create", plane=plan, offset=round(z, 4), name="Esq " + nom)

    def extrusion(self, nom, distance, operation, **kw):
        self.c("sketch.finish")
        self.c("solid.extrude", distance=distance, operation=operation, name=nom, **kw)

    def conge(self, nom, rayon, *aretes):
        """Arrondit des arêtes, chacune donnée par un de ses points."""
        self.c("solid.fillet", name=nom, radius=rayon, body=self.corps, edges=list(aretes))

    def chanfrein(self, nom, distance, *aretes):
        self.c("solid.chamfer", name=nom, distance=distance, body=self.corps, edges=list(aretes))

    def bloc(self, z_haut):
        self.z_haut, self.hauteur = z_haut, round(z_haut - self.z_bas, 4)
        self.esquisse("bloc", z=self.z_bas)
        self.contour()
        self.decalage(self.jeu + self.paroi, "dec_bloc")
        self.extrusion("Bloc", self.hauteur, "new", body_name=self.corps)

    def empreinte(self):
        """Soustrait la tête du compteur, avec son jeu : contour, puis dessus en pente."""
        c = self.c
        self.esquisse("tete", z=self.z_bas - 1)
        self.contour()
        self.decalage(self.jeu, "dec_tete")
        self.extrusion("Tete", round(self.z_haut + 1 - self.z_bas + 1, 4), "new", body_name="Tete")
        ya, yb, ym = -5.0, 80.0, 30.0
        # au-delà du dernier point mesuré, le dessus reste horizontal
        self.esquisse("dessus", plan="YZ")
        c("sketch.arc.three_point", start=pt(ya, dessus(ya)), through=pt(ym, dessus(ym)), end=pt(_y2, _z2))
        c("sketch.line", points=[pt(_y2, _z2), pt(yb, _z2), pt(yb, self.z_haut + 5),
                                 pt(ya, self.z_haut + 5), pt(ya, dessus(ya))])
        self.extrusion("Dessus en pente", 120, "cut", direction="symmetric", targets=["Tete"])
        c("solid.combine", target=self.corps, tools=["Tete"], operation="cut", name="Empreinte de la tete")

    def clips(self):
        """Trois clips de même profil (d = distance vers l'extérieur du contour, z)."""
        c, jeu, mil = self.c, self.jeu, self.jeu + self.paroi / 2
        profil = [(mil, self.rampe), (jeu, self.rampe), (-CLIP_IN, self.z_pointe),
                  (-CLIP_IN, self.z_pointe - 0.5), (jeu, self.z_entree), (mil, self.z_entree)]
        self.esquisse("clip avant", plan="YZ")
        c("sketch.line", points=[pt(-d, z) for d, z in profil], closed=True)
        c("sketch.finish")
        c("solid.revolve", axis={"origin": [0, R_AV, 0], "dir": [0, 0, 1]}, direction="symmetric",
          angle=round(math.degrees(CLIP_AV / R_AV), 3), operation="join", name="Clip avant", **self.cible)

        ax, ay, bx, by = LARG_AV / 2, FLECHE_AV, LARG_AR / 2, Y_AR
        long_cote = math.hypot(bx - ax, by - ay)
        u = ((bx - ax) / long_cote, (by - ay) / long_cote)   # le long du côté droit, vers l'arrière
        n = (u[1], -u[0])                                     # normale vers l'extérieur (côté droit)
        t = long_cote - 6 - CLIP_COTE / 2                     # milieu du clip : finit à 6 mm du coin
        for s, nom in ((1, "droit"), (-1, "gauche")):
            plan = {"origin": [round(s * (ax + u[0] * t), 4), round(ay + u[1] * t, 4), 0],
                    "x_dir": [s * n[0], n[1], 0], "y_dir": [0, 0, 1]}
            self.esquisse("clip " + nom, plan=plan)
            c("sketch.line", points=[pt(d, z) for d, z in profil], closed=True)
            self.extrusion("Clip " + nom, CLIP_COTE, "join", direction="symmetric", **self.cible)

    def retrait(self):
        """Rien côté totalisateur."""
        self.esquisse("retrait", z=self.z_bas - 1)
        self.c("sketch.circle.center", center=list(C_AR), radius=R_AR + MARGE_TOTALIS)
        self.extrusion("Retrait", self.hauteur + 2, "cut", **self.cible)

    def json(self):
        return json.dumps({"commands": self.cmds}, indent=1, ensure_ascii=False)
