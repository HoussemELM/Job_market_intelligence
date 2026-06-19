import { motion } from "framer-motion";
import { Info, Wallet } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/card";
import { ChartContainer } from "@/components/charts/ChartContainer";
import { BoxPlot } from "@/components/charts/BoxPlot";
import { BarChart } from "@/components/charts/BarChart";
import { EmptyState } from "@/components/ui/empty-state";
import { useApi } from "@/hooks/useApi";
import { salaryService } from "@/services/salaryService";
import { formatCurrencyDZD } from "@/utils/format";

export default function SalaryInsightsPage() {
  const { data: ranges, loading } = useApi(() => salaryService.ranges());
  const { data: byExp, loading: expLoading } = useApi(() =>
    salaryService.byExperience()
  );

  if (!salaryService.available) {
    return (
      <div className="space-y-6">
        <header>
          <Badge variant="secondary" className="mb-2">
            <Wallet className="h-3 w-3" /> Salary
          </Badge>
          <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
            Salary Insights
          </h1>
          <p className="text-sm text-muted-foreground">
            Compensation data isn't published yet on this dataset.
          </p>
        </header>
        <EmptyState
          icon={<Wallet className="h-5 w-5" />}
          title="Salary data is not yet available"
          description="Fewer than 9% of Algerian IT listings publish a salary. We're working on a community-sourced salary panel — check back soon."
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <header>
        <Badge variant="secondary" className="mb-2">
          <Wallet className="h-3 w-3" /> Compensation
        </Badge>
        <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
          Salary Insights
        </h1>
        <p className="text-sm text-muted-foreground max-w-3xl">
          Indicative monthly salary ranges (DZD) by role and experience. Sample
          sizes vary widely — salaries are an under-reported field in Algerian
          job listings, so these distributions are derived from community
          surveys and selective disclosure.
        </p>
      </header>

      <motion.div
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
      >
        <Card variant="glass" className="p-4 border-amber-500/30 bg-amber-500/5">
          <div className="flex gap-3">
            <Info className="h-5 w-5 text-amber-500 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-semibold">Read with care</p>
              <p className="text-xs text-muted-foreground mt-1 max-w-3xl">
                Only ~8.7% of listings disclosed salary. Use these ranges as a
                directional benchmark — they describe what employers
                <em> advertise</em>, not necessarily what they
                <em> pay</em>. Senior salaries trend higher in fintech and
                cloud-heavy ESN contracts.
              </p>
            </div>
          </div>
        </Card>
      </motion.div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <ChartContainer
          className="xl:col-span-2"
          title="Salary distribution by role"
          description="Box-plot: P25 → Median → P75 with min/max whiskers"
          loading={loading}
          height={420}
        >
          {ranges && (
            <BoxPlot
              data={ranges.map((r) => ({
                label: r.role,
                min: r.min,
                p25: r.p25,
                median: r.median,
                p75: r.p75,
                max: r.max,
                sample: r.sampleSize,
              }))}
            />
          )}
        </ChartContainer>

        <ChartContainer
          title="Median by experience"
          description="DZD / month"
          loading={expLoading}
          height={420}
        >
          {byExp && (
            <BarChart
              colored
              data={byExp.map((b) => ({
                label: b.experience,
                value: b.median,
              }))}
              valueFormatter={formatCurrencyDZD}
            />
          )}
        </ChartContainer>
      </div>

      <Card variant="glass">
        <CardContent className="p-5 space-y-2">
          <h3 className="text-sm font-semibold">How to read this</h3>
          <p className="text-sm text-muted-foreground leading-relaxed">
            The <span className="text-foreground font-medium">median</span>{" "}
            line inside each bar separates the lower and upper halves of
            observed offers. The colored bar covers the{" "}
            <span className="text-foreground font-medium">P25 → P75 range</span>
            : half of all observed offers fall inside it. The
            <span className="text-foreground font-medium"> whiskers</span> mark
            the minimum and maximum observed values, which can be outliers.
            <br />
            Data & AI and DevOps tend to sit at the top end of the
            distribution; QA and IT Support roles cluster at the bottom.
            Sample sizes (n=…) are shown next to each role so you can weight
            the figures accordingly.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
