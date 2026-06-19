// Legacy entry retained to avoid build errors from stale imports.
// All chart pages now live under MarketOverviewPage and SkillsAnalysisPage.
import { Navigate } from "react-router-dom";
export default function ChartsPage() {
  return <Navigate to="/market" replace />;
}
