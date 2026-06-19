import {
  Bar,
  BarChart as RBarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { chartColors } from "@/utils/colors";

interface BarDatum {
  label: string;
  value: number;
}

interface Props {
  data: BarDatum[];
  layout?: "vertical" | "horizontal";
  /** Use a different color per bar. */
  colored?: boolean;
  color?: string;
  valueFormatter?: (n: number) => string;
}

export function BarChart({
  data,
  layout = "horizontal",
  colored = false,
  color = "hsl(var(--chart-1))",
  valueFormatter,
}: Props) {
  const isVertical = layout === "vertical";
  return (
    <ResponsiveContainer width="100%" height="100%">
      <RBarChart
        data={data}
        layout={isVertical ? "vertical" : "horizontal"}
        margin={{ top: 8, right: 16, bottom: 8, left: isVertical ? 80 : 0 }}
      >
        <defs>
          <linearGradient id="bar-grad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity={0.95} />
            <stop offset="100%" stopColor={color} stopOpacity={0.55} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="hsl(var(--border) / 0.4)" strokeDasharray="3 3" />
        {isVertical ? (
          <>
            <XAxis
              type="number"
              tickLine={false}
              axisLine={false}
              tick={{ fontSize: 11 }}
              tickFormatter={valueFormatter}
            />
            <YAxis
              type="category"
              dataKey="label"
              tickLine={false}
              axisLine={false}
              tick={{ fontSize: 11 }}
              width={80}
            />
          </>
        ) : (
          <>
            <XAxis
              dataKey="label"
              tickLine={false}
              axisLine={false}
              tick={{ fontSize: 11 }}
              interval={0}
            />
            <YAxis
              tickLine={false}
              axisLine={false}
              tick={{ fontSize: 11 }}
              tickFormatter={valueFormatter}
            />
          </>
        )}
        <Tooltip
          cursor={{ fill: "hsl(var(--primary) / 0.06)" }}
          formatter={(v: number) =>
            valueFormatter ? valueFormatter(v) : v.toLocaleString("en")
          }
        />
        <Bar
          dataKey="value"
          radius={[6, 6, 6, 6]}
          fill="url(#bar-grad)"
          isAnimationActive
          animationDuration={900}
        >
          {colored &&
            data.map((_, i) => (
              <Cell
                key={i}
                fill={chartColors[i % chartColors.length]}
                opacity={0.9}
              />
            ))}
        </Bar>
      </RBarChart>
    </ResponsiveContainer>
  );
}
