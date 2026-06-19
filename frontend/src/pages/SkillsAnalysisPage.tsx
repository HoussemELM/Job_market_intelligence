import { useMemo, useState } from "react";
import { ArrowUpRight, Sparkles, TrendingUp } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ChartContainer } from "@/components/charts/ChartContainer";
import { BarChart } from "@/components/charts/BarChart";
import { RadarChart } from "@/components/charts/RadarChart";
import { TreemapChart } from "@/components/charts/TreemapChart";
import { useApi } from "@/hooks/useApi";
import { skillsService } from "@/services/skillsService";
import type { SkillStat } from "@/types";
import { formatCompact, formatDelta } from "@/utils/format";

const GROUPS: SkillStat["group"][] = [
  "Web",
  "Cloud",
  "AI",
  "Data",
  "Mobile",
  "Security",
  "Languages",
  "Tools",
];

export default function SkillsAnalysisPage() {
  const { data: skills, loading } = useApi(() => skillsService.list());
  const [activeGroup, setActiveGroup] = useState<SkillStat["group"] | "All">("All");

  const filtered = useMemo(() => {
    if (!skills) return [];
    return activeGroup === "All"
      ? skills
      : skills.filter((s) => s.group === activeGroup);
  }, [skills, activeGroup]);

  const top10 = useMemo(
    () =>
      (filtered ?? [])
        .slice()
        .sort((a, b) => b.count - a.count)
        .slice(0, 10),
    [filtered]
  );

  const fastestGrowing = useMemo(
    () =>
      (skills ?? [])
        .slice()
        .sort((a, b) => b.growth - a.growth)
        .slice(0, 8),
    [skills]
  );

  const radar = useMemo(() => {
    const map = new Map<string, number>();
    for (const s of skills ?? []) {
      map.set(s.group, (map.get(s.group) ?? 0) + s.count);
    }
    return GROUPS.map((g) => ({ subject: g, value: map.get(g) ?? 0 }));
  }, [skills]);

  const treemap = useMemo(
    () => (skills ?? []).map((s) => ({ name: s.skill, value: s.count, group: s.group })),
    [skills]
  );

  return (
    <div className="space-y-6">
      <header>
        <Badge variant="secondary" className="mb-2">
          <Sparkles className="h-3 w-3" /> Skills intelligence
        </Badge>
        <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
          Skills Analysis
        </h1>
        <p className="text-sm text-muted-foreground">
          What technologies do Algerian employers actually ask for?{" "}
          <span className="text-foreground/80">JavaScript</span> and{" "}
          <span className="text-foreground/80">React</span> dominate web roles,
          while <span className="text-foreground/80">PyTorch</span> and{" "}
          <span className="text-foreground/80">Kubernetes</span> grow fastest.
        </p>
      </header>

      <Tabs value={activeGroup} onValueChange={(v) => setActiveGroup(v as never)}>
        <TabsList className="flex-wrap h-auto">
          <TabsTrigger value="All">All</TabsTrigger>
          {GROUPS.map((g) => (
            <TabsTrigger key={g} value={g}>
              {g}
            </TabsTrigger>
          ))}
        </TabsList>

        <TabsContent value={activeGroup} className="mt-6 space-y-6">
          <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
            <ChartContainer
              className="xl:col-span-2"
              title="Top skills"
              description={
                activeGroup === "All"
                  ? "Most demanded technologies overall"
                  : `Top demand in ${activeGroup}`
              }
              loading={loading}
              height={380}
            >
              <BarChart
                colored
                layout="vertical"
                data={top10.map((s) => ({ label: s.skill, value: s.count }))}
                valueFormatter={formatCompact}
              />
            </ChartContainer>

            <ChartContainer
              title="Demand by domain"
              description="Aggregate mentions per skill family"
              loading={loading}
              height={380}
            >
              <RadarChart
                data={radar}
                color="hsl(var(--chart-2))"
              />
            </ChartContainer>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
            <ChartContainer
              className="xl:col-span-2"
              title="Skill landscape — treemap"
              description="Area proportional to number of mentions"
              loading={loading}
              height={420}
            >
              <TreemapChart data={treemap} />
            </ChartContainer>

            <Card variant="glass">
              <CardContent className="p-5 space-y-3">
                <div className="flex items-center gap-2">
                  <TrendingUp className="h-4 w-4 text-accent" />
                  <h3 className="text-sm font-semibold">Fastest growing skills</h3>
                </div>
                <p className="text-xs text-muted-foreground">
                  Year-over-year growth based on monthly counts.
                </p>
                <div className="space-y-2.5 pt-2">
                  {fastestGrowing.map((s, i) => (
                    <div
                      key={s.skill}
                      className="flex items-center gap-3 rounded-lg border border-border/40 bg-card/40 px-3 py-2"
                    >
                      <span className="text-[10px] font-bold w-5 text-muted-foreground">
                        {String(i + 1).padStart(2, "0")}
                      </span>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium truncate">{s.skill}</p>
                        <p className="text-[10px] text-muted-foreground">
                          {s.group} · {s.count} mentions
                        </p>
                      </div>
                      <Badge
                        variant={s.growth >= 0 ? "success" : "destructive"}
                        className="font-mono"
                      >
                        <ArrowUpRight className="h-3 w-3" />
                        {formatDelta(s.growth * 100)}
                      </Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          <Card variant="glass" className="p-5">
            <div className="flex items-center gap-2 mb-2">
              <Sparkles className="h-4 w-4 text-primary" />
              <h3 className="text-sm font-semibold">Narrative insight</h3>
            </div>
            <p className="text-sm text-muted-foreground leading-relaxed">
              <span className="text-foreground font-medium">JavaScript and React</span>{" "}
              continue to dominate web-related opportunities in Algeria,
              appearing together in roughly half of all frontend listings.
              On the backend, <span className="text-foreground font-medium">Java + Spring Boot</span>{" "}
              and <span className="text-foreground font-medium">Node.js</span> share the lead, with{" "}
              <span className="text-foreground font-medium">.NET</span> still strong in banking and
              public-sector ESN contracts. The Cloud cluster
              (Docker, Kubernetes, AWS) is the fastest-rising skill family
              outside of AI — a clear signal that infrastructure expertise is
              now table-stakes for senior engineering roles.
            </p>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
