import { useEffect } from "react";
import { BrowserRouter } from "react-router-dom";
import { TooltipProvider } from "@/components/ui/tooltip";
import { BackendBanner } from "@/components/layout/BackendBanner";
import { AppRoutes } from "@/routes";
import { apiClient, USE_MOCK } from "@/services/api";
import { useAppStore } from "@/store/appStore";

export default function App() {
  const setBackendAvailable = useAppStore((s) => s.setBackendAvailable);

  useEffect(() => {
    if (USE_MOCK) return;
    let cancelled = false;
    apiClient
      .get("/health", { timeout: 5000 })
      .then(() => {
        if (!cancelled) setBackendAvailable(true);
      })
      .catch(() => {
        if (!cancelled) setBackendAvailable(false);
      });
    return () => {
      cancelled = true;
    };
  }, [setBackendAvailable]);

  return (
    <BrowserRouter>
      <TooltipProvider delayDuration={150}>
        <BackendBanner />
        <AppRoutes />
      </TooltipProvider>
    </BrowserRouter>
  );
}
