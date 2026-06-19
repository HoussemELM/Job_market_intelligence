import { apiClient, USE_MOCK, unwrap } from "./api";
import { companiesMock } from "@/data/companies";
import { sleep } from "@/lib/utils";
import type { ApiResponse, CompanyStat } from "@/types";

export const companiesService = {
  async list(): Promise<CompanyStat[]> {
    if (USE_MOCK) {
      await sleep(180);
      return companiesMock;
    }
    try {
      const res = await apiClient.get<ApiResponse<CompanyStat[]>>("/companies");
      return unwrap(res);
    } catch (err) {
      console.error("[companiesService] list failed", err);
      throw err;
    }
  },
};
