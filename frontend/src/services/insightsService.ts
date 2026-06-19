import { apiClient, USE_MOCK, unwrap } from "./api";
import { storyInsights } from "@/data/insights";
import { sleep } from "@/lib/utils";
import type { ApiResponse, StoryInsight } from "@/types";

export const insightsService = {
  async list(): Promise<StoryInsight[]> {
    if (USE_MOCK) {
      await sleep(140);
      return storyInsights;
    }
    try {
      const res = await apiClient.get<ApiResponse<StoryInsight[]>>("/insights");
      return unwrap(res);
    } catch (err) {
      console.error("[insightsService] list failed", err);
      throw err;
    }
  },
};
