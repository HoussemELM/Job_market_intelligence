import * as React from "react";
import { motion } from "framer-motion";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

interface ChartContainerProps {
  title: string;
  description?: string;
  action?: React.ReactNode;
  loading?: boolean;
  className?: string;
  bodyClassName?: string;
  /** Body height — defaults to a reasonable chart height. */
  height?: number | string;
  children: React.ReactNode;
}

export function ChartContainer({
  title,
  description,
  action,
  loading,
  className,
  bodyClassName,
  height = 300,
  children,
}: ChartContainerProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className={className}
    >
      <Card variant="glass" className="overflow-hidden">
        <CardHeader className="flex flex-row items-start justify-between gap-3 pb-2">
          <div>
            <CardTitle>{title}</CardTitle>
            {description && (
              <CardDescription className="mt-0.5">
                {description}
              </CardDescription>
            )}
          </div>
          {action && <div className="shrink-0">{action}</div>}
        </CardHeader>
        <CardContent
          className={cn("pt-2", bodyClassName)}
          style={{ height: typeof height === "number" ? `${height}px` : height }}
        >
          {loading ? (
            <Skeleton className="h-full w-full" />
          ) : (
            <div className="h-full w-full">{children}</div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
