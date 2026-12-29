# Puce NFC du compteur

Ces observations viennent d'**un seul compteur** (module INTEGRA Metering *aquastream wireless M-Bus*). Rien ne garantit
que les autres modèles, versions ou configurations soient identiques. Les exemples ci-dessous sont fictifs.

La puce est une NTAG I2C Plus 2k (ISO 14443A). Les pages 0x00 à 0x0F (4 octets chacune) sont en clair. À partir de 0x10,
la puce refuse la lecture : ce projet **ne cherche pas à contourner cette protection**. Il n'envoie que la sélection de la
puce et la commande READ, et n'écrit jamais.

| Page | Contenu | Exemple |
|---|---|---|
| 0x05 | Numéro de série (entier petit-boutiste) — à ne pas publier | |
| 0x06–0x07 | Date et heure (BCD) de l'accès NFC précédent, à l'heure du compteur | `20260114 2349` |
| 0x08 | Inconnu | |
| 0x09–0x0A | Probablement la version du logiciel | |
| 0x0B | Compteur d'accès NFC (petit-boutiste) ; n'avance pas toujours lors de lectures rapprochées | `05000000` = 5 |
| 0x0C–0x0D | Date (BCD) de l'index, puis 0 | `20260115` |
| 0x0E | **Index en litres** (petit-boutiste) | `40e20100` = 123 456 L |

Le programme lit les pages 0x0B à 0x0E en une seule commande.

## Un seul index par jour

L'index est figé une fois par jour, au minuit du compteur. Tirer de l'eau ne le change pas : lire plus souvent
n'apporte rien, et ce montage **ne peut pas détecter une fuite en direct**.

La date de l'index est celle du jour qui commence au compteur : daté du 15, il clôt la journée du 14.

## Trouver l'heure de bascule de votre compteur

L'horloge du compteur d'origine avance d'environ 3 h 24 sur l'heure d'hiver : son minuit tombe vers 20 h 36, sans doute
21 h 36 en été. La lecture est donc réglée à 22 h. Votre compteur peut être différent :

1. activer la maintenance (voir [Home Assistant](../homeassistant/README.md)) ;
2. appuyer sur **Relire le compteur** quelques fois dans la soirée, et noter quand **Jour relevé** passe au jour en cours ;
3. régler `heure_lecture` dans [compteur-eau.yaml](../esphome/compteur-eau.yaml) à l'heure ronde suivante, avec une marge d'une
   heure si le compteur ne suit pas l'heure d'été.

Limiter ces lectures : chacune peut compter comme un accès NFC, et l'effet d'un grand nombre d'accès est inconnu.

**Limite :** le programme considère le relevé du soir comme fait quand la puce porte déjà la date du *lendemain*. Il est donc
prévu pour un compteur qui bascule **avant minuit**. Avec une horloge à l'heure ou en retard, l'index est quand même lu et
envoyé, mais la carte refait trois essais inutiles à 30 min d'intervalle chaque jour. Dans ce cas, adapter
`veille_prochaine_ms` dans [veille.h](../esphome/veille.h).
