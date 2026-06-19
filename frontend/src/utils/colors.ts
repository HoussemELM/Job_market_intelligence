/**
 * Color palette helpers driven by CSS variables so charts stay in sync
 * with the active theme (light/dark).
 */

export const chartColors = [
  "hsl(var(--chart-1))",
  "hsl(var(--chart-2))",
  "hsl(var(--chart-3))",
  "hsl(var(--chart-4))",
  "hsl(var(--chart-5))",
  "hsl(var(--chart-6))",
];

export const getChartColor = (index: number) =>
  chartColors[index % chartColors.length];

/** Nivo-friendly theme that reads from CSS variables. */
export const nivoTheme = {
  background: "transparent",
  text: {
    fontFamily: "Inter, sans-serif",
    fontSize: 12,
    fill: "hsl(var(--muted-foreground))",
  },
  axis: {
    domain: { line: { stroke: "hsl(var(--border))" } },
    ticks: {
      line: { stroke: "hsl(var(--border))" },
      text: { fill: "hsl(var(--muted-foreground))" },
    },
    legend: { text: { fill: "hsl(var(--foreground))", fontWeight: 600 } },
  },
  grid: { line: { stroke: "hsl(var(--border) / 0.4)" } },
  legends: { text: { fill: "hsl(var(--muted-foreground))" } },
  tooltip: {
    container: {
      background: "hsl(var(--popover))",
      color: "hsl(var(--foreground))",
      border: "1px solid hsl(var(--border))",
      borderRadius: 8,
      fontSize: 12,
      padding: "8px 12px",
    },
  },
};
