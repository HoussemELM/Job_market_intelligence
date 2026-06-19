import type {
  CategoryStat,
  HeatmapCell,
  Job,
  JobCategory,
  KpiSummary,
} from "@/types";

const CATEGORIES: JobCategory[] = [
  "Software Engineering",
  "Web Development",
  "Mobile Development",
  "Data & AI",
  "DevOps & Cloud",
  "Cybersecurity",
  "Product & Design",
  "QA & Testing",
  "IT Support",
  "Embedded & Hardware",
];

export const categoryStatsMock: CategoryStat[] = [
  { category: "Software Engineering", count: 642, share: 0.244 },
  { category: "Web Development",      count: 521, share: 0.198 },
  { category: "Mobile Development",   count: 312, share: 0.118 },
  { category: "Data & AI",            count: 247, share: 0.094 },
  { category: "DevOps & Cloud",       count: 218, share: 0.083 },
  { category: "IT Support",           count: 211, share: 0.080 },
  { category: "Cybersecurity",        count: 144, share: 0.055 },
  { category: "Product & Design",     count: 122, share: 0.046 },
  { category: "QA & Testing",         count: 108, share: 0.041 },
  { category: "Embedded & Hardware",  count: 109, share: 0.041 },
];

export const kpiSummaryMock: KpiSummary = {
  totalJobs: 2234,
  totalCompanies: 412,
  totalWilayas: 18,
  topSkill: "JavaScript",
  topCity: "Alger",
  topCategory: "Software Engineering",
  remotePct: 0.31,
  avgSkillsPerJob: 5.7,
  jobsLast30Days: 436,
  growthRate: 17.4,
  avgSalary: 142000,
  medianSalary: 128000,
};

/** Heatmap of top 6 cities × all categories. */
const heatmapCities = [
  "Alger",
  "Oran",
  "Constantine",
  "Annaba",
  "Setif",
  "Blida",
];

export const heatmapMock: HeatmapCell[] = heatmapCities.flatMap((city) =>
  CATEGORIES.map<HeatmapCell>((cat, j) => {
    // Deterministic pseudo-noise so the heatmap looks real but stable.
    const base = city === "Alger" ? 80 : city === "Oran" ? 35 : 18;
    const noise = ((city.length * 7 + j * 13) % 11) * 4;
    return { city, category: cat, count: Math.round(base + noise + (cat === "Software Engineering" ? 30 : 0)) };
  })
);

// ─────────────────────────────────────────────────────────────────────────────
// Synthetic job listings (used by Market Overview table + filtering demo)
// ─────────────────────────────────────────────────────────────────────────────

const COMPANIES = [
  "Yassir", "Djezzy", "Mobilis", "Ooredoo Algerie", "Sonatrach Digital",
  "Temtem One", "Capgemini Algerie", "Sofrecom Algerie", "Wassla", "Bareeq",
  "BNP Paribas El Djazair", "Coinaf", "AlGo Technology", "Smartway",
];
const CITIES = ["Alger", "Oran", "Constantine", "Annaba", "Setif", "Blida", "Tizi Ouzou", "Bejaia"];
const SKILLS_BY_CAT: Record<JobCategory, string[]> = {
  "Software Engineering": ["Java", "Spring Boot", "Git", "SQL", "Docker", "PostgreSQL"],
  "Web Development":      ["JavaScript", "React", "TypeScript", "Next.js", "Tailwind", "Node.js"],
  "Mobile Development":   ["Flutter", "Kotlin", "Swift", "React Native", "Firebase"],
  "Data & AI":            ["Python", "Pandas", "PyTorch", "TensorFlow", "Scikit-learn", "SQL"],
  "DevOps & Cloud":       ["Docker", "Kubernetes", "AWS", "Terraform", "Linux", "CI/CD"],
  "Cybersecurity":        ["Penetration Testing", "Cisco", "Linux", "SIEM", "OWASP"],
  "Product & Design":     ["Figma", "Jira", "Notion", "User Research"],
  "QA & Testing":         ["Selenium", "Cypress", "Jest", "Postman", "TestRail"],
  "IT Support":           ["Windows Server", "Active Directory", "Linux", "Ticketing"],
  "Embedded & Hardware":  ["C", "C++", "FreeRTOS", "Embedded Linux", "PCB Design"],
};

