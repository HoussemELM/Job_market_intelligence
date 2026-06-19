import { motion } from "framer-motion";
import { ArrowDown, ArrowRight, Sparkles, Telescope } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/button";
import { StorySection } from "@/components/storytelling/StorySection";
import { StatHighlight } from "@/components/storytelling/StatHighlight";
import { ChartContainer } from "@/components/charts/ChartContainer";
import { AreaChart } from "@/components/charts/AreaChart";
import { BarChart } from "@/components/charts/BarChart";
import { DonutChart } from "@/components/charts/DonutChart";
import { useApi } from "@/hooks/useApi";
import { trendsService } from "@/services/trendsService";
import { locationsService } from "@/services/locationsService";
import { skillsService } from "@/services/skillsService";
import { jobsService } from "@/services/jobsService";

export default function StorytellingPage() {
  const { data: trends } = useApi(() => trendsService.list());
  const { data: cities } = useApi(() => locationsService.list());
  const { data: skills } = useApi(() => skillsService.list());
  const { data: cats } = useApi(() => jobsService.getCategories());

  return (
    <div className="-mt-2">
      {/* Cover */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="relative overflow-hidden rounded-3xl border border-border/60 bg-gradient-to-br from-card via-card to-primary/10 p-8 md:p-14 mb-6"
      >
        <div className="absolute -top-32 -right-20 h-80 w-80 rounded-full bg-primary/15 blur-3xl" />
        <div className="absolute -bottom-20 -left-10 h-60 w-60 rounded-full bg-accent/15 blur-3xl" />
        <div className="relative max-w-3xl">
          <Badge variant="accent" className="mb-4">
            <Telescope className="h-3 w-3" /> Story · The Algerian IT market
          </Badge>
          <h1 className="text-4xl md:text-6xl font-bold tracking-tight leading-tight">
            The story of{" "}
            <span className="text-gradient">Algeria's IT job market</span>
          </h1>
          <p className="mt-5 text-lg text-muted-foreground max-w-2xl leading-relaxed">
            Five chapters drawn from scraped job postings — where the jobs
            concentrate, what skills employers chase, and what the next year
            of hiring might look like.
          </p>
          <div className="mt-6 flex gap-3 flex-wrap">
            <Button size="lg" variant="gradient">
              <Sparkles className="h-4 w-4" />
              Start reading
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link to="/assistant">
                Ask the assistant <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>
          <motion.div
            animate={{ y: [0, 8, 0] }}
            transition={{ repeat: Infinity, duration: 2 }}
            className="mt-10 inline-flex items-center gap-2 text-xs text-muted-foreground"
          >
            <ArrowDown className="h-3 w-3" /> Scroll to begin
          </motion.div>
        </div>
      </motion.section>

      {/* Chapter 1 — state of the market */}
      <StorySection
        number="01"
        eyebrow="State of the market"
        title="An IT market in steady acceleration"
        body={
          <>
            <p>
              Across 2025 and into early 2026, the Algerian IT job market
              has grown month after month. Postings climbed from{" "}
              <span className="text-foreground font-medium">~180/month</span>{" "}
              at the start of the period to over{" "}
              <span className="text-foreground font-medium">430/month</span>{" "}
              today — a structural step-up, not a seasonal spike.
            </p>
            <p>
              Three forces are at work: maturing local tech employers (Yassir,
              Temtem, Wassla), ESN intermediaries delivering work for foreign
              clients, and a gradual digitisation push from banks and telecoms.
            </p>
          </>
        }
        visual={
          <ChartContainer title="Hiring volume" description="Monthly job postings" height={300}>
            <AreaChart
              data={trends ?? []}
              xKey="month"
              series={[{ key: "jobs", label: "Postings" }]}
            />
          </ChartContainer>
        }
      />

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 my-8">
        <StatHighlight value="2,234" label="IT roles indexed (last 12 months)" tone="neutral" />
        <StatHighlight value="+17%" label="Growth vs previous quarter" tone="positive" />
        <StatHighlight value="32%" label="Remote-friendly postings" tone="positive" />
      </div>

      {/* Chapter 2 — geography */}
      <StorySection
        number="02"
        eyebrow="Where the jobs concentrate"
        title="Alger captures most of the market — but not all of it"
        align="right"
        body={
          <>
            <p>
              <span className="text-foreground font-medium">61%</span> of all
              postings sit inside the Alger wilaya, with Oran a distant second.
              That concentration mirrors the geography of capital, ESN
              headquarters, and elite engineering programs.
            </p>
            <p>
              The most interesting story is at the long tail: smaller wilayas
              like Tizi Ouzou, Annaba, and Bejaia are quietly building niche
              clusters — AI, DevOps, and web respectively — that punch above
              their hiring weight.
            </p>
          </>
        }
        visual={
          <ChartContainer title="Top hiring wilayas" height={320}>
            <BarChart
              layout="vertical"
              colored
              data={(cities ?? [])
                .slice(0, 8)
                .map((c) => ({ label: c.wilaya, value: c.count }))}
            />
          </ChartContainer>
        }
      />

      {/* Chapter 3 — skills */}
      <StorySection
        number="03"
        eyebrow="Skills employers want"
        title="The stack is more diverse than you'd think"
        body={
          <>
            <p>
              JavaScript and Python lead by a clear margin, but the next layer
              is unusually broad: Java, .NET, PHP, and Flutter all hold strong
              ground. Algerian employers are still investing across web,
              mobile, and enterprise — not just chasing the latest frameworks.
            </p>
            <p>
              The cloud cluster (Docker, Kubernetes, AWS) is the fastest
              riser outside of AI — a sign that infrastructure expertise is
              becoming table-stakes for senior engineering roles.
            </p>
          </>
        }
        visual={
          <ChartContainer title="Skill mentions" height={320}>
            <BarChart
              layout="vertical"
              colored
              data={(skills ?? [])
                .sort((a, b) => b.count - a.count)
                .slice(0, 8)
                .map((s) => ({ label: s.skill, value: s.count }))}
            />
          </ChartContainer>
        }
      />

      {/* Chapter 4 — emerging tech */}
      <StorySection
        number="04"
        eyebrow="Emerging technologies"
        title="AI is small in volume — but moving fastest"
        align="right"
        body={
          <>
            <p>
              Data & AI represents under 10% of all postings today, but it's
              the fastest-growing category we measure (+48% year-over-year).
              Python, Pandas, PyTorch, and TensorFlow are the four
              fastest-rising skills across the entire dataset.
            </p>
            <p>
              Two patterns drive the surge: ESN partners delivering ML work
              for European and Gulf clients, and a small but visible wave of
              local startups building applied-AI products in education,
              fintech, and logistics.
            </p>
          </>
        }
        visual={
          <ChartContainer title="Category mix" height={320}>
            <DonutChart
              data={(cats ?? []).map((c) => ({ label: c.category, value: c.count }))}
            />
          </ChartContainer>
        }
      />

      {/* Chapter 5 — takeaways */}
      <StorySection
        number="05"
        eyebrow="Key takeaways"
        title="What this all means for 2026"
        body={
          <>
            <p>
              The Algerian IT market is no longer just a consumer of
              outsourced web work. Native tech employers are scaling, cloud
              and data are the new entry points to seniority, and the remote
              workforce is, for the first time, structurally meaningful.
            </p>
            <p>
              Three things to watch in the next 12 months: salary transparency
              (currently a 9% disclosure rate), the rise of local AI
              startups, and whether the gap between Alger and the rest of the
              country narrows as remote-friendly hiring continues to grow.
            </p>
          </>
        }
        visual={
          <div className="grid grid-cols-2 gap-3">
            <StatHighlight value="+48%" label="AI roles YoY" tone="positive" />
            <StatHighlight value="32%" label="remote share" tone="positive" />
            <StatHighlight value="61%" label="of jobs in Alger" tone="neutral" />
            <StatHighlight value="8.7%" label="disclose salary" tone="warning" />
          </div>
        }
      />

      {/* Outro CTA */}
      <motion.section
        initial={{ opacity: 0, y: 8 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        className="my-12 rounded-3xl border border-border/60 bg-gradient-to-br from-primary/15 via-card to-accent/10 p-10 text-center"
      >
        <Sparkles className="h-6 w-6 mx-auto text-accent" />
        <h2 className="mt-3 text-2xl md:text-3xl font-bold tracking-tight">
          Want to ask the data yourself?
        </h2>
        <p className="mt-2 text-sm text-muted-foreground max-w-xl mx-auto">
          The DZ.IT Assistant can answer free-form questions about salaries,
          skills, companies, and trends — using the same dataset.
        </p>
        <Button asChild size="lg" variant="gradient" className="mt-6">
          <Link to="/assistant">
            Open the assistant <ArrowRight className="h-4 w-4" />
          </Link>
        </Button>
      </motion.section>
    </div>
  );
}
