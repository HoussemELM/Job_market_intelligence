import {
  CartesianGrid,
  Legend,
  Line,
  LineChart as RLineChart,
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
  valueFormatter?: (n: number) => string;
}

export function LineChart({ data, xKey, series, valueFormatter }: Props) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <RLineChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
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
        <Legend
          wrapperStyle={{ paddingTop: 8, fontSize: 11 }}
          iconType="circle"
        />
        {series.map((s, i) => (
          <Line
            key={s.key}
            type="monotone"
            dataKey={s.key}
            name={s.label}
            stroke={s.color ?? chartColors[i % chartColors.length]}
            strokeWidth={2.4}
            dot={{ r: 3, strokeWidth: 0 }}
            activeDot={{ r: 5 }}
            isAnimationActive
            animationDuration={900}
          />
        ))}
      </RLineChart>
    </ResponsiveContainer>
  );
}