const TITLES_BY_CAT: Record<JobCategory, string[]> = {
  "Software Engineering": ["Full-stack Engineer", "Backend Engineer", "Software Engineer"],
  "Web Development":      ["Frontend Developer", "React Developer", "Web Developer"],
  "Mobile Development":   ["Mobile Developer", "Flutter Engineer", "Android Engineer"],
  "Data & AI":            ["Data Scientist", "ML Engineer", "AI Engineer"],
  "DevOps & Cloud":       ["DevOps Engineer", "Cloud Engineer", "SRE"],
  "Cybersecurity":        ["Security Analyst", "Pentester", "SOC Engineer"],
  "Product & Design":     ["Product Designer", "UX Designer", "Product Manager"],
  "QA & Testing":         ["QA Engineer", "Test Automation Engineer"],
  "IT Support":           ["IT Support Specialist", "System Administrator"],
  "Embedded & Hardware":  ["Embedded Engineer", "Firmware Engineer"],
};

const WORK_MODES = ["onsite", "remote", "hybrid"] as const;
const CONTRACTS = ["CDI", "CDD", "Stage", "Freelance", "Alternance"] as const;
const EXP_LEVELS = ["Junior", "Mid", "Senior", "Lead"] as const;
const SOURCES = ["Emploitic", "LinkedIn", "Telegram", "Ouedkniss", "Rekrute"];

function seeded(i: number, m: number) {
  return Math.abs(Math.sin(i * 9973.13 + m * 17.7)) % 1;
}

export const jobsMock: Job[] = Array.from({ length: 120 }, (_, i) => {
  const cat = CATEGORIES[Math.floor(seeded(i, 1) * CATEGORIES.length)];
  const titles = TITLES_BY_CAT[cat];
  const skills = SKILLS_BY_CAT[cat];
  const company = COMPANIES[Math.floor(seeded(i, 2) * COMPANIES.length)];
  const city = CITIES[Math.floor(seeded(i, 3) * CITIES.length)];
  const mode = WORK_MODES[Math.floor(seeded(i, 4) * WORK_MODES.length)];
  const contract = CONTRACTS[Math.floor(seeded(i, 5) * CONTRACTS.length)];
  const exp = EXP_LEVELS[Math.floor(seeded(i, 6) * EXP_LEVELS.length)];
  const src = SOURCES[Math.floor(seeded(i, 7) * SOURCES.length)];
  const days = Math.floor(seeded(i, 8) * 180);
  const date = new Date();
  date.setDate(date.getDate() - days);

  const baseSalary =
    cat === "Data & AI" || cat === "DevOps & Cloud" || cat === "Cybersecurity"
      ? 130000
      : cat === "IT Support" || cat === "QA & Testing"
      ? 65000
      : 100000;
  const expBoost = exp === "Lead" ? 1.9 : exp === "Senior" ? 1.5 : exp === "Mid" ? 1.1 : 0.7;
  const min = Math.round(baseSalary * expBoost * 0.8 * (0.9 + seeded(i, 9) * 0.2));
  const max = Math.round(min * (1.3 + seeded(i, 10) * 0.4));

  return {
    id: `job_${i.toString().padStart(4, "0")}`,
    title: titles[Math.floor(seeded(i, 11) * titles.length)],
    category: cat,
    company,
    wilaya: city,
    workMode: mode,
    contract,
    experience: exp,
    experienceYears: exp === "Lead" ? 8 : exp === "Senior" ? 5 : exp === "Mid" ? 3 : 1,
    skills: skills.slice(0, 3 + Math.floor(seeded(i, 12) * 4)),
    description:
      "Join our team and contribute to high-impact products serving the Algerian and broader MENA market. You will collaborate with cross-functional teams, ship production code, and grow alongside experienced engineers.",
    source: src,
    url: null,
    postedDate: date.toISOString(),
    salaryMin: seeded(i, 13) > 0.85 ? min : null,
    salaryMax: seeded(i, 13) > 0.85 ? max : null,
  } satisfies Job;
});
