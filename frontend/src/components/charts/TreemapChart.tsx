import { ResponsiveTreeMap } from "@nivo/treemap";
import { nivoTheme } from "@/utils/colors";

interface Datum {
  name: string;
  value: number;
  group?: string;
}

interface Props {
  data: Datum[];
}

export function TreemapChart({ data }: Props) {
  return (
    <ResponsiveTreeMap
      data={{ name: "root", children: data }}
      identity="name"
      value="value"
      tile="binary"
      leavesOnly
      innerPadding={3}
      outerPadding={0}
      labelSkipSize={14}
      label={(node: any) => `${node.id}`}
      labelTextColor="hsl(var(--foreground))"
      borderColor={{ from: "color", modifiers: [["darker", 0.6]] }}
      borderWidth={0}
      colors={(node: any) => {
        const palette = [
          "hsl(197 95% 55%)",
          "hsl(162 79% 50%)",
          "hsl(262 80% 65%)",
          "hsl(24 95% 60%)",
          "hsl(334 78% 65%)",
          "hsl(217 91% 65%)",
        ];
        const idx = Math.abs(
          String(node.id)
            .split("")
            .reduce((a, c) => a + c.charCodeAt(0), 0)
        );
        return palette[idx % palette.length];
      }}
      nodeOpacity={0.92}
      theme={nivoTheme}
      animate
      motionConfig="gentle"
    />
  );
}
