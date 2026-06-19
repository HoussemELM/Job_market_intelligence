import { useMemo } from "react";
import { motion } from "framer-motion";
import { CalendarRange, TrendingUp } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/card";
import { ChartContainer } from "@/components/charts/ChartContainer";
import { AreaChart } from "@/components/charts/AreaChart";
import { LineChart } from "@/components/charts/LineChart";
import { useApi } from "@/hooks/useApi";
import { trendsService } from "@/services/trendsService";
import { formatCompact, formatDelta } from "@/utils/format";

export default function HiringTrendsPage() {
  const { data: trends, loading } = useApi(() => trendsService.list());

  const summary = useMemo(() => {
    if (!trends || trends.length < 2) return null;
    const last = trends[trends.length - 1];
    const prev = trends[trends.length - 2];
    const yearAgoIdx = Math.max(0, trends.length - 13);
    const yearAgo = trends[yearAgoIdx];
    return {
      lastMonth: last.jobs,
      monthlyDelta: ((last.jobs - prev.jobs) / prev.jobs) * 100,
      yoyDelta: ((last.jobs - yearAgo.jobs) / yearAgo.jobs) * 100,
      remoteShare: (last.remoteJobs / last.jobs) * 100,
    };
  }, [trends]);

  // Seasonal view (last 12 months aligned)
  const seasonal = useMemo(() => {
    if (!trends) return [];
    return trends.slice(-12).map((p) => ({
      month: p.month.slice(5),
      "Total jobs": p.jobs,
      "Remote-friendly": p.remoteJobs,
      "Unique companies": p.uniqueCompanies,
    }));
  }, [trends]);

  return (
    <div className="space-y-6">
      <header>
        <Badge variant="secondary" className="mb-2">
          <CalendarRange className="h-3 w-3" /> Time-series
        </Badge>
        <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
          Hiring Trends
        </h1>
        <p className="text-sm text-muted-foreground max-w-3xl">
          The Algerian IT job market has accelerated through 2025 and into
          early 2026, with a steady climb in monthly postings, more remote
          openings, and a widening pool of active employers.
        </p>
      </header>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <StatCard
          label="Latest month"
          value={summary?.lastMonth?.toLocaleString("en") ?? "—"}
          hint="jobs posted"
        />
        <StatCard
          label="Month-over-month"
          value={summary ? formatDelta(summary.monthlyDelta) : "—"}
          hint="vs previous month"
          positive={summary ? summary.monthlyDelta >= 0 : true}
        />
        <StatCard
          label="Year-over-year"
          value={summary ? formatDelta(summary.yoyDelta) : "—"}
          hint="growth vs 12 months ago"
          positive={summary ? summary.yoyDelta >= 0 : true}
        />
      </div>

      <ChartContainer
        title="Postings over time"
        description="Total and remote-friendly volume, monthly"
        loading={loading}
        height={360}
      >
        <AreaChart
          data={trends ?? []}
          xKey="month"
          stacked={false}
          series={[
            { key: "jobs", label: "Total jobs" },
            { key: "remoteJobs", label: "Remote-friendly" },
          ]}
          valueFormatter={formatCompact}
        />
      </ChartContainer>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <ChartContainer
          className="xl:col-span-2"
          title="Recent 12 months"
          description="Volume + breadth (unique employers)"
          loading={loading}
          height={320}
        >
          <LineChart
            data={seasonal}
            xKey="month"
            series={[
              { key: "Total jobs", label: "Total jobs" },
              { key: "Remote-friendly", label: "Remote" },
              { key: "Unique companies", label: "Unique employers" },
            ]}
            valueFormatter={formatCompact}
          />
        </ChartContainer>

        <Card variant="glass">
          <CardContent className="p-5 space-y-3">
            <motion.div
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.3 }}
            >
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-accent" />
                <h3 className="text-sm font-semibold">Seasonality signal</h3>
              </div>
              <p className="text-sm text-muted-foreground mt-2 leading-relaxed">
                Hiring softens between <span className="text-foreground/90">June</span>{" "}
                and <span className="text-foreground/90">August</span>, then
                rebounds sharply in autumn as ESNs onboard graduate cohorts and
                fiscal-year planning kicks in.
              </p>
              <p className="text-sm text-muted-foreground mt-2 leading-relaxed">
                The early-2026 surge is driven by <span className="text-foreground/90">cloud</span>{" "}
                and <span className="text-foreground/90">data</span> roles —
                two of the few categories where supply has historically lagged
                demand.
              </p>
            </motion.div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  hint,
  positive,
}: {
  label: string;
  value: string;
  hint: string;
  positive?: boolean;
}) {
  return (
    <Card variant="glass" className="p-5">
      <p className="text-xs uppercase tracking-wider text-muted-foreground">
        {label}
      </p>
      <p
        className={`mt-2 text-2xl font-semibold tabular-nums ${
          positive === false ? "text-rose-400" : ""
        }`}
      >
        {value}
      </p>
      <p className="mt-1 text-xs text-muted-foreground">{hint}</p>
    </Card>
  );
}
