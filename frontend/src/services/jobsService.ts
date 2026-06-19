import { apiClient, USE_MOCK, unwrap, unwrapWithMeta } from "./api";
import { jobsMock, categoryStatsMock, kpiSummaryMock, heatmapMock } from "@/data/jobs";
import { sleep } from "@/lib/utils";
import type {
  ApiResponse,
  CategoryStat,
  HeatmapCell,
  Job,
  JobFilters,
  KpiSummary,
} from "@/types";

const fakeLatency = () => sleep(150 + Math.random() * 250);

export interface JobsPage {
  jobs: Job[];
  total: number;
  page: number;
  pageSize: number;
}

function applyMockFilters(jobs: Job[], f?: Partial<JobFilters>): Job[] {
  if (!f) return jobs;
  return jobs.filter((j) => {
    if (f.cities?.length && !f.cities.includes(j.wilaya)) return false;
    if (f.companies?.length && !f.companies.includes(j.company)) return false;
    if (f.contracts?.length && !f.contracts.includes(j.contract)) return false;
    if (f.workModes?.length && !f.workModes.includes(j.workMode)) return false;
    if (f.experience?.length && !f.experience.includes(j.experience)) return false;
    if (f.categories?.length && !f.categories.includes(j.category)) return false;
    if (f.skills?.length && !f.skills.some((s) => j.skills.includes(s))) return false;
    if (f.search) {
      const q = f.search.toLowerCase();
      if (
        !j.title.toLowerCase().includes(q) &&
        !j.company.toLowerCase().includes(q) &&
        !j.description.toLowerCase().includes(q)
      ) {
        return false;
      }
    }
    if (f.dateRange?.from && new Date(j.postedDate) < new Date(f.dateRange.from)) return false;
    if (f.dateRange?.to && new Date(j.postedDate) > new Date(f.dateRange.to)) return false;
    return true;
  });
}

function toQueryParams(
  filters: Partial<JobFilters> | undefined,
  page: number,
  pageSize: number
): Record<string, string> {
  const p: Record<string, string> = { page: String(page), pageSize: String(pageSize) };
  if (!filters) return p;
  if (filters.search) p.search = filters.search;
  if (filters.categories?.length) p.categories = filters.categories.join(",");
  if (filters.workModes?.length) p.workModes = filters.workModes.join(",");
  if (filters.contracts?.length) p.contracts = filters.contracts.join(",");
  if (filters.experience?.length) p.experience = filters.experience.join(",");
  if (filters.skills?.length) p.skills = filters.skills.join(",");
  if (filters.cities?.length) p.cities = filters.cities.join(",");
  if (filters.companies?.length) p.companies = filters.companies.join(",");
  if (filters.dateRange?.from) p.dateFrom = filters.dateRange.from;
  if (filters.dateRange?.to) p.dateTo = filters.dateRange.to;
  return p;
}

export const jobsService = {
  async getKpiSummary(): Promise<KpiSummary> {
    if (USE_MOCK) {
      await fakeLatency();
      return kpiSummaryMock;
    }
    try {
      const res = await apiClient.get<ApiResponse<KpiSummary>>("/jobs/summary");
      return unwrap(res);
    } catch (err) {
      console.error("[jobsService] getKpiSummary failed", err);
      throw err;
    }
  },

  async getCategories(): Promise<CategoryStat[]> {
    if (USE_MOCK) {
      await fakeLatency();
      return categoryStatsMock;
    }
    try {
      const res = await apiClient.get<ApiResponse<CategoryStat[]>>("/jobs/categories");
      return unwrap(res);
    } catch (err) {
      console.error("[jobsService] getCategories failed", err);
      throw err;
    }
  },

  async getHeatmap(): Promise<HeatmapCell[]> {
    if (USE_MOCK) {
      await fakeLatency();
      return heatmapMock;
    }
    try {
      const res = await apiClient.get<ApiResponse<HeatmapCell[]>>("/jobs/heatmap");
      return unwrap(res);
    } catch (err) {
      console.error("[jobsService] getHeatmap failed", err);
      throw err;
    }
  },

  async list(
    filters?: Partial<JobFilters>,
    page = 1,
    pageSize = 20
  ): Promise<JobsPage> {
    if (USE_MOCK) {
      await fakeLatency();
      const filtered = applyMockFilters(jobsMock, filters);
      const start = (page - 1) * pageSize;
      return {
        jobs: filtered.slice(start, start + pageSize),
        total: filtered.length,
        page,
        pageSize,
      };
    }
    try {
      const res = await apiClient.get<ApiResponse<Job[]>>("/jobs", {
        params: toQueryParams(filters, page, pageSize),
      });
      const { data, meta } = unwrapWithMeta(res);
      return {
        jobs: data,
        total: meta?.total ?? data.length,
        page: meta?.page ?? page,
        pageSize: meta?.pageSize ?? pageSize,
      };
    } catch (err) {
      console.error("[jobsService] list failed", err);
      throw err;
    }
  },
};
