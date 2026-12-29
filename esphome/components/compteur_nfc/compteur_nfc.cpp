// SPDX-License-Identifier: GPL-3.0-only
#include "compteur_nfc.h"

#include "driver/gpio.h"
#include "esphome/core/application.h"
#include "esphome/core/hal.h"
#include "esphome/core/log.h"

namespace esphome::compteur_nfc {

static const char *const TAG = "compteur_nfc";

namespace {
struct PortUART {
  uart::UARTDevice &uart;
  void ecrire(const uint8_t *donnees, size_t n) {
    this->uart.write_array(donnees, n);
    this->uart.flush();
  }
  int lire() {
    uint8_t c;
    return this->uart.available() > 0 && this->uart.read_byte(&c) ? c : -1;
  }
  uint32_t maintenant() { return millis(); }
  void attendre() {
    App.feed_wdt();
    delay(1);
  }
};
}  // namespace

// Temps laissé au PN532 pour démarrer une fois alimenté
static constexpr uint32_t DEMARRAGE_MS = 100;

void CompteurNFC::setup() {
  // Carte Grove coupée hors lecture : allumée, elle consomme environ 35 mA même quand le PN532 est en veille
  const auto alim = static_cast<gpio_num_t>(this->broche_alim_);
  gpio_reset_pin(alim);
  gpio_set_level(alim, 0);
  gpio_set_direction(alim, GPIO_MODE_OUTPUT);
  // Libère la broche figée pendant la veille profonde (voir on_shutdown)
  gpio_hold_dis(static_cast<gpio_num_t>(this->broche_tx_));
}

void CompteurNFC::dump_config() {
  ESP_LOGCONFIG(TAG, "Compteur d'eau NFC (PN532 en UART), TX GPIO%d, alimentation GPIO%d", this->broche_tx_,
                this->broche_alim_);
}

puce_eau::Resultat CompteurNFC::lire(puce_eau::Releve &releve) {
  PortUART port{*this};
  const uint32_t debut = millis();
  const auto alim = static_cast<gpio_num_t>(this->broche_alim_);
  gpio_set_level(alim, 1);
  delay(DEMARRAGE_MS);
  const auto resultat = puce_eau::PN532<PortUART>(port).lire(releve);
  gpio_set_level(alim, 0);
  if (resultat == puce_eau::Resultat::OK) {
    ESP_LOGI(TAG, "Index %u L, date %04u-%02u-%02u, accès %u (%u ms)", (unsigned) releve.litres, releve.annee,
             releve.mois, releve.jour, (unsigned) releve.acces, (unsigned) (millis() - debut));
  } else {
    ESP_LOGW(TAG, "%s (%u ms)", puce_eau::texte_resultat(resultat), (unsigned) (millis() - debut));
  }
  return resultat;
}

void CompteurNFC::on_shutdown() {
  // Fige la ligne TX au niveau haut. Le transistor coupe la masse de la carte Grove, qui remonte alors vers
  // 3,3 V : une ligne à 0 V lui servirait de masse et la réalimenterait. La base est tenue à 0 V par sa résistance.
  // À faire ici et pas dans on_powerdown() : l'UART est arrêté entre les deux et sa broche mise en l'air.
  // Les composants s'arrêtent dans l'ordre inverse du démarrage, donc celui-ci (DATA) avant l'UART (BUS).
  const auto broche = static_cast<gpio_num_t>(this->broche_tx_);
  gpio_hold_en(broche);
#ifndef SOC_GPIO_SUPPORT_HOLD_SINGLE_IO_IN_DSLP
  gpio_deep_sleep_hold_en();
#endif
}

}  // namespace esphome::compteur_nfc
