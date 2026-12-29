# Câblage et économie d'énergie

> **Avant de souder :** retirer la pile, couper l'interrupteur et débrancher l'USB. La pile 18650 conseillée n'a pas de
> circuit de protection : un court-circuit peut provoquer un incendie. Isoler chaque soudure (gaine thermorétractable) et
> contrôler l'absence de court-circuit entre 3V3 et GND au multimètre avant de remettre la pile.

![Câblage du transistor](cablage-transistor.svg)

## Liaison entre les cartes

Le connecteur JST-SH « Qwiic » de la T-Energy S3 est en réalité câblé sur l'**UART0**, pas sur l'I²C. C'est ce qu'il
faut à la carte Grove NFC, qui parle en UART par défaut.

| Fil | T-Energy S3 | Carte Grove NFC |
|---|---|---|
| Jaune | RXD (GPIO 44) | TX |
| Bleu | TXD (GPIO 43) | RX |
| Rouge | 3V3 | VCC |
| Noir | GND, **à travers le transistor** | GND |

Les couleurs varient selon les câbles : se fier aux noms des broches. Si le lecteur reste muet, contrôler d'abord le
croisement TX/RX (ou échanger `tx_pin`, `rx_pin` et `broche_tx` dans le YAML). Le câble Qwiic → Grove de 100 mm est
trop court : sur le montage d'origine, il est rallongé à environ 28 cm avec le câble fourni avec la carte Grove.

## Pourquoi un transistor

Mettre le PN532 en veille ne suffit pas. La carte Grove continue de consommer
([36 mA à vide mesurés par un utilisateur](https://forum.seeedstudio.com/t/grove-nfc-low-power-mode/251091)), et le 3V3 du
connecteur « Qwiic » reste alimenté pendant la veille de l'ESP32. La pile se vide alors en quelques jours.

Un transistor NPN **PN2222A** coupe donc la masse de la carte Grove hors lecture :

| PN2222A | Branchement |
|---|---|
| Émetteur (E) | GND de la T-Energy (fil noir, côté T-Energy) |
| Collecteur (C) | fil noir, côté carte Grove |
| Base (B) | **GPIO 2** par une résistance de 470 Ω, et GND par une résistance de 10 kΩ |

La résistance de 10 kΩ garde le transistor bloqué pendant la veille. Mesures sur le montage d'origine :

| | Tension de la pile |
|---|---|
| Sans transistor | 3,90 → 3,76 V en 13 h 25 |
| Avec transistor | 3,70 → 3,71 V en 24 h, soit aucune baisse mesurable |

L'autonomie réelle sur plusieurs mois n'est pas encore connue.

## Pièges

- **Brochage du transistor.** PN2222A : E, B, C de gauche à droite, face plate vers vous. Le **P2N2222A** est inversé
  (C, B, E). Vérifier la fiche technique de la pièce achetée.
- **TX doit rester au niveau haut en veille.** Masse coupée, la carte Grove remonte vers 3,3 V : une ligne TX à 0 V lui
  servirait de masse et la réalimenterait. Le composant `compteur_nfc` fige la broche au niveau haut (`gpio_hold_en`).
- **`broche_tx` et `tx_pin` doivent désigner la même broche** dans le YAML.
- **Pas de métal près de l'antenne**, pile comprise : il la désaccorde. D'où deux boîtiers séparés.
