# Programme de l'ESP32 et flashage

Essayé avec ESPHome 2026.12.1 sur une LILYGO T-Energy S3. Version minimale : 2026.12.0.

## 1. Préparer

```bash
git clone https://github.com/get-code-ch/esphome-aquastream-nfc.git
cd esphome-aquastream-nfc/esphome
uv tool install --python 3.13 esphome     # ou : pip install esphome, dans un environnement virtuel
cp secrets.yaml.example secrets.yaml
openssl rand -base64 32                   # clé à mettre dans api_encryption_key
```

Remplir `secrets.yaml` (ignoré par Git : ne jamais le publier). Dans `compteur-eau.yaml`, contrôler `heure_lecture`
([trouver la bonne heure](../docs/puce-nfc.md#trouver-lheure-de-bascule-de-votre-compteur)) et `timezone`.

Le PC, la carte et Home Assistant sont supposés sur le même réseau, par exemple `192.168.1.0/24`. Sinon, le nom
`compteur-eau.local` (mDNS) ne passe pas : activer le bloc `manual_ip` et utiliser cette adresse partout.

## 2. Premier chargement par USB

Brancher la carte en USB-C, puis :

```bash
esphome run compteur-eau.yaml --device /dev/ttyACM0
```

- Windows : port `COM3` ou similaire ; macOS : `/dev/cu.usbmodem…`.
- Linux, « permission denied » : ajouter l'utilisateur au groupe `dialout`, puis rouvrir la session.
- Une carte endormie n'apparaît pas en USB : appuyer sur **RST** juste avant de lancer la commande.
- Port toujours absent : maintenir **BOOT**, appuyer sur **RST**, relâcher **BOOT**.

## 3. Mises à jour par Wi-Fi

La carte dort presque tout le temps. Activer d'abord la **maintenance** dans [Home Assistant](../homeassistant/README.md), puis
attendre le réveil du soir ou appuyer sur RST. Ensuite :

```bash
esphome run compteur-eau.yaml      # charger
esphome logs compteur-eau.yaml     # journaux
```

Désactiver la maintenance à la fin, sinon la pile se vide.

## Fonctionnement

Une fois par jour à `heure_lecture` (22 h) :

1. mesure de la pile ; sous `tension_coupure` (3,1 V), retour en veille sans NFC ni Wi-Fi ;
2. carte Grove alimentée, lecture de la puce Wi-Fi éteint, puis carte coupée ;
3. Wi-Fi (20 s au plus), puis attente de Home Assistant (40 s au plus) ;
4. envoi, 3 s d'attente, veille. Filet de sécurité : 90 s d'éveil au maximum, sauf en maintenance.

En cas d'échec, trois nouveaux essais à 30 min d'intervalle. Un index lu mais pas envoyé est gardé et renvoyé sans relire
la puce. Un index inférieur au précédent est refusé : après un changement de compteur, couper l'alimentation (pile et USB).
À la mise sous tension, la carte lit et envoie aussitôt, puis attend 22 h.

## Dépannage

| « Lecture NFC » | À contrôler |
|---|---|
| Lecteur NFC muet | croisement TX/RX, transistor (brochage, GPIO 2), soudures |
| Puce du compteur introuvable | position de l'antenne sur le logo NFC, fiche de l'antenne, métal à proximité |
| Lecture refusée | puce d'un autre type ou protégée |
| Données invalides | organisation de la mémoire différente ; voir [puce-nfc.md](../docs/puce-nfc.md) |

## Essais sur le PC, sans matériel

```bash
g++ -std=c++17 -Wall -Wextra -o /tmp/test_lecture tests/test_lecture.cpp && /tmp/test_lecture
```
