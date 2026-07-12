"use client";

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { CHART } from "@/lib/chart-colors";
import { formatCents } from "@/lib/pricing";

type Point = { date: string; label: string; revenueCents: number };

function CustomTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: { payload: Point }[];
}) {
  if (!active || !payload?.length) return null;
  const point = payload[0].payload;
  return (
    <div className="rounded-lg border border-border bg-surface px-3 py-2 text-sm shadow-md">
      <p className="font-medium">{point.label}</p>
      <p className="text-muted-foreground">
        {formatCents(point.revenueCents)}
      </p>
    </div>
  );
}

export function RevenueChart({ data }: { data: Point[] }) {
  const allZero = data.every((d) => d.revenueCents === 0);

  return (
    <div>
      <ResponsiveContainer width="100%" height={280}>
        <AreaChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid
            vertical={false}
            stroke={CHART.gridline}
            strokeDasharray="0"
          />
          <XAxis
            dataKey="label"
            tick={{ fill: CHART.textMuted, fontSize: 12 }}
            axisLine={{ stroke: CHART.axis }}
            tickLine={false}
            interval="preserveStartEnd"
            minTickGap={24}
          />
          <YAxis
            tick={{ fill: CHART.textMuted, fontSize: 12 }}
            axisLine={false}
            tickLine={false}
            width={56}
            tickFormatter={(v: number) => `$${(v / 100).toLocaleString()}`}
          />
          <Tooltip content={<CustomTooltip />} />
          <Area
            type="monotone"
            dataKey="revenueCents"
            stroke={CHART.seriesPrimary}
            strokeWidth={2}
            fill={CHART.seriesPrimary}
            fillOpacity={0.1}
            dot={false}
            activeDot={{ r: 5, stroke: CHART.surface, strokeWidth: 2 }}
          />
        </AreaChart>
      </ResponsiveContainer>
      {allZero && (
        <p className="mt-2 text-center text-sm text-muted-foreground">
          No paid orders yet in this period.
        </p>
      )}
    </div>
  );
}
