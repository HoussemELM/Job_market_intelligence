import { motion } from "framer-motion";
import {
  ArrowRight, Briefcase, Building2, Cpu, Globe, MapPin, Sparkles, TrendingUp,
} from "lucide-react";
import { Link } from "react-router-dom";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { KpiCard } from "@/components/charts/KpiCard";
import { ChartContainer } from "@/components/charts/ChartContainer";
import { AreaChart } from "@/components/charts/AreaChart";
import { BarChart } from "@/components/charts/BarChart";
import { DonutChart } from "@/components/charts/DonutChart";
import { useApi } from "@/hooks/useApi";
import { jobsService } from "@/services/jobsService";
import { trendsService } from "@/services/trendsService";
import { skillsService } from "@/services/skillsService";
import { locationsService } from "@/services/locationsService";
import { insightsService } from "@/services/insightsService";
import { formatCompact, formatPercent } from "@/utils/format";
import type { KpiSummary, StoryInsight } from "@/types";

export default function DashboardPage() {
  const { data: kpi, loading: kpiLoading } = useApi(() => jobsService.getKpiSummary());
  const { data: cats, loading: catsLoading } = useApi(() => jobsService.getCategories());
  const { data: trends, loading: trendsLoading } = useApi(() => trendsService.list());
  const { data: skills, loading: skillsLoading } = useApi(() => skillsService.list());
  const { data: cities, loading: citiesLoading } = useApi(() => locationsService.list());
  const { data: insights, loading: insightsLoading } = useApi(() => insightsService.list());

  return (
    <div className="space-y-8">
      <Hero kpi={kpi} loading={kpiLoading} />

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard label="Total IT jobs" value={kpi?.totalJobs ?? 0} delta={kpi?.growthRate}
          icon={Briefcase} hint="vs previous period" accent="primary" loading={kpiLoading} />
        <KpiCard label="Active employers" value={kpi?.totalCompanies ?? 0} delta={6.4}
          icon={Building2} hint="unique companies" accent="accent" loading={kpiLoading} />
        <KpiCard label="Top city" value={kpi?.topCity ?? ""} displayValue={kpi?.topCity}
          icon={MapPin} hint={`${formatPercent(0.61)} of postings`} accent="violet" loading={kpiLoading} />
        <KpiCard label="Most demanded skill" value={kpi?.topSkill ?? ""} displayValue={kpi?.topSkill}
          icon={Cpu} hint={`${skills?.[0]?.count ?? 0} mentions`} accent="amber"
          loading={kpiLoading || skillsLoading} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <ChartContainer className="xl:col-span-2" title="Hiring trend"
          description="Monthly job postings — total vs remote-friendly"
          loading={trendsLoading} height={320}
          action={
            <Button asChild size="sm" variant="ghost">
              <Link to="/trends">Explore <ArrowRight className="h-3.5 w-3.5" /></Link>
            </Button>
          }
        >
          <AreaChart data={trends ?? []} xKey="month" series={[
              { key: "jobs", label: "Total jobs" },
              { key: "remoteJobs", label: "Remote-friendly" },
            ]} valueFormatter={formatCompact} />
        </ChartContainer>

        <ChartContainer title="Category mix"
          description="Share of postings by IT category" loading={catsLoading} height={320}>
          <DonutChart
            data={(cats ?? []).map((c) => ({ label: c.category, value: c.count }))}
            centerLabel="total roles"
            centerValue={formatCompact(kpi?.totalJobs ?? 0)} />
        </ChartContainer>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <ChartContainer title="Top hiring cities"
          description="Postings per wilaya — top 8" loading={citiesLoading} height={320}
          action={
            <Button asChild size="sm" variant="ghost">
              <Link to="/locations">Map view <ArrowRight className="h-3.5 w-3.5" /></Link>
            </Button>
          }
        >
          <BarChart layout="vertical" colored valueFormatter={formatCompact}
            data={(cities ?? []).slice(0, 8).map((c) => ({ label: c.wilaya, value: c.count }))} />
        </ChartContainer>

        <ChartContainer title="Most demanded skills"
          description="Top 10 by mentions in scraped listings" loading={skillsLoading} height={320}
          action={
            <Button asChild size="sm" variant="ghost">
              <Link to="/skills">Skill explorer <ArrowRight className="h-3.5 w-3.5" /></Link>
            </Button>
          }
        >
          <BarChart layout="vertical" color="hsl(var(--chart-2))" valueFormatter={formatCompact}
            data={(skills ?? []).slice().sort((a, b) => b.count - a.count).slice(0, 10)
              .map((s) => ({ label: s.skill, value: s.count }))} />
        </ChartContainer>
      </div>

      <InsightsStrip loading={insightsLoading} insights={insights ?? []} />
    </div>
  );
}

