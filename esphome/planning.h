// SPDX-License-Identifier: GPL-3.0-only
// Calcul de la durée de veille (inclus par compteur-eau.yaml). Sans dépendance à ESPHome :
// testé sur le PC par tests/test_lecture.cpp.
#pragma once

#include <cstdint>

// Numéro du jour depuis le 1.1.1970 (calendrier grégorien)
inline int32_t planning_jour(int annee, int mois, int jour) {
  annee -= mois <= 2;
  const int32_t ere = annee / 400;
  const int32_t an = annee - ere * 400;
  const int32_t quantieme = (153 * (mois + (mois > 2 ? -3 : 9)) + 2) / 5 + jour - 1;
  return ere * 146097 + an * 365 + an / 4 - an / 100 + quantieme - 719468;
}

constexpr uint32_t PLANNING_REESSAI = 30 * 60;

// Durée de veille en secondes.
// - heure_valide, secondes : heure locale (secondes depuis minuit) ;
// - fait : l'index de ce soir est lu et envoyé à Home Assistant ;
// - essais : tentatives déjà faites ce soir sans succès.
inline uint32_t planning_veille(bool heure_valide, int32_t secondes, int32_t heure_lecture, bool fait,
                                uint32_t essais) {
  constexpr uint32_t SANS_HEURE = 6 * 3600;
  constexpr int32_t JOUR = 86400;
  if (!fait && essais > 0 && essais <= 3 && (!heure_valide || secondes >= heure_lecture))
    return PLANNING_REESSAI;
  if (!heure_valide)
    return SANS_HEURE;
  int32_t reste = heure_lecture - secondes;
  // Lecture déjà faite (réveil en avance) ou heure passée : demain
  if (fait || reste <= 0)
    reste += JOUR;
  if (reste > JOUR + JOUR / 2)
    reste -= JOUR;
  return reste < 60 ? 60 : reste;
}

// Date AAAA-MM-JJ d'un numéro de jour (inverse de planning_jour)
inline void planning_date(int32_t jour, int &annee, int &mois, int &quantieme) {
  jour += 719468;
  const int32_t ere = jour / 146097;
  const int32_t j = jour - ere * 146097;
  const int32_t an = (j - j / 1460 + j / 36524 - j / 146096) / 365;
  const int32_t reste = j - (365 * an + an / 4 - an / 100);
  const int32_t m = (5 * reste + 2) / 153;
  quantieme = reste - (153 * m + 2) / 5 + 1;
  mois = m < 10 ? m + 3 : m - 9;
  annee = an + ere * 400 + (mois <= 2);
}
