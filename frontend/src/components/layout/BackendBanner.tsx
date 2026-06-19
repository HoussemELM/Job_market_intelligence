import { useAppStore } from "@/store/appStore";
import { USE_MOCK } from "@/services/api";

/**
 * Amber warning banner shown at the top of the app when the /api/health
 * probe failed. Hidden in mock mode (USE_MOCK=true) since there's no
 * backend to be unavailable, and hidden after the user dismisses it.
 */
export function BackendBanner() {
  const { backendAvailable, bannerDismissed, healthChecked, dismissBanner } =
    useAppStore();

  if (USE_MOCK) return null;
  if (!healthChecked) return null;
  if (backendAvailable) return null;
  if (bannerDismissed) return null;

  return (
    <div
      role="alert"
      className="fixed top-0 inset-x-0 z-50 bg-amber-500/95 text-amber-950
                 px-4 py-2 text-sm flex items-center justify-between
                 shadow-md backdrop-blur"
    >
      <p className="font-medium">
        Backend unavailable — showing cached data.
      </p>
      <button
        type="button"
        onClick={dismissBanner}
        aria-label="Dismiss"
        className="ml-3 rounded p-1 hover:bg-amber-600/30 transition-colors"
      >
        ✕
      </button>
    </div>
  );
}
