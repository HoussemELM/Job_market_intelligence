import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  Briefcase,
  Building2,
  Globe2,
  MapPin,
  Search,
  TrendingUp,
} from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { ChartContainer } from "@/components/charts/ChartContainer";
import { BarChart } from "@/components/charts/BarChart";
import { DonutChart } from "@/components/charts/DonutChart";
import { EmptyState } from "@/components/ui/empty-state";
import { useApi } from "@/hooks/useApi";
import { companiesService } from "@/services/companiesService";
import { formatCompact, formatPercent } from "@/utils/format";

export default function CompaniesPage() {
  const { data: companies, loading } = useApi(() => companiesService.list());
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    if (!companies) return [];
    if (!query) return companies;
    const q = query.toLowerCase();
    return companies.filter(
      (c) =>
        c.company.toLowerCase().includes(q) ||
        c.sector.toLowerCase().includes(q)
    );
  }, [companies, query]);

  const sectorMix = useMemo(() => {
    const map = new Map<string, number>();
    for (const c of companies ?? []) {
      map.set(c.sector, (map.get(c.sector) ?? 0) + c.openings);
    }
    return Array.from(map.entries()).map(([label, value]) => ({ label, value }));
  }, [companies]);

  const top10 = useMemo(
    () =>
      (companies ?? [])
        .slice()
        .sort((a, b) => b.openings - a.openings)
        .slice(0, 10),
    [companies]
  );

  return (
    <div className="space-y-6">
      <header>
        <Badge variant="secondary" className="mb-2">
          <Building2 className="h-3 w-3" /> Employers
        </Badge>
        <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
          Companies Hiring
        </h1>
        <p className="text-sm text-muted-foreground">
          Most active employers across the Algerian IT scene, by total open
          roles, sector and remote share.
        </p>
      </header>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <ChartContainer
          className="xl:col-span-2"
          title="Top hiring employers"
          description="Open positions per company"
          loading={loading}
          height={360}
        >
          <BarChart
            colored
            layout="vertical"
            data={top10.map((c) => ({ label: c.company, value: c.openings }))}
            valueFormatter={formatCompact}
          />
        </ChartContainer>
        <ChartContainer
          title="Sector mix"
          description="Where the demand comes from"
          loading={loading}
          height={360}
        >
          <DonutChart data={sectorMix} />
        </ChartContainer>
      </div>

      <Card variant="glass" className="p-4">
        <div className="flex items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-sm font-semibold">Company spotlight</h2>
            <p className="text-xs text-muted-foreground">
              Click filters above or search by name / sector.
            </p>
          </div>
          <div className="relative w-72 max-w-full">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search companies…"
              className="pl-8"
            />
          </div>
        </div>

        {filtered.length === 0 && !loading ? (
          <EmptyState
            icon={<Search className="h-5 w-5" />}
            title="No company matches your search"
            description="Try a different name or sector."
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {filtered.map((c, i) => (
              <CompanyCard key={c.company} c={c} index={i} />
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

function CompanyCard({
  c,
  index,
}: {
  c: Awaited<ReturnType<typeof companiesService.list>>[number];
  index: number;
}) {
  const initials = c.company
    .split(/\s+/)
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
  const intensityPct = Math.min(c.openings * 1.1, 100);

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.03 }}
    >
      <Card className="hover-lift group transition-colors">
        <CardContent className="p-5">
          <div className="flex items-start gap-3">
            <div className="h-11 w-11 rounded-lg bg-gradient-to-br from-primary/30 to-accent/30 grid place-items-center font-bold text-sm text-primary">
              {initials}
            </div>
            <div className="min-w-0 flex-1">
              <p className="font-semibold truncate">{c.company}</p>
              <p className="text-[11px] text-muted-foreground">{c.sector}</p>
            </div>
            <Badge variant="accent" className="font-mono">
              {c.openings}
            </Badge>
          </div>

          <div className="mt-4 space-y-2 text-xs">
            <div className="flex items-center justify-between text-muted-foreground">
              <span className="flex items-center gap-1.5">
                <Briefcase className="h-3 w-3" />
                Hiring intensity
              </span>
              <span className="text-foreground font-medium">
                {c.openings} openings
              </span>
            </div>
            <Progress value={intensityPct} className="h-1.5" />
            <div className="grid grid-cols-2 gap-2 pt-2">
              <div className="flex items-center gap-1.5 text-muted-foreground">
                <MapPin className="h-3 w-3" />
                <span>HQ city</span>
              </div>
              <span className="text-foreground/90 text-right">{c.topCity}</span>
              <div className="flex items-center gap-1.5 text-muted-foreground">
                <TrendingUp className="h-3 w-3" />
                <span>Top role</span>
              </div>
              <span className="text-foreground/90 text-right truncate">
                {c.topCategory}
              </span>
              <div className="flex items-center gap-1.5 text-muted-foreground">
                <Globe2 className="h-3 w-3" />
                <span>Remote share</span>
              </div>
              <span className="text-foreground/90 text-right">
                {formatPercent(c.remoteShare)}
              </span>
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
