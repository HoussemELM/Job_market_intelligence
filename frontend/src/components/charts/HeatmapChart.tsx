import { ResponsiveHeatMap } from "@nivo/heatmap";
import { nivoTheme } from "@/utils/colors";

export interface HeatmapDatum {
  id: string;
  data: { x: string; y: number }[];
}

interface Props {
  data: HeatmapDatum[];
}

export function HeatmapChart({ data }: Props) {
  return (
    <ResponsiveHeatMap
      data={data}
      margin={{ top: 50, right: 24, bottom: 24, left: 110 }}
      valueFormat=">-.0f"
      axisTop={{
        tickSize: 0,
        tickPadding: 8,
        tickRotation: -28,
      }}
      axisRight={null}
      axisBottom={null}
      axisLeft={{ tickSize: 0, tickPadding: 8 }}
      colors={{
        type: "sequential",
        scheme: "blues",
        minValue: 0,
      }}
      emptyColor="hsl(var(--muted))"
      borderRadius={4}
      borderWidth={1}
      borderColor="hsl(var(--background))"
      enableLabels={false}
      labelTextColor={{ from: "color", modifiers: [["darker", 2]] }}
      theme={nivoTheme}
      animate
      motionConfig="gentle"
      hoverTarget="cell"
    />
  );
}