function Hero({ kpi, loading }: { kpi: KpiSummary | null; loading: boolean }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="relative overflow-hidden rounded-2xl border border-border/60 bg-gradient-to-br from-card via-card to-primary/5 p-6 md:p-8"
    >
      <div className="absolute -top-20 -right-20 h-64 w-64 rounded-full bg-primary/20 blur-3xl pointer-events-none" />
      <div className="absolute top-20 -left-10 h-40 w-40 rounded-full bg-accent/15 blur-3xl pointer-events-none" />
      <div className="relative flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
        <div className="max-w-2xl">
          <div className="inline-flex items-center gap-2 mb-3">
            <Badge variant="accent" className="bg-accent/15 border-accent/30">
              <Sparkles className="h-3 w-3" />
              Live snapshot · Q2 2026
            </Badge>
          </div>
          <h1 className="text-3xl md:text-4xl font-bold tracking-tight">
            <span className="text-gradient">Algerian IT Jobs</span>{" "}
            <span className="text-foreground">Market Intelligence</span>
          </h1>
          <p className="mt-3 text-sm md:text-base text-muted-foreground leading-relaxed">
            An exploratory data product over thousands of IT job postings scraped from
            Emploitic, LinkedIn, Telegram channels and Ouedkniss. Track demand by skill,
            follow city-level hiring, and explore the narrative behind the numbers.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button asChild variant="gradient" size="lg">
              <Link to="/storytelling"><Sparkles className="h-4 w-4" />Read the story</Link>
            </Button>
            <Button asChild variant="outline" size="lg">
              <Link to="/market"><Globe className="h-4 w-4" />Explore market data</Link>
            </Button>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3 lg:max-w-md w-full">
          {[
            { label: "remote-friendly", value: kpi ? formatPercent(kpi.remotePct) : "—", icon: Globe },
            { label: "jobs (30d)", value: kpi ? formatCompact(kpi.jobsLast30Days) : "—", icon: TrendingUp },
            { label: "skills/role", value: kpi ? kpi.avgSkillsPerJob.toFixed(1) : "—", icon: Sparkles },
          ].map((s) => (
            <Card key={s.label} variant="glass" className="p-3">
              <s.icon className="h-3.5 w-3.5 text-accent mb-2" />
              <p className="text-lg font-semibold tabular-nums">{loading ? "—" : s.value}</p>
              <p className="text-[10px] uppercase tracking-wider text-muted-foreground">{s.label}</p>
            </Card>
          ))}
        </div>
      </div>
    </motion.div>
  );
}

function InsightsStrip({ insights, loading }: { insights: StoryInsight[]; loading: boolean }) {
  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Headline insights
          </h2>
          <p className="text-xs text-muted-foreground/80">Hand-curated from the latest EDA pass</p>
        </div>
        <Button asChild variant="link" size="sm" className="text-xs">
          <Link to="/storytelling">See full narrative <ArrowRight className="h-3 w-3" /></Link>
        </Button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {loading ? (
          Array.from({ length: 3 }).map((_, i) => (
            <Card key={i} className="p-4 h-32"><div className="skeleton h-full w-full" /></Card>
          ))
        ) : (
          insights.slice(0, 3).map((insight) => (
            <Card key={insight.id} variant="glass" className="p-4">
              <CardContent className="p-0">
                {insight.metric && (
                  <p className="text-2xl font-bold text-gradient tabular-nums">
                    {insight.metric.value}
                  </p>
                )}
                <p className="mt-1 text-sm font-semibold">{insight.title}</p>
                <p className="mt-1 text-xs text-muted-foreground line-clamp-3">{insight.body}</p>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
