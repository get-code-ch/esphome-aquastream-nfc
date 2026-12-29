// SPDX-License-Identifier: GPL-3.0-only
// Essais sur le PC, sans matériel :
//   g++ -std=c++17 -Wall -Wextra -o /tmp/test_lecture tests/test_lecture.cpp && /tmp/test_lecture
#include <cstdio>
#include <deque>
#include <vector>

#include "../components/compteur_nfc/pn532_hsu.h"
#include "../planning.h"

using namespace puce_eau;
using Octets = std::vector<uint8_t>;

static int echecs = 0;
#define VERIFIE(c) \
  do { \
    if (!(c)) { printf("ECHEC ligne %d : %s\n", __LINE__, #c); echecs++; } \
  } while (0)

// Pages 0B à 0E (valeurs fictives) : 5 accès, 15.1.2026, 123 456 L
static const Octets PAGES = {0x05, 0, 0, 0, 0x20, 0x26, 0x01, 0x15, 0, 0, 0, 0, 0x40, 0xe2, 0x01, 0};

struct FauxPN532 {
  std::deque<uint8_t> tampon;
  std::vector<Octets> commandes;
  Octets pages = PAGES;
  bool muet = false, puce = true, refus = false, parasites = false, corrompu = false;
  int selections_manquees = 0;
  uint32_t t = 0;

  void trame(Octets d) {
    uint8_t s = 0;
    for (auto c : d) s += c;
    for (int c : {0x00, 0x00, 0xFF, (int) d.size(), -(int) d.size()}) tampon.push_back(c);
    for (auto c : d) tampon.push_back(c);
    tampon.push_back(corrompu ? ~-s : -s);
    tampon.push_back(0);
  }
  void ecrire(const uint8_t *p, size_t n) {
    if (muet || p[0] == 0x55) return;
    // Trame bien formée : longueur et sommes de contrôle
    VERIFIE(n >= 9 && p[2] == 0xFF && p[5] == 0xD4 && (uint8_t) (p[3] + p[4]) == 0 && n == p[3] + 7u);
    uint8_t s = 0;
    for (size_t i = 5; i < n - 1; i++) s += p[i];
    VERIFIE(s == 0);
    Octets c(p + 6, p + n - 2);
    commandes.push_back(c);
    if (parasites) for (int x : {0x55, 0xFF, 0x00, 0x13}) tampon.push_back(x);
    for (int x : {0x00, 0x00, 0xFF, 0x00, 0xFF, 0x00}) tampon.push_back(x);
    Octets r = {0xD5, (uint8_t) (c[0] + 1)};
    if (c[0] == 0x4A) {
      if (!puce || selections_manquees-- > 0) r.push_back(0);
      else for (int x : {1, 1, 0, 0x44, 0, 7, 4, 0x11, 0x22, 0x33, 0x44, 0x55, 0x66}) r.push_back(x);
    } else if (c[0] == 0x40) {
      r.push_back(refus ? 0x13 : 0);
      if (!refus) r.insert(r.end(), pages.begin(), pages.end());
    } else if (c[0] == 0x16 || c[0] == 0x52) r.push_back(0);
    trame(r);
  }
  int lire() {
    if (tampon.empty()) return -1;
    int c = tampon.front();
    tampon.pop_front();
    return c;
  }
  uint32_t maintenant() { return t; }
  void attendre() { t++; }
};

static Resultat essai(FauxPN532 &f, Releve &r) { return PN532<FauxPN532>(f).lire(r); }

int main() {
  Releve r{};
  {
    FauxPN532 f;
    VERIFIE(essai(f, r) == Resultat::OK);
    VERIFIE(r.litres == 123456 && r.acces == 5 && r.annee == 2026 && r.mois == 1 && r.jour == 15);
    // Rien d'autre que READ n'est envoyé à la puce, et le PN532 finit en veille
    for (auto &c : f.commandes)
      if (c[0] == 0x40) VERIFIE(c == (Octets{0x40, 0x01, 0x30, 0x0B}));
      else VERIFIE(c[0] == 0x14 || c[0] == 0x32 || c[0] == 0x4A || c[0] == 0x52 || c[0] == 0x16);
    VERIFIE(f.commandes.back() == (Octets{0x16, 0x10}));
  }
  { FauxPN532 f; f.parasites = true; f.selections_manquees = 2; VERIFIE(essai(f, r) == Resultat::OK && r.litres == 123456); }
  { FauxPN532 f; f.muet = true; VERIFIE(essai(f, r) == Resultat::LECTEUR_MUET && f.t < 2000); }
  { FauxPN532 f; f.corrompu = true; VERIFIE(essai(f, r) == Resultat::LECTEUR_MUET); }
  { FauxPN532 f; f.puce = false; VERIFIE(essai(f, r) == Resultat::PUCE_ABSENTE && f.commandes.back()[0] == 0x16); }
  { FauxPN532 f; f.refus = true; VERIFIE(essai(f, r) == Resultat::LECTURE_REFUSEE); }
  for (auto m : {std::pair<int, int>{6, 0x13}, {7, 0x1A}, {4, 0x00}, {15, 0xFF}}) {
    FauxPN532 f;
    f.pages[m.first] = m.second;
    VERIFIE(essai(f, r) == Resultat::DONNEES_INVALIDES);
  }

  // Dates
  VERIFIE(planning_jour(1970, 1, 1) == 0 && planning_jour(2026, 1, 15) == 20468);
  for (int32_t j = 0, pa = 0, pm = 0, pj = 0; j < 60000; j++) {
    int a, m, d;
    planning_date(j, a, m, d);
    VERIFIE(planning_jour(a, m, d) == j && (a != pa || m != pm || d == pj + 1));
    pa = a, pm = m, pj = d;
  }

  // Planning (lecture à 22 h)
  const int32_t H = 3600, L = 22 * H;
  VERIFIE(planning_veille(true, L + 60, L, true, 0) == 86400 - 60);      // lu à 22 h 01 : demain 22 h
  VERIFIE(planning_veille(true, L - 300, L, true, 0) == 86400 + 300);    // réveil en avance, déjà lu : demain
  VERIFIE(planning_veille(true, 10 * H, L, false, 1) == 12 * 3600);      // mise en route à 10 h : ce soir
  VERIFIE(planning_veille(true, L + 60, L, false, 1) == 1800);           // échec : 30 min
  VERIFIE(planning_veille(true, L + 5400, L, false, 4) == 86400 - 5400); // trois nouveaux essais : demain
  VERIFIE(planning_veille(false, 0, L, false, 1) == 1800);
  VERIFIE(planning_veille(false, 0, L, false, 4) == 6 * 3600);
  VERIFIE(planning_veille(true, L - 5, L, false, 1) == 60);

  puts(echecs ? "ECHEC" : "Tous les essais passent");
  return echecs != 0;
}
