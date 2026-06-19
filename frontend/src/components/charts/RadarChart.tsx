import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart as RRadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

interface Props {
  data: Array<{ subject: string; value: number }>;
  color?: string;
}

export function RadarChart({ data, color = "hsl(var(--chart-1))" }: Props) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <RRadarChart data={data} outerRadius="78%">
        <PolarGrid stroke="hsl(var(--border) / 0.5)" />
        <PolarAngleAxis
          dataKey="subject"
          tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
        />
        <PolarRadiusAxis
          angle={30}
          stroke="hsl(var(--border))"
          tick={{ fontSize: 10, fill: "hsl(var(--muted-foreground))" }}
        />
        <Radar
          dataKey="value"
          stroke={color}
          fill={color}
          fillOpacity={0.35}
          isAnimationActive
          animationDuration={900}
        />
        <Tooltip
          formatter={(v: number) => v.toLocaleString("en")}
          contentStyle={{ background: "hsl(var(--popover))", border: "1px solid hsl(var(--border))" }}
        />
      </RRadarChart>
    </ResponsiveContainer>
  );
}
