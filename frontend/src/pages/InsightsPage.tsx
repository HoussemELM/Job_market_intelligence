// Legacy entry retained to avoid build errors from stale imports.
import { Navigate } from "react-router-dom";
export default function InsightsPage() {
  return <Navigate to="/storytelling" replace />;
}
