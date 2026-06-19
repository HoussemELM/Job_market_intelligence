import { apiClient, USE_MOCK, unwrap } from "./api";
import {
  experienceSalaryMock,
  salaryDataAvailable,
  salaryRangesMock,
} from "@/data/salaries";
import { sleep } from "@/lib/utils";
import type {
  ApiResponse,
  ExperienceSalaryPoint,
  SalaryRange,
} from "@/types";

export const salaryService = {
  available: salaryDataAvailable,
  async ranges(): Promise<SalaryRange[]> {
    if (USE_MOCK) {
      await sleep(180);
      return salaryRangesMock;
    }
    try {
      const res = await apiClient.get<ApiResponse<SalaryRange[]>>("/salaries");
      return unwrap(res);
    } catch (err) {
      console.error("[salaryService] ranges failed", err);
      throw err;
    }
  },
  async byExperience(): Promise<ExperienceSalaryPoint[]> {
    if (USE_MOCK) {
      await sleep(180);
      return experienceSalaryMock;
    }
    try {
      const res = await apiClient.get<ApiResponse<ExperienceSalaryPoint[]>>(
        "/salaries/experience"
      );
      return unwrap(res);
    } catch (err) {
      console.error("[salaryService] byExperience failed", err);
      throw err;
    }
  },
};
