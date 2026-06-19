import {
  CheckCircle2,
  Database,
  ExternalLink,
  FileJson,
  GitBranch,
  Layers,
  Server,
  Wand2,
} from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/card";

const SOURCES = [
  { name: "Emploitic", desc: "Primary jobs board for Algeria", coverage: "~38%" },
  { name: "LinkedIn", desc: "Public IT roles tagged Algeria", coverage: "~24%" },
  { name: "Telegram channels", desc: "Curated tech-jobs broadcasts", coverage: "~16%" },
  { name: "Ouedkniss", desc: "Classifieds — IT section", coverage: "~12%" },
  { name: "Rekrute", desc: "MENA cross-listings", coverage: "~10%" },
];

const PIPELINE = [
  { icon: Database, title: "Scrape", body: "Per-source crawlers run on a daily schedule, respecting rate limits and robots.txt." },
  { icon: Layers,  title: "Clean",  body: "De-duplication on title+company+wilaya hash, language normalisation (FR/AR/EN)." },
  { icon: Wand2,   title: "Enrich", body: "Title normalisation, skill extraction, city/region tagging, experience inference." },
  { icon: FileJson, title: "Aggregate", body: "EDA notebook produces compact JSON aggregates the dashboard consumes." },
  { icon: Server,  title: "Serve",   body: "FastAPI/Flask exposes typed endpoints — currently mocked in the frontend." },
];

export default function AboutDatasetPage() {
  return (
    <div className="space-y-6">
      <header>
        <Badge variant="secondary" className="mb-2">
          <Database className="h-3 w-3" /> Methodology
        </Badge>
        <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
          About the dataset
        </h1>
        <p className="text-sm text-muted-foreground max-w-3xl">
          The dashboard is built on a deduplicated dataset of Algerian IT job
          postings collected across the major Algerian and MENA listing
          surfaces. This page documents sources, pipeline, fields, and
          known limitations.
        </p>
      </header>

      <Card variant="glass" className="p-5">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Stat label="Total postings indexed" value="2,234" />
          <Stat label="Unique employers" value="412" />
          <Stat label="Wilayas covered" value="18 / 58" />
          <Stat label="Schema fields" value="14" />
        </div>
      </Card>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card variant="glass" className="xl:col-span-2">
          <CardContent className="p-5">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-3">
              Pipeline
            </h2>
            <div className="space-y-3">
              {PIPELINE.map((step, i) => (
                <div
                  key={step.title}
                  className="flex gap-3 rounded-lg border border-border/40 bg-card/40 p-3"
                >
                  <div className="grid place-items-center h-9 w-9 rounded-lg bg-primary/10 text-primary shrink-0">
                    <step.icon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-baseline gap-2">
                      <span className="text-[10px] font-mono text-muted-foreground">
                        {String(i + 1).padStart(2, "0")}
                      </span>
                      <p className="text-sm font-semibold">{step.title}</p>
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">
                      {step.body}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card variant="glass">
          <CardContent className="p-5">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-3">
              Sources
            </h2>
            <ul className="space-y-2">
              {SOURCES.map((s) => (
                <li key={s.name} className="rounded-lg border border-border/40 bg-card/40 p-3">
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-semibold">{s.name}</p>
                    <Badge variant="muted" className="font-mono">
                      {s.coverage}
                    </Badge>
                  </div>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {s.desc}
                  </p>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>

      <Card variant="glass">
        <CardContent className="p-5 space-y-3">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Schema
          </h2>
          <p className="text-xs text-muted-foreground">
            Each posting is represented as a typed record. Backend API will
            mirror this shape exactly so the dashboard can switch from mock to
            real data with zero refactor.
          </p>
          <pre className="rounded-lg border border-border/60 bg-card/70 p-4 text-[11px] font-mono overflow-x-auto">
{`interface Job {
  id: string;
  title: string;
  category: JobCategory;
  company: string;
  wilaya: string;
  workMode: "onsite" | "remote" | "hybrid";
  contract: "CDI" | "CDD" | "Stage" | "Freelance" | "Alternance";
  experience: "Junior" | "Mid" | "Senior" | "Lead";
  experienceYears: number | null;
  skills: string[];
  description: string;
  source: string;
  url: string | null;
  postedDate: string;            // ISO
  salaryMin?: number | null;     // DZD
  salaryMax?: number | null;
}`}
          </pre>
        </CardContent>
      </Card>

      <Card variant="glass">
        <CardContent className="p-5 space-y-2">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Known limitations
          </h2>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li className="flex gap-2">
              <CheckCircle2 className="h-4 w-4 text-amber-500 shrink-0 mt-0.5" />
              <span>
                Salary fields are sparse (~9% coverage). Use distributions as
                directional benchmarks.
              </span>
            </li>
            <li className="flex gap-2">
              <CheckCircle2 className="h-4 w-4 text-amber-500 shrink-0 mt-0.5" />
              <span>
                Title normalisation maps ~85% of titles; the remainder fall under
                "Other".
              </span>
            </li>
            <li className="flex gap-2">
              <CheckCircle2 className="h-4 w-4 text-amber-500 shrink-0 mt-0.5" />
              <span>
                Coverage skews toward Alger, Oran and Constantine — small wilayas
                may be under-represented.
              </span>
            </li>
          </ul>
          <div className="pt-2">
            <a
              href="https://github.com/"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
            >
              <GitBranch className="h-3 w-3" />
              View pipeline source
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-[10px] uppercase tracking-wider text-muted-foreground">
        {label}
      </p>
      <p className="mt-1 text-xl font-semibold tabular-nums">{value}</p>
    </div>
  );
}
