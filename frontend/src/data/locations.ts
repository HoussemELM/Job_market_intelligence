import type { CityStat } from "@/types";

/**
 * Top hiring wilayas in Algeria. The top 5 (Alger, Oran, Constantine,
 * Annaba, Setif) consistently dominate Algerian tech listings.
 */
export const locationsMock: CityStat[] = [
  { wilaya: "Alger",       count: 1842, topCategory: "Software Engineering", growth: 0.21 },
  { wilaya: "Oran",        count: 612,  topCategory: "Web Development",      growth: 0.17 },
  { wilaya: "Constantine", count: 348,  topCategory: "Software Engineering", growth: 0.12 },
  { wilaya: "Annaba",      count: 184,  topCategory: "DevOps & Cloud",       growth: 0.24 },
  { wilaya: "Setif",       count: 162,  topCategory: "Web Development",      growth: 0.09 },
  { wilaya: "Blida",       count: 138,  topCategory: "Mobile Development",   growth: 0.18 },
  { wilaya: "Tizi Ouzou",  count: 121,  topCategory: "Data & AI",            growth: 0.31 },
  { wilaya: "Bejaia",      count: 98,   topCategory: "Web Development",      growth: 0.14 },
  { wilaya: "Tlemcen",     count: 74,   topCategory: "IT Support",           growth: 0.05 },
  { wilaya: "Batna",       count: 61,   topCategory: "Software Engineering", growth: 0.08 },
  { wilaya: "Sidi Bel Abbes", count: 52, topCategory: "Web Development",     growth: 0.06 },
  { wilaya: "Mostaganem",  count: 41,   topCategory: "IT Support",           growth: 0.03 },
  { wilaya: "Boumerdes",   count: 38,   topCategory: "Embedded & Hardware",  growth: 0.11 },
  { wilaya: "Ghardaia",    count: 22,   topCategory: "IT Support",           growth: 0.02 },
  { wilaya: "Remote / Anywhere", count: 287, topCategory: "Software Engineering", growth: 0.46 },
];

/** Approximate centroid coords for the optional Algeria map view (lon, lat). */
export const wilayaCoords: Record<string, [number, number]> = {
  Alger:       [3.0588, 36.7538],
  Oran:        [-0.6331, 35.6987],
  Constantine: [6.6147, 36.3650],
  Annaba:      [7.7667, 36.9000],
  Setif:       [5.4108, 36.1898],
  Blida:       [2.8278, 36.4203],
  "Tizi Ouzou":[4.0500, 36.7167],
  Bejaia:      [5.0567, 36.7500],
  Tlemcen:     [-1.3155, 34.8783],
  Batna:       [6.1839, 35.5559],
  "Sidi Bel Abbes":[-0.6306, 35.1878],
  Mostaganem:  [0.0892, 35.9311],
  Boumerdes:   [3.4775, 36.7667],
  Ghardaia:    [3.6789, 32.4900],
};
