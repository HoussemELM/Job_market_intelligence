import {
  PolarAngleAxis,
  RadialBar,
  RadialBarChart,
  ResponsiveContainer,
} from "recharts";

interface Props {
  value: number; // 0-100
  label?: string;
  size?: number;
  color?: string;
}

export function RadialChart({
  value,
  label,
  color = "hsl(var(--chart-1))",
}: Props) {
  const data = [{ name: "value", value }];
  return (
    <div className="relative h-full w-full">
      <ResponsiveContainer>
        <RadialBarChart
          data={data}
          innerRadius="70%"
          outerRadius="100%"
          startAngle={90}
          endAngle={-270}
        >
          <PolarAngleAxis
            type="number"
            domain={[0, 100]}
            tick={false}
            axisLine={false}
          />
          <RadialBar
            background={{ fill: "hsl(var(--muted) / 0.5)" }}
            dataKey="value"
            cornerRadius={20}
            fill={color}
            isAnimationActive
            animationDuration={900}
          />
        </RadialBarChart>
      </ResponsiveContainer>
      <div className="absolute inset-0 grid place-items-center pointer-events-none">
        <div className="text-center">
          <p className="text-2xl font-bold tabular-nums">{value}%</p>
          {label && (
            <p className="mt-0.5 text-[10px] uppercase tracking-wider text-muted-foreground">
              {label}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
