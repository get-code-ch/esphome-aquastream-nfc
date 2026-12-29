# Installation dans Home Assistant

## 1. Package : maintenance et alerte

[packages/compteur_eau.yaml](packages/compteur_eau.yaml) crée l'interrupteur de maintenance et une alerte chaque matin à 9 h
si la pile est faible (moins de 3,5 V) ou si le relevé de la veille manque.

1. Copier le fichier dans `config/packages/` et remplacer `notify.mobile_app_votre_telephone` par l'action de votre téléphone.
2. Activer les packages dans `configuration.yaml`, si ce n'est pas déjà fait :

   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```

3. Vérifier la configuration (*Outils de développement → YAML*), puis redémarrer Home Assistant.

Sans package : créer une entrée *Interrupteur* dont l'identifiant est exactement `input_boolean.compteur_d_eau_maintenance`.

## 2. Ajouter la carte

La carte n'attend Home Assistant que 40 s avant de se rendormir : préparer l'écran d'ajout d'abord.

1. Activer **Compteur d'eau : maintenance**.
2. Ouvrir *Paramètres → Appareils et services → Ajouter une intégration → ESPHome*. Hôte : `compteur-eau.local`, ou
   l'adresse fixe (par exemple `192.168.1.50`) ; port : `6053`.
3. Appuyer sur **RST**, attendre une dizaine de secondes, valider, puis donner la clé `api_encryption_key`.
4. Si la carte s'est rendormie avant, appuyer de nouveau sur RST et recommencer. Une fois ajoutée, elle reste éveillée tant
   que la maintenance est active.
5. Appuyer sur **Relire le compteur**, comparer **Index** au cadran, puis désactiver la maintenance.

L'index est celui de la dernière bascule : il est normal qu'il soit un peu inférieur au cadran.

## 3. Contrôler les identifiants

Les fichiers supposent des entités nommées `sensor.compteur_d_eau_*`. Selon la version de Home Assistant et la pièce
attribuée à l'appareil, un préfixe peut s'ajouter (par exemple `sensor.cave_compteur_d_eau_index`). Contrôler dans *Outils de
développement → États*, puis renommer les entités ou adapter les deux fichiers.

| Entité | Contenu |
|---|---|
| `sensor.compteur_d_eau_index` | index en m³ |
| `sensor.compteur_d_eau_jour_releve` | journée que l'index clôt |
| `sensor.compteur_d_eau_derniere_lecture` | heure de la dernière lecture réussie |
| `sensor.compteur_d_eau_lecture_nfc` | résultat de la lecture |
| `sensor.compteur_d_eau_niveau_batterie`, `…_tension_batterie` | pile |

D'autres capteurs de diagnostic donnent le signal Wi-Fi, les délais de connexion, la cause du réveil et les échecs.

## 4. Tableau de bord

1. *Paramètres → Tableaux de bord → Ajouter un tableau de bord*, vide.
2. L'ouvrir, *Modifier*, puis *⋮ → Éditeur de configuration brute*.
3. Coller [dashboards/eau.yaml](dashboards/eau.yaml).

Les barres viennent des statistiques de l'index : la première n'apparaît qu'après deux relevés quotidiens.

## 5. Tableau de bord Énergie

*Paramètres → Tableaux de bord → Énergie → Consommation d'eau* : ajouter `sensor.compteur_d_eau_index`. Toute la consommation
d'un jour y apparaît à l'heure du relevé (22 h), car le compteur ne donne qu'un index par jour.
