import type { BassinVersant, ResultatsBassin } from './types';
import { C_2_10, C_100, N_COEFF } from './types';

export function calculerBassin(bassin: BassinVersant): ResultatsBassin {
  const superficieTotal =
    bassin.toiture + bassin.pavage + bassin.gravier + bassin.boise + bassin.pelouse;

  if (superficieTotal === 0) {
    return { superficieTotal: 0, cEquiv2_10: 0, cEquiv100: 0, nEquiv: 0 };
  }

  const cEquiv2_10 =
    (C_2_10.toiture * bassin.toiture +
      C_2_10.pavage * bassin.pavage +
      C_2_10.gravier * bassin.gravier +
      C_2_10.boise * bassin.boise +
      C_2_10.pelouse * bassin.pelouse) /
    superficieTotal;

  const cEquiv100 =
    (C_100.toiture * bassin.toiture +
      C_100.pavage * bassin.pavage +
      C_100.gravier * bassin.gravier +
      C_100.boise * bassin.boise +
      C_100.pelouse * bassin.pelouse) /
    superficieTotal;

  // N équivalent (Manning): moyenne pondérée
  const nEquiv =
    (N_COEFF.toiture * bassin.toiture +
      N_COEFF.pavage * bassin.pavage +
      N_COEFF.gravier * bassin.gravier +
      N_COEFF.boise * bassin.boise +
      N_COEFF.pelouse * bassin.pelouse) /
    superficieTotal;

  return {
    superficieTotal,
    cEquiv2_10: Math.round(cEquiv2_10 * 1000) / 1000,
    cEquiv100: Math.round(cEquiv100 * 1000) / 1000,
    nEquiv: Math.round(nEquiv * 1000) / 1000,
  };
}

export function calculerTotaux(bassins: BassinVersant[]): ResultatsBassin {
  const superficieTotal = bassins.reduce((sum, b) => {
    const r = calculerBassin(b);
    return sum + r.superficieTotal;
  }, 0);

  if (superficieTotal === 0) {
    return { superficieTotal: 0, cEquiv2_10: 0, cEquiv100: 0, nEquiv: 0 };
  }

  let cWeight2_10 = 0;
  let cWeight100 = 0;
  let nWeight = 0;

  for (const b of bassins) {
    const r = calculerBassin(b);
    cWeight2_10 += r.cEquiv2_10 * r.superficieTotal;
    cWeight100 += r.cEquiv100 * r.superficieTotal;
    nWeight += r.nEquiv * r.superficieTotal;
  }

  return {
    superficieTotal,
    cEquiv2_10: Math.round((cWeight2_10 / superficieTotal) * 1000) / 1000,
    cEquiv100: Math.round((cWeight100 / superficieTotal) * 1000) / 1000,
    nEquiv: Math.round((nWeight / superficieTotal) * 1000) / 1000,
  };
}
