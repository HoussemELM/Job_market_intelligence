import { apiClient, USE_MOCK, unwrap } from "./api";
import { skillsMock } from "@/data/skills";
import { sleep } from "@/lib/utils";
import type { ApiResponse, SkillStat } from "@/types";

export const skillsService = {
  async list(): Promise<SkillStat[]> {
    if (USE_MOCK) {
      await sleep(180);
      return skillsMock;
    }
    try {
      const res = await apiClient.get<ApiResponse<SkillStat[]>>("/skills");
      return unwrap(res);
    } catch (err) {
      console.error("[skillsService] list failed", err);
      throw err;
    }
  },
  async byGroup(): Promise<Record<string, SkillStat[]>> {
    const all = await skillsService.list();
    return all.reduce<Record<string, SkillStat[]>>((acc, s) => {
      (acc[s.group] ??= []).push(s);
      return acc;
    }, {});
  },
};
