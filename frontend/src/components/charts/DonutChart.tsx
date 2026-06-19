import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { chartColors } from "@/utils/colors";

interface Datum {
  label: string;
  value: number;
}

interface Props {
  data: Datum[];
  centerLabel?: string;
  centerValue?: string;
}

export function DonutChart({ data, centerLabel, centerValue }: Props) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <PieChart>
        <Pie
          data={data}
          dataKey="value"
          nameKey="label"
          cx="50%"
          cy="50%"
          innerRadius="58%"
          outerRadius="88%"
          paddingAngle={2}
          stroke="hsl(var(--background))"
          strokeWidth={3}
          isAnimationActive
          animationDuration={900}
        >
          {data.map((_, i) => (
            <Cell key={i} fill={chartColors[i % chartColors.length]} />
          ))}
        </Pie>
        <Tooltip
          formatter={(value: number, name: string) => [
            value.toLocaleString("en"),
            name,
          ]}
        />
        <Legend
          verticalAlign="bottom"
          height={36}
          iconType="circle"
          wrapperStyle={{ fontSize: 11 }}
        />
        {(centerLabel || centerValue) && (
          <g>
            <text
              x="50%"
              y="46%"
              textAnchor="middle"
              dominantBaseline="central"
              className="fill-foreground"
              style={{ fontSize: 22, fontWeight: 600 }}
            >
              {centerValue}
            </text>
            <text
              x="50%"
              y="55%"
              textAnchor="middle"
              dominantBaseline="central"
              className="fill-muted-foreground"
              style={{ fontSize: 11 }}
            >
              {centerLabel}
            </text>
          </g>
        )}
      </PieChart>
    </ResponsiveContainer>
  );
}
