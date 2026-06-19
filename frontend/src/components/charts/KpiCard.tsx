import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, type LucideIcon } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

interface KpiCardProps {
  label: string;
  value: number | string;
  /** Optional pre-formatted display value override. */
  displayValue?: string;
  delta?: number;
  icon: LucideIcon;
  hint?: string;
  loading?: boolean;
  accent?: "primary" | "accent" | "violet" | "amber";
  className?: string;
}

const accentMap: Record<NonNullable<KpiCardProps["accent"]>, string> = {
  primary: "from-primary/15 to-primary/0 text-primary",
  accent:  "from-accent/15 to-accent/0 text-accent",
  violet:  "from-violet-500/15 to-violet-500/0 text-violet-400",
  amber:   "from-amber-500/15 to-amber-500/0 text-amber-400",
};

function useAnimatedNumber(target: number, durationMs = 900) {
  const [value, setValue] = useState(0);
  useEffect(() => {
    let raf = 0;
    const start = performance.now();
    const from = 0;
    const animate = (t: number) => {
      const elapsed = t - start;
      const p = Math.min(elapsed / durationMs, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      setValue(from + (target - from) * eased);
      if (p < 1) raf = requestAnimationFrame(animate);
    };
    raf = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(raf);
  }, [target, durationMs]);
  return value;
}

export function KpiCard({
  label,
  value,
  displayValue,
  delta,
  icon: Icon,
  hint,
  loading,
  accent = "primary",
  className,
}: KpiCardProps) {
  const numeric = typeof value === "number" ? value : 0;
  const animated = useAnimatedNumber(numeric);
  const displayed =
    displayValue ??
    (typeof value === "number"
      ? Math.round(animated).toLocaleString("en")
      : value);

  if (loading) {
    return (
      <Card className={cn("relative overflow-hidden", className)}>
        <CardContent className="p-5">
          <Skeleton className="h-4 w-24 mb-3" />
          <Skeleton className="h-8 w-36 mb-3" />
          <Skeleton className="h-3 w-20" />
        </CardContent>
      </Card>
    );
  }

  const Trend = delta != null && delta >= 0 ? ArrowUpRight : ArrowDownRight;
  const trendUp = delta != null ? delta >= 0 : true;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className={className}
      whileHover={{ y: -2 }}
    >
      <Card variant="glass" className="group relative overflow-hidden hover-lift">
        <div
          className={cn(
            "pointer-events-none absolute -top-12 -right-12 h-36 w-36 rounded-full bg-gradient-to-br opacity-60 blur-2xl",
            accentMap[accent]
          )}
        />
        <CardContent className="relative p-5">
          <div className="flex items-start justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              {label}
            </span>
            <span
              className={cn(
                "h-9 w-9 rounded-lg grid place-items-center bg-gradient-to-br",
                accentMap[accent]
              )}
            >
              <Icon className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-3 text-2xl font-semibold tracking-tight tabular-nums">
            {displayed}
          </p>
          <div className="mt-2 flex items-center gap-2 text-[11px]">
            {delta != null && (
              <span
                className={cn(
                  "inline-flex items-center gap-0.5 rounded-md px-1.5 py-0.5 font-semibold",
                  trendUp
                    ? "bg-emerald-500/10 text-emerald-500"
                    : "bg-rose-500/10 text-rose-500"
                )}
              >
                <Trend className="h-3 w-3" />
                {Math.abs(delta).toFixed(1)}%
              </span>
            )}
            {hint && <span className="text-muted-foreground">{hint}</span>}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
