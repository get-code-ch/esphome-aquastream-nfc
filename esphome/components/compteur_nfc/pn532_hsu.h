// SPDX-License-Identifier: GPL-3.0-only
// Dialogue avec un PN532 en UART (HSU) et décodage de la puce du compteur d'eau.
// Sans dépendance à ESPHome : testé sur le PC par tests/test_lecture.cpp.
//
// Lecture seule : les seules commandes envoyées à la puce sont sa sélection et READ (0x30).
//
// Puce (NTAG I2C Plus 2k), pages de 4 octets :
//   0x0B  nombre d'accès NFC (petit-boutiste)
//   0x0C  date de l'index en BCD, AAAAMMJJ
//   0x0D  0 (sans doute l'heure, 00:00)
//   0x0E  index en litres (petit-boutiste)
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>

namespace puce_eau {

struct Releve {
  uint32_t litres;
  uint32_t acces;
  uint16_t annee;
  uint8_t mois;
  uint8_t jour;
};

enum class Resultat : uint8_t { OK, LECTEUR_MUET, PUCE_ABSENTE, LECTURE_REFUSEE, DONNEES_INVALIDES };

inline const char *texte_resultat(Resultat r) {
  switch (r) {
    case Resultat::OK:
      return "OK";
    case Resultat::LECTEUR_MUET:
      return "Lecteur NFC muet";
    case Resultat::PUCE_ABSENTE:
      return "Puce du compteur introuvable";
    case Resultat::LECTURE_REFUSEE:
      return "Lecture refusée";
    default:
      return "Données invalides";
  }
}

inline int bcd(uint8_t v) { return (v >> 4) > 9 || (v & 0x0F) > 9 ? -1 : (v >> 4) * 10 + (v & 0x0F); }

inline uint32_t petit_boutiste(const uint8_t *p) {
  return p[0] | (uint32_t) p[1] << 8 | (uint32_t) p[2] << 16 | (uint32_t) p[3] << 24;
}

// Pages 0x0B à 0x0E (16 octets, une seule commande READ : date et index vont donc ensemble)
inline bool decoder(const uint8_t *p, Releve &r) {
  const int siecle = bcd(p[4]), an = bcd(p[5]), mois = bcd(p[6]), jour = bcd(p[7]);
  if (siecle != 20 || an < 0 || mois < 1 || mois > 12 || jour < 1 || jour > 31)
    return false;
  const uint32_t litres = petit_boutiste(p + 12);
  // Le cadran va jusqu'à 99 999 m³
  if (litres == 0 || litres >= 100000000UL)
    return false;
  r = {litres, petit_boutiste(p), (uint16_t) (2000 + an), (uint8_t) mois, (uint8_t) jour};
  return true;
}

// Port : void ecrire(const uint8_t *, size_t) ; int lire() (-1 si rien) ; uint32_t maintenant() en ms ;
//        void attendre() (cède la main environ 1 ms)
template<typename Port> class PN532 {
 public:
  explicit PN532(Port &port) : port_(port) {}

  Resultat lire(Releve &releve) {
    uint8_t rep[TAILLE_MAX];
    if (!this->reveiller_(rep))
      return Resultat::LECTEUR_MUET;
    // Recherche de la puce limitée à 3 essais par commande : le PN532 répond au lieu d'attendre sans fin
    const uint8_t essais[] = {0x32, 0x05, 0xFF, 0x01, 0x02};
    this->commande_(essais, sizeof(essais), rep, 200);

    Resultat resultat = Resultat::PUCE_ABSENTE;
    for (int i = 0; i < 5 && resultat != Resultat::OK; i++) {
      const uint8_t selection[] = {0x4A, 0x01, 0x00};  // une puce ISO 14443A
      int n = this->commande_(selection, sizeof(selection), rep, 500);
      if (n < 3 || rep[2] != 1)
        continue;
      const uint8_t read[] = {0x40, 0x01, 0x30, 0x0B};
      n = this->commande_(read, sizeof(read), rep, 500);
      if (n != 19 || rep[2] != 0) {
        resultat = Resultat::LECTURE_REFUSEE;
        continue;
      }
      resultat = decoder(rep + 3, releve) ? Resultat::OK : Resultat::DONNEES_INVALIDES;
    }
    this->endormir_(rep);
    return resultat;
  }

 protected:
  static constexpr size_t TAILLE_MAX = 64;

  bool reveiller_(uint8_t *rep) {
    // En veille, le PN532 se réveille sur les fronts du préambule long, puis attend SAMConfiguration
    static const uint8_t REVEIL[16] = {0x55, 0x55};
    const uint8_t sam[] = {0x14, 0x01};
    for (int i = 0; i < 4; i++) {
      this->port_.ecrire(REVEIL, sizeof(REVEIL));
      if (this->commande_(sam, sizeof(sam), rep, 300) >= 2)
        return true;
    }
    return false;
  }

  void endormir_(uint8_t *rep) {
    const uint8_t liberer[] = {0x52, 0x00};
    this->commande_(liberer, sizeof(liberer), rep, 200);
    const uint8_t veille[] = {0x16, 0x10};  // PowerDown, réveil par l'UART
    this->commande_(veille, sizeof(veille), rep, 200);
  }

  // Envoie une commande ; copie D5, code + 1, données dans rep. Retourne la longueur, -1 en cas d'échec.
  int commande_(const uint8_t *cmd, size_t n, uint8_t *rep, uint32_t delai) {
    while (this->port_.lire() >= 0) {
    }
    uint8_t trame[16] = {0x00, 0x00, 0xFF, (uint8_t) (n + 1), (uint8_t) -(n + 1), 0xD4};
    uint8_t somme = 0xD4;
    for (size_t i = 0; i < n; i++) {
      trame[6 + i] = cmd[i];
      somme += cmd[i];
    }
    trame[6 + n] = -somme;
    trame[7 + n] = 0x00;
    this->port_.ecrire(trame, n + 8);

    const uint32_t debut = this->port_.maintenant();
    // Acquittement (00 FF 00 FF), puis trame de réponse
    bool acquitte = false;
    while (true) {
      int lg = this->trame_(rep, debut, delai);
      if (lg < 0)
        return -1;
      if (lg == 0) {
        acquitte = true;
        continue;
      }
      if (acquitte && lg >= 2 && rep[0] == 0xD5 && rep[1] == (uint8_t) (cmd[0] + 1))
        return lg;
    }
  }

  // Lit une trame : 0 pour un acquittement, sa longueur sinon, -1 si délai dépassé
  int trame_(uint8_t *rep, uint32_t debut, uint32_t delai) {
    int a, b = -1;
    while (true) {
      // Début de trame : 00 FF
      do {
        a = b;
        b = this->octet_(debut, delai);
        if (b < 0)
          return -1;
      } while (a != 0x00 || b != 0xFF);
      const int lg = this->octet_(debut, delai);
      const int controle = this->octet_(debut, delai);
      if (lg < 0 || controle < 0)
        return -1;
      if (lg == 0x00 && controle == 0xFF)
        return 0;
      b = -1;
      if (((lg + controle) & 0xFF) != 0 || lg == 0 || (size_t) lg > TAILLE_MAX)
        continue;
      uint8_t somme = 0;
      for (int i = 0; i < lg; i++) {
        const int c = this->octet_(debut, delai);
        if (c < 0)
          return -1;
        rep[i] = c;
        somme += c;
      }
      const int fin = this->octet_(debut, delai);
      if (fin < 0)
        return -1;
      if (((somme + fin) & 0xFF) == 0)
        return lg;
    }
  }

  int octet_(uint32_t debut, uint32_t delai) {
    while (true) {
      const int c = this->port_.lire();
      if (c >= 0)
        return c;
      if (this->port_.maintenant() - debut >= delai)
        return -1;
      this->port_.attendre();
    }
  }

  Port &port_;
};

}  // namespace puce_eau
