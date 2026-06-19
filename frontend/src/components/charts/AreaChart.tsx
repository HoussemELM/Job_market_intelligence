import {
  Area,
  AreaChart as RAreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { chartColors } from "@/utils/colors";

interface Series {
  key: string;
  label: string;
  color?: string;
}

interface Props {
  data: Array<Record<string, string | number>>;
  xKey: string;
  series: Series[];
  stacked?: boolean;
  valueFormatter?: (n: number) => string;
}

export function AreaChart({ data, xKey, series, stacked, valueFormatter }: Props) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <RAreaChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
        <defs>
          {series.map((s, i) => {
            const color = s.color ?? chartColors[i % chartColors.length];
            return (
              <linearGradient
                key={s.key}
                id={`area-${s.key}`}
                x1="0"
                y1="0"
                x2="0"
                y2="1"
              >
                <stop offset="0%" stopColor={color} stopOpacity={0.55} />
                <stop offset="100%" stopColor={color} stopOpacity={0.05} />
              </linearGradient>
            );
          })}
        </defs>
        <CartesianGrid stroke="hsl(var(--border) / 0.4)" strokeDasharray="3 3" />
        <XAxis
          dataKey={xKey}
          tickLine={false}
          axisLine={false}
          tick={{ fontSize: 11 }}
        />
        <YAxis
          tickLine={false}
          axisLine={false}
          tick={{ fontSize: 11 }}
          tickFormatter={valueFormatter}
        />
        <Tooltip
          formatter={(v: number) =>
            valueFormatter ? valueFormatter(v) : v.toLocaleString("en")
          }
        />
        <Legend wrapperStyle={{ paddingTop: 8, fontSize: 11 }} iconType="circle" />
        {series.map((s, i) => {
          const color = s.color ?? chartColors[i % chartColors.length];
          return (
            <Area
              key={s.key}
              type="monotone"
              dataKey={s.key}
              name={s.label}
              stroke={color}
              strokeWidth={2}
              fill={`url(#area-${s.key})`}
              stackId={stacked ? "stack" : undefined}
              isAnimationActive
              animationDuration={900}
            />
          );
        })}
      </RAreaChart>
    </ResponsiveContainer>
  );
}
