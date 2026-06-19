import { apiClient, USE_MOCK, unwrap } from "./api";
import { locationsMock, wilayaCoords } from "@/data/locations";
import { sleep } from "@/lib/utils";
import type { ApiResponse, CityStat } from "@/types";

export const locationsService = {
  async list(): Promise<CityStat[]> {
    if (USE_MOCK) {
      await sleep(160);
      return locationsMock;
    }
    try {
      const res = await apiClient.get<ApiResponse<CityStat[]>>("/locations");
      return unwrap(res);
    } catch (err) {
      console.error("[locationsService] list failed", err);
      throw err;
    }
  },
  coords: wilayaCoords,
};
