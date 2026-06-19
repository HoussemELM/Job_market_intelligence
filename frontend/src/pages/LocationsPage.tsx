import { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import { ComposableMap, Geographies, Geography, type ProjectionFunction } from "react-simple-maps";
import { ResponsiveTreeMap } from "@nivo/treemap";
import { geoMercator } from "d3-geo";
import { scaleThreshold } from "d3-scale";
import {
  ArrowUpRight,
  MapPin,
  TrendingUp,
  Building2,
  Compass,
  Target,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/card";
import { ChartContainer } from "@/components/charts/ChartContainer";
import { BarChart } from "@/components/charts/BarChart";
import { useApi } from "@/hooks/useApi";
import { locationsService } from "@/services/locationsService";
import { formatCompact, formatDelta } from "@/utils/format";
import { cn } from "@/lib/utils";

/* ───────────────────────────────────────────────────────────────────────────
 * Locations page — geographic intelligence on Algerian IT hiring.
 *
 * The map is rendered with react-simple-maps on top of the canonical
 * `all-wilayas.geojson` from fr33dz/Algeria-geojson (58 polygons, the
 * official administrative subdivision of Algeria). The GeoJSON ships
 * under public/algeria-wilayas.geojson — run `npm run download-geo`
 * once to download it (or grab the file manually from the README).
 * ──────────────────────────────────────────────────────────────────────── */

const GEO_URL = "/algeria-wilayas.geojson";

/** Wilaya names in the GeoJSON come in French (e.g., "Tizi Ouzou", "Béjaïa"
 *  with accents). Map them to the canonical names our backend uses so the
 *  data join works. */
const GEO_NAME_TO_CANONICAL: Record<string, string> = {
  "Alger": "Alger",
  "Oran": "Oran",
  "Constantine": "Constantine",
  "Annaba": "Annaba",
  "Sétif": "Setif",
  "Setif": "Setif",
  "Blida": "Blida",
  "Tizi Ouzou": "Tizi Ouzou",
  "Tizi-Ouzou": "Tizi Ouzou",
  "Béjaïa": "Bejaia",
  "Béjaia": "Bejaia",
  "Bejaia": "Bejaia",
  "Tlemcen": "Tlemcen",
  "Batna": "Batna",
  "Sidi Bel Abbès": "Sidi Bel Abbes",
  "Sidi Bel Abbes": "Sidi Bel Abbes",
  "Mostaganem": "Mostaganem",
  "Boumerdès": "Boumerdes",
  "Boumerdes": "Boumerdes",
  "Ghardaïa": "Ghardaia",
  "Ghardaia": "Ghardaia",
  "Ouargla": "Ouargla",
  "Biskra": "Biskra",
  "El Oued": "El Oued",
  "El-Oued": "El Oued",
  "Béchar": "Bechar",
  "Bechar": "Bechar",
  "Adrar": "Adrar",
  "Tamanrasset": "Tamanrasset",
  "Djelfa": "Djelfa",
  "Tipaza": "Tipaza",
  "Mascara": "Mascara",
  "Saïda": "Saida",
  "Saida": "Saida",
  "Bouira": "Bouira",
  "Médéa": "Medea",
  "Medea": "Medea",
  "Chlef": "Chlef",
  "M'Sila": "M'Sila",
  "Msila": "M'Sila",
  "Jijel": "Jijel",
  "Skikda": "Skikda",
  "Guelma": "Guelma",
  "El Tarf": "El Tarf",
  "El-Tarf": "El Tarf",
  "Tarf": "El Tarf",
  "Souk Ahras": "Souk Ahras",
  "Souk-Ahras": "Souk Ahras",
  "Tébessa": "Tebessa",
  "Tebessa": "Tebessa",
  "Khenchela": "Khenchela",
  "Oum El Bouaghi": "Oum El Bouaghi",
  "Oum-El-Bouaghi": "Oum El Bouaghi",
  "Mila": "Mila",
  "Bordj Bou Arréridj": "Bordj Bou Arreridj",
  "Bordj Bou Arreridj": "Bordj Bou Arreridj",
  "Aïn Defla": "Ain Defla",
  "Ain Defla": "Ain Defla",
  "Aïn Témouchent": "Ain Temouchent",
  "Ain Temouchent": "Ain Temouchent",
  "Naâma": "Naama",
  "Naama": "Naama",
  "El Bayadh": "El Bayadh",
  "Tiaret": "Tiaret",
  "Tissemsilt": "Tissemsilt",
  "Laghouat": "Laghouat",
  "Relizane": "Relizane",
  "Illizi": "Illizi",
  "Tindouf": "Tindouf",
  // Newly created wilayas (2019 administrative reform) — present in fr33dz file
  "Timimoun": "Timimoun",
  "Bordj Badji Mokhtar": "Bordj Badji Mokhtar",
  "Ouled Djellal": "Ouled Djellal",
  "Béni Abbès": "Beni Abbes",
  "Beni Abbes": "Beni Abbes",
  "In Salah": "In Salah",
  "In Guezzam": "In Guezzam",
  "Touggourt": "Touggourt",
  "Djanet": "Djanet",
  "El M'Ghair": "El M'Ghair",
  "El Meghaier": "El M'Ghair",
  "El Meniaa": "El Meniaa",
  "Meniaa": "El Meniaa",
};

function canonicaliseName(raw: string): string {
  const cleaned = (raw ?? "").trim();
  if (GEO_NAME_TO_CANONICAL[cleaned]) return GEO_NAME_TO_CANONICAL[cleaned];
  // Fallback: strip diacritics, lowercase, look-up via normalised key
  const norm = cleaned
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
  for (const [k, v] of Object.entries(GEO_NAME_TO_CANONICAL)) {
    if (k.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase() === norm) {
      return v;
    }
  }
  return cleaned;
}

/* ─── Page component ───────────────────────────────────────────────────── */

export default function LocationsPage() {
  const { data: cities, loading } = useApi(() => locationsService.list());

  const list = cities ?? [];
  const total = useMemo(
    () => list.reduce((acc, c) => acc + c.count, 0),
    [list],
  );

  const topHubs = useMemo(
    () => list.filter((c) => !/remote/i.test(c.wilaya)).slice(0, 4),
    [list],
  );

  return (
    <div className="space-y-6">
      <header>
        <Badge variant="secondary" className="mb-2">
          <MapPin className="h-3 w-3" /> Geography
        </Badge>
        <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
          Locations Analysis
        </h1>
        <p className="text-sm text-muted-foreground">
          Hiring concentration across the 58 Algerian wilayas. Demand is
          heavily centralised in{" "}
          <span className="text-foreground/80">Alger</span>, with secondary
          hubs in <span className="text-foreground/80">Oran</span> and{" "}
          <span className="text-foreground/80">Constantine</span>.
        </p>
      </header>

      {/* Row 1 — choropleth + top wilayas bar chart */}
      <div className="grid grid-cols-1 xl:grid-cols-5 gap-4">
        <Card variant="glass" className="xl:col-span-3 p-0 overflow-hidden">
          <div className="p-5 border-b border-border/60 flex items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold">
                Algerian wilayas — proportional treemap
              </h2>
              <p className="text-xs text-muted-foreground">
                Each rectangle is one wilaya; area is proportional to the
                number of IT job postings. Hover for details.
              </p>
            </div>
            <Legend />
          </div>
          <div className="relative h-[500px] bg-gradient-to-b from-card to-card/40">
            <WilayaTreemap cities={list} loading={loading} />
          </div>
        </Card>

        <ChartContainer
          className="xl:col-span-2"
          title="Top wilayas"
          loading={loading}
          height={560}
        >
          <BarChart
            layout="vertical"
            colored
            data={list
              .slice(0, 12)
              .map((c) => ({ label: c.wilaya, value: c.count }))}
            valueFormatter={formatCompact}
          />
        </ChartContainer>
      </div>

      {/* Row 2 — Hiring hubs comparison */}
      <Card variant="glass" className="p-5">
        <div className="flex items-center gap-2 mb-4">
          <Target className="h-4 w-4 text-accent" />
          <h2 className="text-sm font-semibold">Hiring hubs comparison</h2>
          <span className="text-xs text-muted-foreground">
            How the four largest Algerian IT hubs differ.
          </span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {topHubs.map((hub, idx) => (
            <HubCard
              key={hub.wilaya}
              rank={idx + 1}
              wilaya={hub.wilaya}
              count={hub.count}
              share={hub.count / Math.max(total, 1)}
              topCategory={hub.topCategory}
              growth={hub.growth}
              loading={loading}
            />
          ))}
        </div>
      </Card>

      {/* Row 3 — Spotlight + fast-growing */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card variant="glass" className="xl:col-span-2">
          <CardContent className="p-5 space-y-3">
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-accent" />
              <h3 className="text-sm font-semibold">Regional spotlight</h3>
            </div>
            <p className="text-sm text-muted-foreground">
              Beyond <span className="text-foreground/90">Alger</span>{" "}
              ({percent(list[0]?.count ?? 0, total)} of postings), several
              wilayas are punching above their weight in specialised verticals:
            </p>
            <ul className="text-sm text-muted-foreground list-disc pl-5 space-y-1">
              <li>
                <span className="text-foreground/90 font-medium">
                  Tizi Ouzou
                </span>{" "}
                is building a quiet{" "}
                <span className="text-foreground/80">Data &amp; AI</span> cluster
                around university spin-offs.
              </li>
              <li>
                <span className="text-foreground/90 font-medium">Annaba</span>{" "}
                shows strong{" "}
                <span className="text-foreground/80">DevOps / Cloud</span> growth
                as the eastern logistics hub digitises.
              </li>
              <li>
                <span className="text-foreground/90 font-medium">Remote</span>{" "}
                roles now exceed every wilaya except Alger and Oran — a
                structural shift from 2024.
              </li>
            </ul>
          </CardContent>
        </Card>

        <Card variant="glass">
          <CardContent className="p-5 space-y-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-emerald-500" />
              <h3 className="text-sm font-semibold">Fast-growing wilayas</h3>
            </div>
            <p className="text-xs text-muted-foreground">
              Year-on-year posting growth, sorted by acceleration.
            </p>
            <div className="space-y-1.5 pt-1">
              {list
                .filter((c) => c.growth >= 0.1)
                .sort((a, b) => b.growth - a.growth)
                .slice(0, 5)
                .map((c) => (
                  <div
                    key={c.wilaya}
                    className="flex items-center justify-between rounded-md border border-border/40 bg-card/50 px-3 py-2"
                  >
                    <div className="min-w-0">
                      <p className="text-xs font-medium truncate">
                        {c.wilaya}
                      </p>
                      <p className="text-[10px] text-muted-foreground">
                        {c.topCategory}
                      </p>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="text-sm font-bold tabular-nums">
                        {formatDelta(c.growth * 100)}
                      </span>
                      <ArrowUpRight className="h-3.5 w-3.5 text-emerald-500" />
                    </div>
                  </div>
                ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

/* ─── Hub comparison card ───────────────────────────────────────────────── */

function HubCard({
  rank,
  wilaya,
  count,
  share,
  topCategory,
  growth,
  loading,
}: {
  rank: number;
  wilaya: string;
  count: number;
  share: number;
  topCategory: string;
  growth: number;
  loading: boolean;
}) {
  if (loading) return <div className="skeleton h-40 w-full rounded-lg" />;
  const accentClass =
    rank === 1
      ? "from-primary/30 to-primary/10 border-primary/40"
      : rank === 2
        ? "from-accent/30 to-accent/10 border-accent/40"
        : "from-muted/50 to-muted/20 border-border/40";

  return (
    <div
      className={cn(
        "relative rounded-xl border bg-gradient-to-br p-4 space-y-3 overflow-hidden",
        accentClass,
      )}
    >
      <div className="absolute top-2 right-2 text-[11px] font-bold rounded-full bg-background/60 px-2 py-0.5 backdrop-blur">
        #{rank}
      </div>
      <div className="flex items-center gap-2">
        <Compass className="h-4 w-4 text-foreground/70" />
        <p className="text-sm font-semibold truncate">{wilaya}</p>
      </div>
      <div>
        <p className="text-2xl font-bold tabular-nums">
          {formatCompact(count)}
        </p>
        <p className="text-[11px] text-muted-foreground">
          {(share * 100).toFixed(1)}% of the national IT market
        </p>
      </div>
      <div className="space-y-1.5">
        <div className="flex items-center gap-1.5 text-[11px]">
          <Building2 className="h-3 w-3 text-muted-foreground" />
          <span className="text-muted-foreground">Top category:</span>
          <span className="font-medium truncate">{topCategory}</span>
        </div>
        <div className="flex items-center gap-1.5 text-[11px]">
          <TrendingUp className="h-3 w-3 text-emerald-500" />
          <span className="text-muted-foreground">YoY:</span>
          <span className="font-bold text-emerald-600 dark:text-emerald-400">
            {formatDelta(growth * 100)}
          </span>
        </div>
      </div>
    </div>
  );
}

/* ─── Map legend ───────────────────────────────────────────────────────── */

function Legend() {
  return (
    <div className="flex items-center gap-2 text-[10px] text-muted-foreground">
      <span>Few</span>
      <div className="h-2 w-24 rounded-full bg-gradient-to-r from-primary/10 via-primary/50 to-primary" />
      <span>Many roles</span>
    </div>
  );
}

/* ─── Algeria choropleth ───────────────────────────────────────────────── */

type CityStat = Awaited<ReturnType<typeof locationsService.list>>[number];

// Minimal GeoJSON shape we expect to receive
type FeatureCollection = {
  type: "FeatureCollection";
  features: Array<{
    type: "Feature";
    properties: Record<string, unknown>;
    geometry: { type: string; coordinates: unknown };
    rsmKey?: string;
  }>;
};

function AlgeriaChoropleth({
  cities,
  loading,
}: {
  cities: CityStat[];
  loading: boolean;
}) {
  const [hovered, setHovered] = useState<{
    wilaya: string;
    count: number;
    topCategory: string;
    growth: number;
    x: number;
    y: number;
  } | null>(null);
  const [geoError, setGeoError] = useState<string | null>(null);
  const [geoData, setGeoData]   = useState<FeatureCollection | null>(null);

  // Fetch + parse + validate. Crucially, we do NOT trust HTTP 200 alone —
  // Vite's dev server falls back to serving index.html with status 200
  // when the file is missing from public/. We must actually parse the body
  // and confirm the GeoJSON structure or we end up with a silently-blank map.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const r = await fetch(GEO_URL, { headers: { Accept: "application/json" } });
        if (cancelled) return;
        if (!r.ok) {
          throw new Error(`HTTP ${r.status} — file not served from /public.`);
        }
        // Sniff the body. If we got HTML (Vite SPA fallback), abort early.
        const text = await r.text();
        const head = text.slice(0, 200).trim().toLowerCase();
        if (head.startsWith("<!doctype") || head.startsWith("<html")) {
          throw new Error(
            "Vite returned index.html instead of GeoJSON — the file is missing from frontend/public/.",
          );
        }
        let parsed: FeatureCollection;
        try {
          parsed = JSON.parse(text) as FeatureCollection;
        } catch (e) {
          throw new Error(
            `Could not parse algeria-wilayas.geojson as JSON: ${(e as Error).message}`,
          );
        }
        if (parsed?.type !== "FeatureCollection" || !Array.isArray(parsed.features)) {
          throw new Error(
            "File loaded but is not a valid GeoJSON FeatureCollection.",
          );
        }
        if (parsed.features.length < 10) {
          throw new Error(
            `GeoJSON has only ${parsed.features.length} features — expected 48–58 wilayas.`,
          );
        }
        if (!cancelled) {
          console.info(
            `[LocationsPage] loaded GeoJSON: ${parsed.features.length} wilaya features`,
          );
          setGeoData(parsed);
        }
      } catch (e) {
        if (!cancelled) {
          console.error("[LocationsPage] GeoJSON load failed:", e);
          setGeoError((e as Error).message);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  // Index city stats by canonical wilaya name
  const cityByWilaya = useMemo(() => {
    const m = new Map<string, CityStat>();
    for (const c of cities) m.set(c.wilaya, c);
    return m;
  }, [cities]);

  const maxCount = useMemo(
    () => Math.max(...cities.map((c) => c.count), 1),
    [cities],
  );

  // Threshold heatmap scale — six buckets so count=0 has its own clearly
  // visible neutral colour (not the page background) and populated wilayas
  // pop on a vivid blue ramp from light to deep.
  const colorScale = useMemo(() => {
    const stops = [
      0.5,                  // count == 0  → neutral "no data" tint
      maxCount * 0.05,      // 1..5%       → very light
      maxCount * 0.15,      // 5..15%
      maxCount * 0.35,      // 15..35%
      maxCount * 0.6,       // 35..60%
    ];
    return scaleThreshold<number, string>()
      .domain(stops)
      .range([
        "#e5e9ef",          // count = 0 - soft neutral, clearly visible
        "#cfe1ff",          // very light blue
        "#9ec4ff",          // light blue
        "#5da3ff",          // mid blue
        "#2b78f0",          // strong blue
        "#0b46a8",          // deep blue (top wilayas like Alger)
      ]);
  }, [maxCount]);

  // Auto-fit Mercator projection. MUST stay above any early returns so the
  // hook runs unconditionally on every render (React Rules of Hooks).
  const MAP_W = 800;
  const MAP_H = 600;
  const projection = useMemo<ProjectionFunction | undefined>(() => {
    if (!geoData) return undefined;
    return geoMercator().fitSize([MAP_W, MAP_H], geoData as any) as unknown as ProjectionFunction;
  }, [geoData]);

  if (loading) return <div className="skeleton h-full w-full" />;

  if (geoError) {
    return (
      <div className="h-full w-full flex items-center justify-center p-6">
        <div className="max-w-lg text-center space-y-3 rounded-lg border border-amber-500/30 bg-amber-500/5 p-5">
          <MapPin className="h-8 w-8 text-amber-500 mx-auto" />
          <p className="text-sm font-semibold text-foreground">
            Algeria GeoJSON not loaded
          </p>
          <p className="text-xs text-muted-foreground">
            The choropleth needs the wilaya boundary file. Run this once
            from the project root:
          </p>
          <pre className="text-[11px] bg-muted rounded p-2 overflow-x-auto text-left">
            <code>cd frontend{"\n"}npm install{"\n"}npm run download-geo</code>
          </pre>
          <p className="text-[11px] text-muted-foreground">
            If your network blocks GitHub, download the file manually from{" "}
            <a
              href="https://github.com/fr33dz/Algeria-geojson/blob/master/all-wilayas.geojson"
              target="_blank"
              rel="noreferrer"
              className="underline"
            >
              fr33dz/Algeria-geojson
            </a>{" "}
            and save it to <code>frontend/public/algeria-wilayas.geojson</code>.
          </p>
          <p className="text-[10px] text-amber-600 dark:text-amber-400">
            Reason: {geoError}
          </p>
        </div>
      </div>
    );
  }
  if (!geoData || !projection) return <div className="skeleton h-full w-full" />;

  return (
    <div className="absolute inset-0">
      <ComposableMap
        projection={projection}
        width={MAP_W}
        height={MAP_H}
        style={{ width: "100%", height: "100%" }}
      >
        <rect
          x={0}
          y={0}
          width={MAP_W}
          height={MAP_H}
          fill="hsl(var(--card))"
          opacity={0.0}
        />
        <Geographies geography={geoData}>
            {({ geographies }) =>
              geographies.map((geo) => {
                const rawName =
                  geo.properties.nom ||
                  geo.properties.name ||
                  geo.properties.NAME_1 ||
                  geo.properties.shapeName ||
                  "";
                const canon = canonicaliseName(rawName);
                const stat = cityByWilaya.get(canon);
                const count = stat?.count ?? 0;
                const fill = colorScale(count);
                return (
                  <Geography
                    key={geo.rsmKey}
                    geography={geo}
                    style={{
                      default: {
                        fill,
                        stroke: "#475569",            // slate-600 — always visible
                        strokeWidth: 0.8,             // 2x previous
                        strokeLinejoin: "round",
                        outline: "none",
                        transition: "fill 0.2s ease",
                      },
                      hover: {
                        fill: "#f59e0b",              // amber-500 — pops out
                        stroke: "#0f172a",            // slate-900 — strong outline
                        strokeWidth: 1.5,
                        outline: "none",
                        cursor: "pointer",
                      },
                      pressed: {
                        fill: "#f59e0b",
                        stroke: "#0f172a",
                        strokeWidth: 1.5,
                        outline: "none",
                      },
                    }}
                    onMouseEnter={(e) => {
                      const rect = (
                        e.currentTarget.ownerSVGElement?.parentElement as HTMLElement | null
                      )?.getBoundingClientRect();
                      setHovered({
                        wilaya: canon || rawName,
                        count,
                        topCategory: stat?.topCategory ?? "—",
                        growth: stat?.growth ?? 0,
                        x: rect ? e.clientX - rect.left : e.clientX,
                        y: rect ? e.clientY - rect.top : e.clientY,
                      });
                    }}
                    onMouseMove={(e) => {
                      setHovered((prev) =>
                        prev
                          ? {
                              ...prev,
                              x: e.clientX,
                              y: e.clientY,
                            }
                          : null,
                      );
                    }}
                    onMouseLeave={() => setHovered(null)}
                  />
                );
              })
            }
        </Geographies>
      </ComposableMap>

      {/* Hover tooltip — fixed top-right of the map container */}
      {hovered && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.15 }}
          className="absolute top-3 right-3 max-w-[230px] rounded-lg border border-border/60 bg-popover/95 backdrop-blur px-3 py-2 shadow-lg pointer-events-none"
        >
          <p className="text-xs font-semibold">{hovered.wilaya}</p>
          <p className="text-[10px] text-muted-foreground">
            {hovered.topCategory}
          </p>
          <div className="mt-1.5 flex items-baseline gap-1.5">
            <span className="text-lg font-bold tabular-nums">
              {formatCompact(hovered.count)}
            </span>
            <span className="text-[10px] text-muted-foreground">IT roles</span>
          </div>
          {hovered.growth >= 0 && hovered.count > 0 && (
            <p className="text-[10px] text-emerald-500 mt-0.5">
              {formatDelta(hovered.growth * 100)} YoY
            </p>
          )}
        </motion.div>
      )}
    </div>
  );
}

function WilayaTreemap({
  cities,
  loading,
}: {
  cities: CityStat[];
  loading: boolean;
}) {
  const data = useMemo(() => {
    const filtered = cities
      .filter((c) => c.count > 0 && !/remote/i.test(c.wilaya))
      .slice(0, 30);
    const max = Math.max(...filtered.map((c) => c.count), 1);
    return {
      name: "algeria",
      children: filtered.map((c) => ({
        name: c.wilaya,
        value: c.count,
        category: c.topCategory,
        growth: c.growth,
        intensity: c.count / max,
      })),
    };
  }, [cities]);

  if (loading) {
    return <div className="skeleton h-full w-full" />;
  }
  if (data.children.length === 0) {
    return (
      <div className="absolute inset-0 grid place-items-center text-sm text-muted-foreground">
        No geo-tagged jobs in the dataset.
      </div>
    );
  }

  return (
    <div className="absolute inset-0 p-3">
      <ResponsiveTreeMap
        data={data}
        identity="name"
        value="value"
        valueFormat=".0f"
        leavesOnly
        innerPadding={3}
        outerPadding={0}
        labelSkipSize={18}
        labelTextColor={{ from: "color", modifiers: [["darker", 2.4]] }}
        parentLabelTextColor={{ from: "color", modifiers: [["darker", 2]] }}
        borderColor={{ from: "color", modifiers: [["darker", 0.4]] }}
        borderWidth={1}
        animate
        motionConfig="gentle"
        colors={({ data: d }) => {
          const i = (d as { intensity?: number }).intensity ?? 0;
          const lightness = 88 - i * 60;
          const saturation = 55 + i * 25;
          return "hsl(215, " + saturation + "%, " + lightness + "%)";
        }}
        tooltip={({ node }) => {
          const d = node.data as { category?: string; growth?: number };
          return (
            <div className="rounded-lg border border-border/60 bg-card/95 backdrop-blur px-3 py-2 shadow-lg">
              <p className="text-xs font-semibold text-foreground">{node.id}</p>
              {d.category && (
                <p className="text-[10px] text-muted-foreground">Top role: {d.category}</p>
              )}
              <div className="mt-1 flex items-baseline gap-1.5">
                <span className="text-base font-bold tabular-nums">{formatCompact(node.value)}</span>
                <span className="text-[10px] text-muted-foreground">IT roles</span>
              </div>
              {typeof d.growth === "number" && d.growth >= 0 && (
                <p className="text-[10px] text-emerald-500 mt-0.5">{formatDelta(d.growth * 100)} YoY</p>
              )}
            </div>
          );
        }}
        theme={{
          labels: { text: { fontSize: 12, fontWeight: 600, fontFamily: "inherit" } },
        }}
      />
    </div>
  );
}

function percent(num: number, total: number) {
  if (!total) return "0%";
  return `${Math.round((num / total) * 100)}%`;
}
