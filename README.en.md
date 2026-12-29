# Reading an aquastream water meter over NFC with ESPHome

[Français](README.md) · **English**

Reads the index of a water meter fitted with an INTEGRA Metering *aquastream wireless M-Bus* module once a day, through its
NFC chip, and sends it to Home Assistant. The reader is battery powered and sits in a 3D-printed case that clips onto the
meter without modifying it.

The detailed guides, code comments and entity names are in French; this page covers the essentials in English.

![ESP case under a shelf, and exploded view](boitier/assemblage.png)

> [!WARNING]
> - **Tested on a single meter.** Yours may differ: do the [preliminary check](#1-check-your-meter) before buying anything.
> - The meter usually belongs to the **water utility**. Leave the seals alone, and ask for permission if in doubt.
> - The **18650 lithium cell** used here has no protection circuit: mistakes can cause a fire.
> - Personal project, **no warranty of any kind**. Read the [full disclaimer](#disclaimer).

## What it does and does not do

- One index **per day**, to the litre: that is all the chip exposes in clear.
- Daily, weekly, monthly and yearly consumption in Home Assistant, with a low-battery alert.
- **No** live consumption and no immediate leak detection.
- **Read only**: nothing is written to the chip, no protection is bypassed, and the wM-Bus radio is not used.

## Hardware

| Qty | Item | Note |
|---|---|---|
| 1 | LILYGO **T-Energy S3** (ESP32-S3, 16 MB) | built-in 18650 holder and charger |
| 1 | 18650 cell, e.g. Panasonic NCR18650GA 3450 mAh | unprotected; buy from a reputable seller |
| 1 | Seeed **Grove NFC** (113020006) | PN532, separate antenna, UART |
| 1 | Qwiic → Grove cable (SparkFun PRT-15109) | extend it with the cable supplied with the Grove board |
| 1 | **PN2222A** NPN transistor | the P2N2222A has a reversed pinout |
| 1 | 470 Ω resistor | transistor base |
| 1 | 10 kΩ resistor | base to GND |
| approx. 100 g | PETG filament | |
| | Double-sided tape, heat-shrink tubing, thin wire | |

Tools: 3D printer, soldering iron, multimeter, USB-C cable. You also need Home Assistant and 2.4 GHz Wi-Fi near the meter.

## Steps

### 1. Check your meter

The meter head must carry an NFC logo, and an NFC reader app on a phone must report an **NTAG I2C Plus 2k** chip. If the app can
read memory, page 0x0E should hold the index in litres (little-endian). Pages 0x0C–0x0D hold its date in BCD.
Details: [docs/puce-nfc.md](docs/puce-nfc.md) (French).

### 2. Print the case

PETG, 0.2 mm layers, 3 perimeters, 20 % infill, no supports. Files are in [boitier/stl/](boitier/stl/):

| File | Part | Orientation |
|---|---|---|
| `capot-nfc-gabarit.stl` | fit gauge: **print this first** and try it on the meter | upside down (180° around X) |
| `capot-nfc-capot.stl` | NFC cover, clips onto the meter head | upside down (180° around X) |
| `capot-nfc-trappe.stl` | hatch carrying the antenna and the Grove board | as is |
| `boitier-esp-boitier.stl`, `boitier-esp-couvercle.stl` | ESP case and lid | as is |
| `pinces-etagere.stl` | two clips for an 18 mm shelf | as is |

Assembly and CAD sources: [docs/impression-3d.md](docs/impression-3d.md) (French).

### 3. Wire it

The T-Energy "Qwiic" connector is actually wired to UART0, which suits the Grove NFC board.

| T-Energy S3 | Grove NFC |
|---|---|
| RXD (GPIO 44) | TX |
| TXD (GPIO 43) | RX |
| 3V3 | VCC |
| GND, **through the transistor** | GND |

The PN2222A switches the Grove board's ground off between readings: emitter to the T-Energy GND, collector to the Grove GND, base to
**GPIO 2** through 470 Ω and to GND through 10 kΩ. **The transistor is not optional**: even with the PN532 asleep, the Grove
board keeps drawing current (36 mA idle [reported by a user](https://forum.seeedstudio.com/t/grove-nfc-low-power-mode/251091)) and
drains the cell within days. With the transistor, no voltage drop was measurable over 24 h. While asleep, TX must stay **high**, otherwise it would power
the board through its ground; the firmware takes care of it.

Remove the cell and unplug USB before soldering. Diagram: [docs/cablage.md](docs/cablage.md) (French).

### 4. Flash the ESP32

```bash
git clone https://github.com/get-code-ch/esphome-aquastream-nfc.git
cd esphome-aquastream-nfc/esphome
uv tool install --python 3.13 esphome     # or: pip install esphome, in a virtual environment
cp secrets.yaml.example secrets.yaml      # then fill it in; generate the API key with: openssl rand -base64 32
esphome run compteur-eau.yaml --device /dev/ttyACM0
```

ESPHome 2026.12.0 or later is required (tested with 2026.12.1). A sleeping board does not show up over USB: press **RST** just before running
the command. Set `heure_lecture` (reading hour) and `timezone` in `compteur-eau.yaml`. If your PC or Home Assistant is on another
subnet, enable the `manual_ip` block (example for `192.168.1.0/24`).

### 5. Install in Home Assistant

1. Copy [homeassistant/packages/compteur_eau.yaml](homeassistant/packages/compteur_eau.yaml) to `config/packages/`, set your own `notify`
   action, enable packages (`homeassistant: packages: !include_dir_named packages`) and restart.
2. Turn on `input_boolean.compteur_d_eau_maintenance`, which keeps the board awake.
3. Open the *ESPHome* integration dialog (host `compteur-eau.local` or the fixed address, port 6053), press **RST**, wait about ten
   seconds, submit, then enter the API key. The board only waits 40 s for Home Assistant: press RST again if needed.
4. Press **Relire le compteur** ("read the meter again"), compare the index with the dial, then turn maintenance off.
5. Check that the entity IDs match `sensor.compteur_d_eau_*` (a room prefix may be added), create an empty dashboard and paste
   [homeassistant/dashboards/eau.yaml](homeassistant/dashboards/eau.yaml) into its raw configuration editor.
6. Optionally add `sensor.compteur_d_eau_index` as a water source in the Energy dashboard.

### 6. Set the reading time

The meter freezes its index once a day, at midnight on its own clock. The original meter runs about 3 h 24 min fast, so this happens around
20:36 in winter, hence the reading at 22:00. The firmware is designed for a meter that rolls over **before** local midnight; otherwise the
index is still read and sent, but the board makes three pointless retries every day.

## Status

In service on one meter since late December 2026. Battery life over several months and behaviour across the daylight saving change are not known yet.

## Disclaimer

- This is a personal, **independent** project, neither affiliated with nor endorsed by INTEGRA Metering, LILYGO, Seeed, ESPHome or Home
  Assistant. Trademarks belong to their owners.
- Hardware, software and drawings are provided **"as is", without warranty of any kind**. You use them at your own risk; the author is not
  liable for damage to the meter, property, people or data.
- The meter is an official measuring instrument, usually owned by the utility. Do not open it, touch its seals or cover its dial or markings.
  Complying with local rules and with your contract is up to you.
- Readings are **indicative**. Only the utility's own reading counts for billing.
- Use this only on **your own** connection: someone else's index is personal data.
- **Lithium cell**: respect the polarity (reversing it can destroy the board); never short-circuit, puncture or charge it unattended. Keep the case away
  from splashing water: it is **not waterproof**. The 3.1 V software cut-off does not replace a protection circuit.

## Built with AI

The code, 3D models and documentation were largely written by **Claude** (Anthropic), using Claude Code, under the author's direction. The
author chose the hardware, took the measurements, printed, soldered and tested the build on their own meter. Review the code and drawings before using them,
as with any project found online.

## License

Same split as ESPHome, see [LICENSE](LICENSE): C++ files (`.cpp`, `.h`) under **GPLv3**, everything else (YAML, Python,
documentation, 3D models) under **MIT**. A compiled firmware contains ESPHome's GPLv3 code, so distributing one means complying with the GPLv3.
