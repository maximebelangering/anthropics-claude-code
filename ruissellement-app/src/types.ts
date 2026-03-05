export interface ProjetData {
  numero: string;
  description: string;
  client: string;
  stationIDF: string;
}

export interface BassinVersant {
  id: number;
  superficie: number;
  toiture: number;
  pavage: number;
  gravier: number;
  boise: number;
  pelouse: number;
}

export interface ResultatsBassin {
  superficieTotal: number;
  cEquiv2_10: number;
  cEquiv100: number;
  nEquiv: number;
}

// Coefficients de ruissellement C (TABLEAU 3.4)
// Valeurs par défaut utilisées dans le formulaire
export const C_2_10 = {
  toiture: 0.95,
  pavage: 0.90,
  gravier: 0.75,
  boise: 0.10,
  pelouse: 0.15,
} as const;

export const C_100 = {
  toiture: 0.95,
  pavage: 0.95,
  gravier: 0.95,
  boise: 0.17,
  pelouse: 0.25,
} as const;

export const N_COEFF = {
  toiture: 0.02,
  pavage: 0.015,
  gravier: 0.05,
  boise: 0.40,
  pelouse: 0.15,
} as const;

export type TypeSurface = keyof typeof C_2_10;

// TABLEAU 3.4 complet pour référence Claude
export const TABLEAU_3_4_C = [
  { surface: "Gravier", caracteristique: "Compacté (route non pavée, accotement, etc.)", c2_10: 0.75, c100: 0.95 },
  { surface: "Gravier", caracteristique: "Non compacté", c2_10: 0.60, c100: 0.95 },
  { surface: "Pavage", caracteristique: "Asphalte, béton", c2_10: 0.90, c100: 0.95 },
  { surface: "Pavage", caracteristique: "Briques", c2_10: 0.80, c100: 0.95 },
  { surface: "Toiture conventionnelle", caracteristique: "", c2_10: 0.95, c100: 0.95 },
  { surface: "Toiture végétale", caracteristique: "Épaisseur < 100 mm", c2_10: 0.50, c100: 0.83 },
  { surface: "Toiture végétale", caracteristique: "Épaisseur de 100 à 200 mm", c2_10: 0.30, c100: 0.50 },
  { surface: "Toiture végétale", caracteristique: "Épaisseur de 201 à 500 mm", c2_10: 0.20, c100: 0.33 },
  { surface: "Toiture végétale", caracteristique: "Épaisseur ≥ 500 mm", c2_10: 0.10, c100: 0.17 },
  { surface: "Pelouse (sol sablonneux)", caracteristique: "Plat (pente < 2%)", c2_10: 0.08, c100: 0.13 },
  { surface: "Pelouse (sol sablonneux)", caracteristique: "Moyen (pente de 2 à 7%)", c2_10: 0.13, c100: 0.21 },
  { surface: "Pelouse (sol sablonneux)", caracteristique: "Abrupte (pente > 7%)", c2_10: 0.18, c100: 0.30 },
  { surface: "Pelouse (sol dense)", caracteristique: "Plat (pente < 2%)", c2_10: 0.15, c100: 0.25 },
  { surface: "Pelouse (sol dense)", caracteristique: "Moyen (pente de 2 à 7%)", c2_10: 0.20, c100: 0.33 },
  { surface: "Pelouse (sol dense)", caracteristique: "Abrupte (pente > 7%)", c2_10: 0.30, c100: 0.50 },
  { surface: "Surface boisée (sol sablonneux)", caracteristique: "Plat (pente < 2%)", c2_10: 0.05, c100: 0.13 },
  { surface: "Surface boisée (sol sablonneux)", caracteristique: "Moyen (pente de 2 à 7%)", c2_10: 0.08, c100: 0.18 },
  { surface: "Surface boisée (sol sablonneux)", caracteristique: "Abrupte (pente > 7%)", c2_10: 0.11, c100: 0.23 },
  { surface: "Surface boisée (sol loameux ou limoneux)", caracteristique: "Plat (pente < 2%)", c2_10: 0.08, c100: 0.13 },
  { surface: "Surface boisée (sol loameux ou limoneux)", caracteristique: "Moyen (pente de 2 à 7%)", c2_10: 0.11, c100: 0.18 },
  { surface: "Surface boisée (sol loameux ou limoneux)", caracteristique: "Abrupte (pente > 7%)", c2_10: 0.14, c100: 0.23 },
  { surface: "Surface boisée (sol sablo-argileux)", caracteristique: "Plat (pente < 2%)", c2_10: 0.10, c100: 0.17 },
  { surface: "Surface boisée (sol sablo-argileux)", caracteristique: "Moyen (pente de 2 à 7%)", c2_10: 0.13, c100: 0.21 },
  { surface: "Surface boisée (sol sablo-argileux)", caracteristique: "Abrupte (pente > 7%)", c2_10: 0.16, c100: 0.26 },
  { surface: "Surface boisé (sol argileux)", caracteristique: "Plat (pente < 2%)", c2_10: 0.12, c100: 0.20 },
  { surface: "Surface boisé (sol argileux)", caracteristique: "Moyen (pente de 2 à 7%)", c2_10: 0.16, c100: 0.26 },
  { surface: "Surface boisé (sol argileux)", caracteristique: "Abrupte (pente > 7%)", c2_10: 0.20, c100: 0.33 },
];

export const TABLEAU_3_4_N = [
  { surface: "Asphalte/béton", caracteristique: "", k: 0.010 },
  { surface: "Asphalte/béton", caracteristique: "", k: 0.015 },
  { surface: "Surface lisse imperméable", caracteristique: "", k: 0.020 },
  { surface: "Gravier", caracteristique: "Compacté", k: 0.03 },
  { surface: "Gravier", caracteristique: "Lâche", k: 0.05 },
  { surface: "Sol nu, compacté, Ø débris, Ø pierre", caracteristique: "", k: 0.10 },
  { surface: "Végétation courte et clairsemée", caracteristique: "", k: 0.05 },
  { surface: "Sol cultivé", caracteristique: "Surface de résidus ≤ 20%", k: 0.06 },
  { surface: "Sol cultivé", caracteristique: "Surface de résidus > 20%", k: 0.17 },
  { surface: "Gazon", caracteristique: "Gazon court", k: 0.15 },
  { surface: "Gazon", caracteristique: "Gazon dense", k: 0.24 },
  { surface: "Gazon", caracteristique: "Gazon très dense", k: 0.41 },
  { surface: "Prairie naturelle", caracteristique: "", k: 0.13 },
  { surface: "Pâturage", caracteristique: "", k: 0.40 },
  { surface: "Forêt", caracteristique: "Sous-bois clairsemé", k: 0.40 },
  { surface: "Forêt", caracteristique: "Sous-bois dense", k: 0.80 },
];
