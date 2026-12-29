# SPDX-License-Identifier: MIT
"""Lecture de l'index du compteur d'eau par un PN532 relié en UART (Grove NFC, mode par défaut)."""

import esphome.codegen as cg
from esphome.components import uart
import esphome.config_validation as cv
from esphome.const import CONF_ID

DEPENDENCIES = ["uart"]

CONF_BROCHE_TX = "broche_tx"
CONF_BROCHE_ALIM = "broche_alim"

compteur_nfc_ns = cg.esphome_ns.namespace("compteur_nfc")
CompteurNFC = compteur_nfc_ns.class_("CompteurNFC", cg.Component, uart.UARTDevice)

CONFIG_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(CompteurNFC),
            # Broche TX de l'UART, maintenue au repos pendant la veille profonde
            cv.Required(CONF_BROCHE_TX): cv.int_range(min=0, max=48),
            # Base du transistor NPN qui relie la masse de la carte Grove (1 = allumée)
            cv.Required(CONF_BROCHE_ALIM): cv.int_range(min=0, max=48),
        }
    )
    .extend(cv.COMPONENT_SCHEMA)
    .extend(uart.UART_DEVICE_SCHEMA)
)

FINAL_VALIDATE_SCHEMA = uart.final_validate_device_schema(
    "compteur_nfc", baud_rate=115200, require_tx=True, require_rx=True
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await uart.register_uart_device(var, config)
    cg.add(var.set_broche_tx(config[CONF_BROCHE_TX]))
    cg.add(var.set_broche_alim(config[CONF_BROCHE_ALIM]))
