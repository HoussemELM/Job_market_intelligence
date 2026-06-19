import { create } from "zustand";

/**
 * Global app-availability flag set on the result of the /api/health
 * probe at boot. Service-layer functions consult this flag and silently
 * resolve from mock data when it's false, so a single failed probe
 * degrades the whole app gracefully without a thousand red error
 * banners.
 *
 * Per the Step 9 spec, this is initialised to `true` so the first paint
 * doesn't flicker the "backend unavailable" warning before the probe
 * has had a chance to run.
 */
interface AppState {
  backendAvailable: boolean;
  bannerDismissed: boolean;
  healthChecked: boolean;
  setBackendAvailable: (v: boolean) => void;
  dismissBanner: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  backendAvailable: true,
  bannerDismissed: false,
  healthChecked: false,
  setBackendAvailable: (v) => set({ backendAvailable: v, healthChecked: true }),
  dismissBanner: () => set({ bannerDismissed: true }),
}));
