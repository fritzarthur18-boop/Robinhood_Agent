"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
  LabelList,
  ResponsiveContainer,
} from "recharts";
import { CHART } from "@/lib/chart-colors";
import { formatCents } from "@/lib/pricing";

type Row = { name: string; valueCents: number };

function CustomTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: { payload: Row }[];
}) {
  if (!active || !payload?.length) return null;
  const row = payload[0].payload;
  return (
    <div className="rounded-lg border border-border bg-surface px-3 py-2 text-sm shadow-md">
      <p className="font-medium">{row.name}</p>
      <p className="text-muted-foreground">{formatCents(row.valueCents)}</p>
    </div>
  );
}

export function RankedBarChart({ data }: { data: Row[] }) {
  if (data.length === 0) {
    return (
      <p className="py-12 text-center text-sm text-muted-foreground">
        No sales data yet.
      </p>
    );
  }

  const height = Math.max(data.length * 44 + 40, 160);

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart
        layout="vertical"
        data={data}
        margin={{ top: 4, right: 48, left: 8, bottom: 4 }}
        barCategoryGap={12}
      >
        <CartesianGrid horizontal={false} stroke={CHART.gridline} />
        <XAxis type="number" hide />
        <YAxis
          type="category"
          dataKey="name"
          tick={{ fill: CHART.textPrimary, fontSize: 13 }}
          axisLine={false}
          tickLine={false}
          width={160}
        />
        <Tooltip content={<CustomTooltip />} cursor={{ fill: CHART.gridline, opacity: 0.4 }} />
        <Bar dataKey="valueCents" radius={[0, 4, 4, 0]} maxBarSize={24}>
          {data.map((row) => (
            <Cell key={row.name} fill={CHART.seriesPrimary} />
          ))}
          <LabelList
            dataKey="valueCents"
            position="right"
            formatter={(v) => (typeof v === "number" ? formatCents(v) : "")}
            style={{ fill: CHART.textSecondary, fontSize: 12 }}
          />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
