import { useMemo } from "react";
import { Compass } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/card";
import { ChartContainer } from "@/components/charts/ChartContainer";
import { AreaChart } from "@/components/charts/AreaChart";
import { BarChart } from "@/components/charts/BarChart";
import { DonutChart } from "@/components/charts/DonutChart";
import { HeatmapChart, type HeatmapDatum } from "@/components/charts/HeatmapChart";
import { FilterBar } from "@/components/filters/FilterBar";
import { EmptyState } from "@/components/ui/empty-state";
import { useApi } from "@/hooks/useApi";
import { useFiltersStore } from "@/store/filtersStore";
import { jobsService } from "@/services/jobsService";
import { trendsService } from "@/services/trendsService";
import { formatCompact, formatDate } from "@/utils/format";

export default function MarketOverviewPage() {
  const filters = useFiltersStore();
  const { page, pageSize } = filters;
  const { data: jobsPage, loading } = useApi(
    () => jobsService.list(filters, page, pageSize),
    [
      filters.cities,
      filters.companies,
      filters.contracts,
      filters.workModes,
      filters.experience,
      filters.categories,
      filters.skills,
      filters.search,
      page,
      pageSize,
    ]
  );
  const jobItems = jobsPage?.jobs ?? [];
  const totalMatching = jobsPage?.total ?? 0;
  const { data: heat, loading: heatLoading } = useApi(() => jobsService.getHeatmap());
  const { data: trends, loading: trendsLoading } = useApi(() => trendsService.list());

  const aggregates = useMemo(() => aggregate(jobItems), [jobItems]);
  const heatmapData = useMemo<HeatmapDatum[]>(() => buildHeatmap(heat ?? []), [heat]);

  return (
    <div className="space-y-6">
      <header className="flex flex-col md:flex-row md:items-end md:justify-between gap-3">
        <div>
          <Badge variant="secondary" className="mb-2">
            <Compass className="h-3 w-3" /> Explore
          </Badge>
          <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
            Market Overview
          </h1>
          <p className="text-sm text-muted-foreground">
            Slice the Algerian IT job market by any combination of city,
            stack, contract type and experience level.
          </p>
        </div>
        <div className="text-right">
          <p className="text-3xl font-bold tabular-nums">
            {totalMatching}
          </p>
          <p className="text-xs text-muted-foreground">jobs match current filters</p>
        </div>
      </header>

      <Card variant="glass" className="p-4">
        <FilterBar />
      </Card>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <ChartContainer
          className="xl:col-span-2"
          title="Monthly volume"
          description="Filtered jobs over time"
          loading={trendsLoading}
          height={300}
        >
          <AreaChart
            data={trends ?? []}
            xKey="month"
            series={[{ key: "jobs", label: "Postings" }]}
            valueFormatter={formatCompact}
          />
        </ChartContainer>

        <ChartContainer
          title="Work mode"
          description="On-site / remote / hybrid"
          loading={loading}
          height={300}
        >
          {aggregates.workModes.length === 0 ? (
            <EmptyState
              icon={<Compass className="h-5 w-5" />}
              title="No matches"
              description="Loosen the filters to see results."
            />
          ) : (
            <DonutChart data={aggregates.workModes} />
          )}
        </ChartContainer>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <ChartContainer
          title="Top categories in filtered set"
          loading={loading}
          height={320}
        >
          <BarChart
            colored
            layout="vertical"
            data={aggregates.categories}
            valueFormatter={formatCompact}
          />
        </ChartContainer>

        <ChartContainer
          title="Contract distribution"
          loading={loading}
          height={320}
        >
          <BarChart
            colored
            data={aggregates.contracts}
            valueFormatter={formatCompact}
          />
        </ChartContainer>
      </div>

      <ChartContainer
        title="Demand heatmap — city × category"
        description="Reveals which cities concentrate which kinds of roles"
        loading={heatLoading}
        height={360}
      >
        <HeatmapChart data={heatmapData} />
      </ChartContainer>

      <Card variant="glass" className="p-0 overflow-hidden">
        <div className="px-4 py-3 border-b border-border/60 flex items-center justify-between">
          <h3 className="text-sm font-semibold">Latest filtered jobs</h3>
          <span className="text-xs text-muted-foreground">
            Showing {Math.min(15, jobItems.length)} of {totalMatching}
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-muted/40 text-xs uppercase text-muted-foreground tracking-wider">
              <tr>
                <th className="text-left px-4 py-2">Role</th>
                <th className="text-left px-4 py-2">Company</th>
                <th className="text-left px-4 py-2">City</th>
                <th className="text-left px-4 py-2">Mode</th>
                <th className="text-left px-4 py-2">Contract</th>
                <th className="text-left px-4 py-2">Posted</th>
              </tr>
            </thead>
            <tbody>
              {jobItems
                .slice()
                .sort(
                  (a, b) =>
                    new Date(b.postedDate).getTime() -
                    new Date(a.postedDate).getTime()
                )
                .slice(0, 15)
                .map((j) => (
                  <tr
                    key={j.id}
                    className="border-t border-border/40 hover:bg-secondary/40 transition-colors"
                  >
                    <td className="px-4 py-2.5">
                      <div className="font-medium">{j.title}</div>
                      <div className="text-[11px] text-muted-foreground">
                        {j.category}
                      </div>
                    </td>
                    <td className="px-4 py-2.5">{j.company}</td>
                    <td className="px-4 py-2.5">{j.wilaya}</td>
                    <td className="px-4 py-2.5">
                      <Badge variant="secondary" className="capitalize">
                        {j.workMode}
                      </Badge>
                    </td>
                    <td className="px-4 py-2.5">{j.contract}</td>
                    <td className="px-4 py-2.5 text-muted-foreground">
                      {formatDate(j.postedDate)}
                    </td>
                  </tr>
                ))}
              {jobItems.length === 0 && !loading && (
                <tr>
                  <td colSpan={6} className="p-10">
                    <EmptyState
                      icon={<Compass className="h-5 w-5" />}
                      title="No jobs match your filters"
                      description="Try removing one or two filters to see results."
                    />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

import type { Job } from "@/types";
function aggregate(jobs: Job[]) {
  const countBy = (key: keyof Job) => {
    const map = new Map<string, number>();
    for (const j of jobs) {
      const v = String((j as unknown as Record<string, unknown>)[key] ?? "—");
      map.set(v, (map.get(v) ?? 0) + 1);
    }
    return Array.from(map.entries())
      .map(([label, value]) => ({ label, value }))
      .sort((a, b) => b.value - a.value);
  };
  return {
    workModes: countBy("workMode"),
    categories: countBy("category"),
    contracts: countBy("contract"),
  };
}

function buildHeatmap(
  cells: Awaited<ReturnType<typeof jobsService.getHeatmap>>
): HeatmapDatum[] {
  const byCity = new Map<string, Map<string, number>>();
  for (const c of cells) {
    if (!byCity.has(c.city)) byCity.set(c.city, new Map());
    byCity.get(c.city)!.set(c.category, c.count);
  }
  return Array.from(byCity.entries()).map(([city, m]) => ({
    id: city,
    data: Array.from(m.entries()).map(([cat, v]) => ({ x: cat, y: v })),
  }));
}
