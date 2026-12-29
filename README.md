# Lecture NFC d'un compteur d'eau aquastream avec ESPHome

**Français** · [English](README.en.md)

Lit une fois par jour l'index d'un compteur d'eau équipé d'un module INTEGRA Metering *aquastream wireless M-Bus*, par sa
puce NFC, et l'envoie à Home Assistant. Le lecteur est sur pile, dans un boîtier imprimé en 3D qui se clipse sur le
compteur sans le modifier.

![Boîtier ESP sous une étagère, et vue éclatée](boitier/assemblage.png)

> [!WARNING]
> - **Essayé sur un seul compteur.** Le vôtre peut être différent : faire le [contrôle préalable](#1-contrôler-son-compteur) avant tout achat.
> - Le compteur appartient en général au **service des eaux**. Ne pas toucher aux scellés, et demander l'accord en cas de doute.
> - La **pile lithium 18650** utilisée n'a pas de circuit de protection : risque d'incendie en cas d'erreur.
> - Projet personnel, **sans aucune garantie**. Lire l'[avertissement complet](#avertissement).

## Ce que le projet fait, et ne fait pas

- Un index **par jour**, au litre près : c'est tout ce que la puce fournit en clair.
- Consommation quotidienne, hebdomadaire, mensuelle et annuelle dans Home Assistant, avec alerte de pile faible.
- **Pas** de consommation en direct ni de détection de fuite immédiate.
- **Lecture seule** : rien n'est écrit dans la puce, aucune protection n'est contournée, la radio wM-Bus n'est pas utilisée.

## Matériel

| Quantité | Élément | Remarque |
|---|---|---|
| 1 | LILYGO **T-Energy S3** (ESP32-S3, 16 Mo) | support et charge 18650 intégrés |
| 1 | Pile 18650, p. ex. Panasonic NCR18650GA 3450 mAh | non protégée ; l'acheter chez un revendeur sérieux |
| 1 | Seeed **Grove NFC** (113020006) | PN532, antenne séparée, en UART |
| 1 | Câble Qwiic → Grove (SparkFun PRT-15109) | à rallonger avec le câble fourni avec la carte Grove |
| 1 | Transistor NPN **PN2222A** | attention au brochage inversé du P2N2222A |
| 1 | Résistance 470 Ω | base du transistor |
| 1 | Résistance 10 kΩ | base vers GND |
| env. 100 g | Filament PETG | |
| | Adhésif double face, gaine thermorétractable, fil fin | |

Outils : imprimante 3D, fer à souder, multimètre, câble USB-C. Il faut aussi un Home Assistant et du Wi-Fi 2,4 GHz près du compteur.

## Marche à suivre

### 1. Contrôler son compteur

Avant d'acheter quoi que ce soit : la tête du compteur doit porter un logo NFC, et une application de lecture NFC sur
téléphone doit y voir une puce **NTAG I2C Plus 2k**. Si l'application permet de lire la mémoire, la page 0x0E doit contenir
l'index en litres : voir [la carte mémoire](docs/puce-nfc.md).

### 2. Imprimer le boîtier

Commencer par le gabarit et l'essayer sur le compteur. Fichiers, réglages et montage : [docs/impression-3d.md](docs/impression-3d.md).

### 3. Câbler

Quatre fils, un transistor et deux résistances. **Le transistor n'est pas facultatif** : sans lui, la carte NFC vide la pile
en quelques jours. Schéma et pièges : [docs/cablage.md](docs/cablage.md).

### 4. Flasher l'ESP32

Remplir `secrets.yaml`, puis charger par USB : [esphome/README.md](esphome/README.md).

### 5. Installer dans Home Assistant

Package, ajout de la carte, tableau de bord : [homeassistant/README.md](homeassistant/README.md).

### 6. Poser et régler

Essayer la lecture avec le bouton **Relire le compteur** avant de clipser le capot définitivement. Régler ensuite l'heure
de lecture selon [la bascule de votre compteur](docs/puce-nfc.md#trouver-lheure-de-bascule-de-votre-compteur).

## Contenu du dépôt

| Dossier | Contenu |
|---|---|
| [esphome/](esphome/README.md) | programme, composant de lecture NFC, essais |
| [homeassistant/](homeassistant/README.md) | package et tableau de bord |
| [boitier/](boitier/) | STL et sources SolidCraft |
| [docs/](docs/) | câblage, puce NFC, impression |

## État

En service depuis fin décembre 2026 sur un compteur. L'autonomie sur plusieurs mois et le comportement au passage à l'heure d'été ne
sont pas encore connus.

## Avertissement

- Ce projet est personnel et **indépendant** : il n'est ni affilié à INTEGRA Metering, LILYGO, Seeed, ESPHome ou Home
  Assistant, ni approuvé par eux. Les marques appartiennent à leurs propriétaires.
- Le matériel, le logiciel et les plans sont fournis **« en l'état », sans garantie d'aucune sorte**. Vous les utilisez à vos
  risques ; l'auteur ne répond pas des dommages au compteur, au logement, aux personnes ou aux données.
- Le compteur est un instrument de mesure officiel, en général propriété du distributeur. Ne pas l'ouvrir, ne pas toucher aux
  scellés, ne masquer ni le cadran ni les indications. Le respect des règles locales et du contrat vous revient.
- Les valeurs lues sont **indicatives**. Seul le relevé du distributeur fait foi pour la facturation.
- N'utiliser ce projet que sur **son propre** raccordement : l'index d'un tiers est une donnée personnelle.
- **Pile lithium** : respecter la polarité (une inversion peut détruire la carte), ne pas la court-circuiter, la percer ni la
  charger sans surveillance ; garder le boîtier à l'abri des projections d'eau, car il n'est **pas étanche**. L'arrêt logiciel
  à 3,1 V ne remplace pas un circuit de protection.

## Développé avec une IA

Le code, les modèles 3D et la documentation ont été écrits en grande partie par **Claude** (Anthropic), avec Claude Code, sous
la direction de l'auteur. L'auteur a choisi le matériel, pris les mesures, imprimé, soudé et essayé le montage sur son
compteur. Relisez le code et les plans avant de les utiliser, comme pour tout projet trouvé en ligne.

## Licence

La même répartition qu'ESPHome, voir [LICENSE](LICENSE) :

- fichiers C++ (`.cpp`, `.h`) : **GPLv3** ;
- tout le reste (YAML, Python, documentation, modèles 3D) : **MIT**.

Un programme compilé contient du code GPLv3 d'ESPHome : le distribuer impose de respecter la GPLv3.
