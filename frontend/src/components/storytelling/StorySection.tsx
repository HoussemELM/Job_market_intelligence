import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { cn } from "@/lib/utils";

interface Props {
  number: string;
  eyebrow: string;
  title: string;
  body: React.ReactNode;
  visual?: React.ReactNode;
  align?: "left" | "right";
}

export function StorySection({
  number,
  eyebrow,
  title,
  body,
  visual,
  align = "left",
}: Props) {
  const ref = useRef<HTMLDivElement | null>(null);
  const inView = useInView(ref, { once: true, margin: "-100px" });

  return (
    <section
      ref={ref}
      className={cn(
        "relative grid grid-cols-1 lg:grid-cols-2 gap-10 lg:gap-16 items-center py-16 md:py-24",
        align === "right" && "lg:[&>*:first-child]:order-2"
      )}
    >
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={inView ? { opacity: 1, y: 0 } : {}}
        transition={{ duration: 0.6, ease: "easeOut" }}
      >
        <div className="inline-flex items-center gap-2 mb-4">
          <span className="grid place-items-center h-9 w-9 rounded-lg bg-primary/10 text-primary text-xs font-bold">
            {number}
          </span>
          <span className="text-[11px] font-semibold uppercase tracking-[0.18em] text-accent">
            {eyebrow}
          </span>
        </div>
        <h2 className="text-3xl md:text-4xl font-bold tracking-tight leading-tight mb-4">
          {title}
        </h2>
        <div className="text-base text-muted-foreground leading-relaxed space-y-3 max-w-prose">
          {body}
        </div>
      </motion.div>
      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        animate={inView ? { opacity: 1, scale: 1 } : {}}
        transition={{ duration: 0.6, delay: 0.15, ease: "easeOut" }}
      >
        {visual}
      </motion.div>
    </section>
  );
}
