# Boîtier imprimé en 3D

Deux boîtiers séparés : le **capot NFC**, clipsé sur la tête du compteur sans colle ni outil, et le **boîtier ESP**
(carte et pile), suspendu au bord d'une planche à côté.

| Capot NFC et trappe | Boîtier ESP et pinces |
|---|---|
| ![Capot NFC](../boitier/capot-nfc-coupes.png) | ![Assemblage](../boitier/assemblage.png) |

## Pièces

| Fichier | Orientation | Durée | Matière |
|---|---|---|---|
| [capot-nfc-gabarit.stl](../boitier/stl/capot-nfc-gabarit.stl) (essai) | retourné (180° autour de X) | 1 h 40 | |
| [capot-nfc-capot.stl](../boitier/stl/capot-nfc-capot.stl) | retourné (180° autour de X) | 3 h 38 | 32 g |
| [capot-nfc-trappe.stl](../boitier/stl/capot-nfc-trappe.stl) | telle quelle | 48 min | 6 g |
| [boitier-esp-boitier.stl](../boitier/stl/boitier-esp-boitier.stl) | tel quel | 3 h 24 | 29 g |
| [boitier-esp-couvercle.stl](../boitier/stl/boitier-esp-couvercle.stl) | tel quel | 54 min | 9 g |
| [pinces-etagere.stl](../boitier/stl/pinces-etagere.stl) (les deux) | telles quelles | 2 h 16 | 20 g |

Durées sur une Creality Ender 6. **Imprimer d'abord le gabarit** et l'essayer sur le compteur : il a le même contour et les
mêmes clips que le capot, et sa cible doit tomber sur le logo NFC. S'il force ou ne tient pas, ne pas insister.

## Réglages

| Réglage | Valeur |
|---|---|
| Matière | PETG (lieu humide) ; essayé avec du PolyLite PETG |
| Buse | 0,4 mm, 240 °C |
| Plateau | 75 °C (première couche 80 °C) |
| Couche | 0,2 mm |
| Parois, dessus, dessous | 3 périmètres, 4 couches, 4 couches |
| Remplissage | 20 % |
| Débit | 0,95 (à étalonner sur votre imprimante) |
| Supports | aucun |

## Montage

1. **Trappe** : coller l'antenne entre ses butées (adhésif double face), centrée sous le logo NFC du compteur. Poser la carte
   Grove sur ses deux longerons, connecteur du côté de la flèche. Enrouler le fil d'antenne *devant* l'antenne, pas dessus.
2. **Capot** : y emboîter la trappe (dix nervures la serrent), puis brancher le câble Grove par le passage avant.
3. **Boîtier ESP** : poser la carte sur ses quatre appuis, faire sortir le câble, fermer le couvercle.
4. **Pinces** : les enfiler sur le boîtier **par l'arrière**, du côté opposé à l'USB-C (l'interrupteur les bloque à
   l'avant), puis glisser le tout sur le bord de la planche.
5. **Compteur** : crocheter l'avant du capot, puis rabattre l'arrière. Il ne doit couvrir ni le cadran ni les scellés.

![Coupe des pinces](../boitier/pinces-etagere.png)

Les pinces sont prévues pour une planche de **18 mm**. Pour une autre épaisseur, changer le paramètre `planche`.

## Modifier les modèles

Les sources sont dans [boitier/solidcraft/](../boitier/solidcraft/), faites avec SolidCraft 0.68.0 : les `.sc` s'ouvrent dans
l'application, les `.json` sont les recettes en texte, et les `.py` génèrent certaines recettes. Les cotes de la tête du
compteur sont dans [tete.py](../boitier/solidcraft/tete.py), communes au gabarit, au capot et à la trappe.

```bash
cd boitier/solidcraft

# Capot et trappe
for p in capot trappe; do
  python3 capot.py $p > $p.json
  solidcraft-cli run $p.json --save $p.sc --out ../stl/capot-nfc-$p.stl
done

# Gabarit
python3 gabarit.py > gabarit.json
solidcraft-cli run gabarit.json --save gabarit.sc --out ../stl/capot-nfc-gabarit.stl

# Boîtier ESP et pinces : paramètres en tête des .json, STL écrits par la recette
solidcraft-cli run boitier-esp.json --script-relative --save boitier-esp.sc
solidcraft-cli run pinces-etagere.json --script-relative --save pinces-etagere.sc

# Assemblage (contrôle du montage, pas à imprimer), à refaire après les deux précédents
python3 assemblage.py > assemblage.json
solidcraft-cli run assemblage.json --save assemblage.sc
```
