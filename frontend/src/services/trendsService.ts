import { apiClient, USE_MOCK, unwrap } from "./api";
import { trendsMock } from "@/data/trends";
import { sleep } from "@/lib/utils";
import type { ApiResponse, TrendPoint } from "@/types";

export const trendsService = {
  async list(): Promise<TrendPoint[]> {
    if (USE_MOCK) {
      await sleep(150);
      return trendsMock;
    }
    try {
      const res = await apiClient.get<ApiResponse<TrendPoint[]>>("/trends");
      return unwrap(res);
    } catch (err) {
      console.error("[trendsService] list failed", err);
      throw err;
    }
  },
};
