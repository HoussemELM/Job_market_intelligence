import type { ExperienceSalaryPoint, SalaryRange } from "@/types";

/**
 * NOTE: Algerian IT job postings rarely include salary explicitly.
 * These ranges are derived from union of indicative listings + community
 * surveys and intended as a placeholder distribution until backend EDA
 * delivers real numbers. All values in DZD / month.
 */
export const salaryRangesMock: SalaryRange[] = [
  { role: "Software Engineering", min: 60000, p25: 90000, median: 130000, p75: 180000, max: 320000, sampleSize: 184 },
  { role: "Web Development",      min: 50000, p25: 75000, median: 105000, p75: 145000, max: 240000, sampleSize: 161 },
  { role: "Mobile Development",   min: 60000, p25: 88000, median: 125000, p75: 170000, max: 280000, sampleSize: 92 },
  { role: "Data & AI",            min: 70000, p25: 105000, median: 165000, p75: 220000, max: 380000, sampleSize: 76 },
  { role: "DevOps & Cloud",       min: 80000, p25: 115000, median: 170000, p75: 240000, max: 400000, sampleSize: 61 },
  { role: "Cybersecurity",        min: 80000, p25: 120000, median: 175000, p75: 230000, max: 360000, sampleSize: 48 },
  { role: "Product & Design",     min: 55000, p25: 80000, median: 115000, p75: 160000, max: 250000, sampleSize: 41 },
  { role: "QA & Testing",         min: 45000, p25: 70000, median: 95000,  p75: 130000, max: 200000, sampleSize: 36 },
  { role: "IT Support",           min: 35000, p25: 50000, median: 70000,  p75: 95000,  max: 140000, sampleSize: 122 },
  { role: "Embedded & Hardware",  min: 55000, p25: 80000, median: 115000, p75: 160000, max: 240000, sampleSize: 28 },
];

export const experienceSalaryMock: ExperienceSalaryPoint[] = [
  { experience: "Junior", median: 75000,  p25: 55000,  p75: 100000 },
  { experience: "Mid",    median: 130000, p25: 100000, p75: 165000 },
  { experience: "Senior", median: 200000, p25: 160000, p75: 260000 },
  { experience: "Lead",   median: 290000, p25: 230000, p75: 360000 },
];

/** Toggle: should the dashboard treat salary as available? */
export const salaryDataAvailable = false;
