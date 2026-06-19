import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "@/components/layout/Layout";
import { PageSkeleton } from "@/components/ui/page-skeleton";

const DashboardPage      = lazy(() => import("@/pages/DashboardPage"));
const MarketOverviewPage = lazy(() => import("@/pages/MarketOverviewPage"));
const SkillsAnalysisPage = lazy(() => import("@/pages/SkillsAnalysisPage"));
const CompaniesPage      = lazy(() => import("@/pages/CompaniesPage"));
const LocationsPage      = lazy(() => import("@/pages/LocationsPage"));
const SalaryInsightsPage = lazy(() => import("@/pages/SalaryInsightsPage"));
const HiringTrendsPage   = lazy(() => import("@/pages/HiringTrendsPage"));
const StorytellingPage   = lazy(() => import("@/pages/StorytellingPage"));
const AiAssistantPage    = lazy(() => import("@/pages/AiAssistantPage"));
const AboutDatasetPage   = lazy(() => import("@/pages/AboutDatasetPage"));

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route
          path="/"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <DashboardPage />
            </Suspense>
          }
        />
        <Route
          path="/market"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <MarketOverviewPage />
            </Suspense>
          }
        />
        <Route
          path="/skills"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <SkillsAnalysisPage />
            </Suspense>
          }
        />
        <Route
          path="/companies"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <CompaniesPage />
            </Suspense>
          }
        />
        <Route
          path="/locations"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <LocationsPage />
            </Suspense>
          }
        />
        <Route
          path="/salaries"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <SalaryInsightsPage />
            </Suspense>
          }
        />
        <Route
          path="/trends"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <HiringTrendsPage />
            </Suspense>
          }
        />
        <Route
          path="/storytelling"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <StorytellingPage />
            </Suspense>
          }
        />
        <Route
          path="/assistant"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <AiAssistantPage />
            </Suspense>
          }
        />
        <Route
          path="/dataset"
          element={
            <Suspense fallback={<PageSkeleton />}>
              <AboutDatasetPage />
            </Suspense>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
