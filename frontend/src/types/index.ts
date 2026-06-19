// Domain types shared by services, store and components.
// Match the planned backend API contract.

export type WorkMode = "onsite" | "remote" | "hybrid";
export type ContractType = "CDI" | "CDD" | "Stage" | "Freelance" | "Alternance";
export type ExperienceLevel = "Junior" | "Mid" | "Senior" | "Lead";
export type JobCategory =
  | "Software Engineering"
  | "Data & AI"
  | "DevOps & Cloud"
  | "Cybersecurity"
  | "Mobile Development"
  | "Web Development"
  | "Product & Design"
  | "Embedded & Hardware"
  | "QA & Testing"
  | "IT Support";

export interface Job {
  id: string;
  title: string;
  category: JobCategory;
  company: string;
  wilaya: string;
  workMode: WorkMode;
  contract: ContractType;
  experience: ExperienceLevel;
  experienceYears: number | null;
  skills: string[];
  description: string;
  source: string;
  url: string | null;
  postedDate: string;
  salaryMin?: number | null;
  salaryMax?: number | null;
}

export interface KpiSummary {
  totalJobs: number;
  totalCompanies: number;
  totalWilayas: number;
  topSkill: string;
  topCity: string;
  topCategory: string;
  remotePct: number;
  avgSkillsPerJob: number;
  jobsLast30Days: number;
  growthRate: number;
  avgSalary: number | null;
  medianSalary: number | null;
}

export interface CategoryStat {
  category: JobCategory;
  count: number;
  share: number;
}

export interface CityStat {
  wilaya: string;
  count: number;
  topCategory: JobCategory;
  growth: number;
}

export interface SkillStat {
  skill: string;
  count: number;
  growth: number;
  group: "Web" | "Cloud" | "AI" | "Mobile" | "Data" | "Security" | "Tools" | "Languages";
}

export interface CompanyStat {
  company: string;
  openings: number;
  topCategory: JobCategory;
  topCity: string;
  remoteShare: number;
  sector: string;
}

export interface TrendPoint {
  month: string;
  jobs: number;
  remoteJobs: number;
  uniqueCompanies: number;
  [key: string]: string | number;
}

export interface SalaryRange {
  role: JobCategory;
  min: number;
  p25: number;
  median: number;
  p75: number;
  max: number;
  sampleSize: number;
}

export interface ExperienceSalaryPoint {
  experience: ExperienceLevel;
  median: number;
  p25: number;
  p75: number;
}

export interface HeatmapCell {
  city: string;
  category: JobCategory;
  count: number;
}

export interface StoryInsight {
  id: string;
  title: string;
  body: string;
  metric?: { label: string; value: string };
  tone?: "positive" | "neutral" | "warning";
}

export interface JobFilters {
  cities: string[];
  companies: string[];
  contracts: ContractType[];
  workModes: WorkMode[];
  experience: ExperienceLevel[];
  categories: JobCategory[];
  skills: string[];
  search: string;
  dateRange: { from: string | null; to: string | null };
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  createdAt: string;
  isStreaming?: boolean;
  references?: { label: string; href?: string }[];
}

export interface QuickPrompt {
  label: string;
  prompt: string;
  icon?: string;
}

export interface ApiResponse<T> {
  data: T;
  meta?: {
    total?: number;
    page?: number;
    pageSize?: number;
  };
}
