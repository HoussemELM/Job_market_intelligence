import { motion } from "framer-motion";
import { formatCurrencyDZD } from "@/utils/format";
import { cn } from "@/lib/utils";

interface BoxDatum {
  label: string;
  min: number;
  p25: number;
  median: number;
  p75: number;
  max: number;
  sample?: number;
}

interface Props {
  data: BoxDatum[];
  formatter?: (n: number) => string;
}

/**
 * Custom horizontal box-plot built with SVG so it inherits theme tokens
 * and stays lightweight. Adequate when we don't need full distribution.
 */
export function BoxPlot({ data, formatter = formatCurrencyDZD }: Props) {
  const globalMax = Math.max(...data.map((d) => d.max));
  const globalMin = 0;
  const xPct = (v: number) =>
    ((v - globalMin) / (globalMax - globalMin)) * 100;

  return (
    <div className="flex h-full flex-col gap-3 py-1 overflow-y-auto pr-2">
      {data.map((d, i) => (
        <div key={d.label} className="grid grid-cols-[120px_1fr_120px] items-center gap-3">
          <div>
            <p className="text-xs font-medium truncate">{d.label}</p>
            {d.sample != null && (
              <p className="text-[10px] text-muted-foreground">n={d.sample}</p>
            )}
          </div>
          <div className="relative h-6">
            {/* whisker line */}
            <div
              className="absolute top-1/2 -translate-y-1/2 h-px bg-border"
              style={{
                left: `${xPct(d.min)}%`,
                right: `${100 - xPct(d.max)}%`,
              }}
            />
            {/* IQR box */}
            <motion.div
              initial={{ scaleX: 0.4, opacity: 0 }}
              animate={{ scaleX: 1, opacity: 1 }}
              transition={{ delay: i * 0.04, duration: 0.4, ease: "easeOut" }}
              className={cn(
                "absolute top-1/2 -translate-y-1/2 h-4 rounded-md",
                "bg-gradient-to-r from-primary/70 to-accent/70 origin-left"
              )}
              style={{
                left: `${xPct(d.p25)}%`,
                width: `${xPct(d.p75) - xPct(d.p25)}%`,
              }}
            />
            {/* median tick */}
            <div
              className="absolute top-1/2 -translate-y-1/2 h-5 w-[2px] bg-foreground"
              style={{ left: `${xPct(d.median)}%` }}
              title={`Median: ${formatter(d.median)}`}
            />
            {/* min/max caps */}
            <div
              className="absolute top-1/2 -translate-y-1/2 h-3 w-[2px] bg-border"
              style={{ left: `${xPct(d.min)}%` }}
            />
            <div
              className="absolute top-1/2 -translate-y-1/2 h-3 w-[2px] bg-border"
              style={{ left: `${xPct(d.max)}%` }}
            />
          </div>
          <div className="text-right">
            <p className="text-xs font-semibold tabular-nums">
              {formatter(d.median)}
            </p>
            <p className="text-[10px] text-muted-foreground">median</p>
          </div>
        </div>
      ))}
    </div>
  );
}
