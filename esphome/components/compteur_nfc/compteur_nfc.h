// SPDX-License-Identifier: GPL-3.0-only
#pragma once

#include "esphome/components/uart/uart.h"
#include "esphome/core/component.h"
#include "pn532_hsu.h"

namespace esphome::compteur_nfc {

class CompteurNFC : public Component, public uart::UARTDevice {
 public:
  void set_broche_tx(int broche) { this->broche_tx_ = broche; }
  void set_broche_alim(int broche) { this->broche_alim_ = broche; }

  void setup() override;
  void dump_config() override;
  void on_shutdown() override;
  float get_setup_priority() const override { return setup_priority::DATA; }

  // Allume la carte Grove, lit la puce, puis la coupe. Bloquant : environ 0,3 s, moins de 6 s si rien ne répond.
  // À appeler Wi-Fi éteint. Chaque appel compte comme un accès NFC dans le compteur d'eau.
  puce_eau::Resultat lire(puce_eau::Releve &releve);

 protected:
  int broche_tx_{-1};
  int broche_alim_{-1};
};

}  // namespace esphome::compteur_nfc
