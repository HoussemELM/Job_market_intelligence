import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

interface Props {
  value: string;
  label: string;
  tone?: "positive" | "neutral" | "warning";
  className?: string;
}

const tones = {
  positive: "from-emerald-500/15 to-accent/5 text-emerald-400 ring-emerald-500/30",
  neutral: "from-primary/15 to-primary/0 text-primary ring-primary/30",
  warning: "from-amber-500/15 to-amber-500/0 text-amber-400 ring-amber-500/30",
};

export function StatHighlight({ value, label, tone = "neutral", className }: Props) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      whileInView={{ opacity: 1, scale: 1 }}
      viewport={{ once: true, margin: "-50px" }}
      transition={{ duration: 0.5 }}
      className={cn(
        "relative rounded-2xl bg-gradient-to-br ring-1 p-6 backdrop-blur-xl border border-border/30",
        tones[tone],
        className
      )}
    >
      <p className="text-4xl md:text-5xl font-bold tracking-tight tabular-nums">
        {value}
      </p>
      <p className="mt-1 text-sm text-muted-foreground">{label}</p>
    </motion.div>
  );
}
