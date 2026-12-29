// SPDX-License-Identifier: GPL-3.0-only
// Outils du cycle de veille profonde (inclus par compteur-eau.yaml, esphome: includes).
#pragma once

#include <cstdint>
#include <string>

#include "esp_attr.h"
#include "esp_sleep.h"
#include "esp_system.h"
#include "planning.h"

// Mémoire RTC : conservée pendant la veille profonde, remise à zéro à la mise sous tension
// (et après une coupure de la pile). Les compteurs repartent donc de 0 après chaque coupure.
RTC_DATA_ATTR static uint32_t veille_reveils = 0;
RTC_DATA_ATTR static uint32_t veille_echecs_wifi = 0;
RTC_DATA_ATTR static uint32_t veille_echecs_ha = 0;
RTC_DATA_ATTR static uint32_t veille_duree_eveil_ms = 0;

// Dernier index lu : renvoyé à Home Assistant si une lecture échoue, et gardé si le Wi-Fi manque
RTC_DATA_ATTR static uint32_t releve_litres = 0;
RTC_DATA_ATTR static uint32_t releve_acces = 0;
RTC_DATA_ATTR static int32_t releve_jour = 0;     // date donnée par la puce (numéro de jour)
RTC_DATA_ATTR static bool releve_a_envoyer = false;  // lu, pas encore reçu par Home Assistant
RTC_DATA_ATTR static uint32_t releve_epoch = 0;  // heure de la dernière lecture réussie (UTC)
// La lecture précède la mise à l'heure : son heure est calculée ensuite, à partir de millis()
static uint32_t releve_lu_ms = 0;
static bool releve_heure_due = false;
RTC_DATA_ATTR static uint32_t veille_essais = 0;  // tentatives sans succès ce soir

// Durée de la prochaine veille, en ms. aujourdhui : numéro du jour ; secondes : depuis minuit.
// La puce date l'index du lendemain dès sa bascule du soir : c'est la preuve que l'index est celui de ce soir.
inline uint32_t veille_prochaine_ms(bool heure_valide, int32_t aujourdhui, int32_t secondes, int32_t heure_lecture) {
  const bool fait = heure_valide && !releve_a_envoyer && releve_jour > aujourdhui;
  veille_essais = fait ? 0 : veille_essais + 1;
  const uint32_t duree = planning_veille(heure_valide, secondes, heure_lecture, fait, veille_essais);
  if (duree != PLANNING_REESSAI)
    veille_essais = 0;
  return duree * 1000UL;
}

// Pourquoi la carte vient de démarrer
inline std::string veille_cause_reveil() {
  if (esp_sleep_get_wakeup_causes() & (1UL << ESP_SLEEP_WAKEUP_TIMER))
    return "Fin de veille";
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON:
      return "Mise sous tension";
    case ESP_RST_SW:
      return "Redémarrage logiciel";
    case ESP_RST_USB:
      return "Réinitialisation USB";
    case ESP_RST_EXT:
      return "Bouton RST";
    case ESP_RST_BROWNOUT:
      return "Tension trop basse";
    case ESP_RST_PANIC:
      return "Plantage";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT:
      return "Chien de garde";
    case ESP_RST_DEEPSLEEP:
      return "Fin de veille";
    default:
      return "Autre";
  }
}
