import type { TrendPoint } from "@/types";

/** Hiring trend, monthly. 18-month sliding window ending current. */
export const trendsMock: TrendPoint[] = [
  { month: "2024-12", jobs: 184, remoteJobs: 32, uniqueCompanies: 102 },
  { month: "2025-01", jobs: 211, remoteJobs: 41, uniqueCompanies: 118 },
  { month: "2025-02", jobs: 198, remoteJobs: 47, uniqueCompanies: 109 },
  { month: "2025-03", jobs: 244, remoteJobs: 58, uniqueCompanies: 128 },
  { month: "2025-04", jobs: 268, remoteJobs: 66, uniqueCompanies: 137 },
  { month: "2025-05", jobs: 287, remoteJobs: 71, uniqueCompanies: 145 },
  { month: "2025-06", jobs: 252, remoteJobs: 68, uniqueCompanies: 132 },
  { month: "2025-07", jobs: 215, remoteJobs: 64, uniqueCompanies: 124 },
  { month: "2025-08", jobs: 198, remoteJobs: 57, uniqueCompanies: 117 },
  { month: "2025-09", jobs: 274, remoteJobs: 84, uniqueCompanies: 142 },
  { month: "2025-10", jobs: 312, remoteJobs: 102, uniqueCompanies: 158 },
  { month: "2025-11", jobs: 341, remoteJobs: 119, uniqueCompanies: 167 },
  { month: "2025-12", jobs: 285, remoteJobs: 96, uniqueCompanies: 144 },
  { month: "2026-01", jobs: 328, remoteJobs: 117, uniqueCompanies: 161 },
  { month: "2026-02", jobs: 351, remoteJobs: 132, uniqueCompanies: 174 },
  { month: "2026-03", jobs: 389, remoteJobs: 152, uniqueCompanies: 188 },
  { month: "2026-04", jobs: 412, remoteJobs: 168, uniqueCompanies: 197 },
  { month: "2026-05", jobs: 436, remoteJobs: 182, uniqueCompanies: 211 },
];
