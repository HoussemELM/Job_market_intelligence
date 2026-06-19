import axios, { AxiosInstance, AxiosResponse } from "axios";
import type { ApiResponse } from "@/types";
import { useAppStore } from "@/store/appStore";

/**
 * Single axios instance + envelope helpers + global fallback guard.
 *
 * Configuration (`.env` / `.env.development`):
 *   VITE_API_URL    full API root, default http://localhost:8000/api
 *   VITE_USE_MOCK   "false" → hit backend; anything else → mock layer
 *
 * Backend wraps every response in ApiResponse<T> = { data, meta? }.
 * unwrap() / unwrapWithMeta() pluck the inner shape so callers don't
 * repeat `res.data.data`.
 *
 * Step 9d guard: after the /api/health probe fails, every service
 * checks isBackendAvailable() and silently resolves from mocks rather
 * than firing a doomed axios call. This avoids dozens of red error
 * banners after a single failed probe.
 */

const baseURL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export const apiClient: AxiosInstance = axios.create({
  baseURL,
  timeout: 15_000,
  headers: { "Content-Type": "application/json" },
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (import.meta.env.DEV) {
      // eslint-disable-next-line no-console
      console.error("[api]", error?.message ?? error);
    }
    return Promise.reject(error);
  }
);

/** True when services should resolve from local mock data. */
export const USE_MOCK =
  (import.meta.env.VITE_USE_MOCK ?? "true") !== "false";

/**
 * Should service functions even attempt a live API call?
 *
 * Returns false when (a) we're in mock mode, or (b) the boot-time
 * /api/health probe set backendAvailable=false. Service functions call
 * this and short-circuit to their mock branch when it returns false.
 */
export function isBackendAvailable(): boolean {
  if (USE_MOCK) return false;
  return useAppStore.getState().backendAvailable;
}

/** Pluck the `data` field out of an ApiResponse envelope. */
export function unwrap<T>(response: AxiosResponse<ApiResponse<T>>): T {
  return response.data.data;
}

/** Pluck both `data` and `meta` out of an ApiResponse envelope. */
export function unwrapWithMeta<T>(
  response: AxiosResponse<ApiResponse<T>>
): { data: T; meta: ApiResponse<T>["meta"] } {
  return { data: response.data.data, meta: response.data.meta };
}

export default apiClient;
