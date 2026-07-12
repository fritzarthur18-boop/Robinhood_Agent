import { eachDayOfInterval, format, subDays } from "date-fns";
import { prisma } from "@/lib/prisma";
import { formatCents } from "@/lib/pricing";
import { StatTile } from "@/components/admin/stat-tile";
import { RevenueChart } from "@/components/admin/revenue-chart";
import { RankedBarChart } from "@/components/admin/ranked-bar-chart";
import { STATUS_COLORS } from "@/lib/chart-colors";

export const dynamic = "force-dynamic";

const PAID_STATUSES = ["PAID", "FULFILLED"] as const;

export default async function AdminDashboardPage() {
  const [paidOrders, statusCounts] = await Promise.all([
    prisma.order.findMany({
      where: { status: { in: [...PAID_STATUSES] } },
      include: {
        items: {
          include: { product: { include: { category: true } } },
        },
      },
      orderBy: { createdAt: "desc" },
    }),
    prisma.order.groupBy({ by: ["status"], _count: { _all: true } }),
  ]);

  const totalRevenueCents = paidOrders.reduce((sum, o) => sum + o.totalCents, 0);
  const totalOrders = paidOrders.length;
  const avgOrderValueCents = totalOrders
    ? Math.round(totalRevenueCents / totalOrders)
    : 0;
  const totalItemsSold = paidOrders.reduce(
    (sum, o) => sum + o.items.reduce((s, i) => s + i.quantity, 0),
    0
  );

  // Revenue over the last 30 days
  const days = eachDayOfInterval({ start: subDays(new Date(), 29), end: new Date() });
  const revenueByDay = new Map(days.map((d) => [format(d, "yyyy-MM-dd"), 0]));
  for (const order of paidOrders) {
    const key = format(order.createdAt, "yyyy-MM-dd");
    if (revenueByDay.has(key)) {
      revenueByDay.set(key, (revenueByDay.get(key) ?? 0) + order.totalCents);
    }
  }
  const revenueSeries = days.map((d) => {
    const key = format(d, "yyyy-MM-dd");
    return {
      date: key,
      label: format(d, "MMM d"),
      revenueCents: revenueByDay.get(key) ?? 0,
    };
  });

  // Top products by revenue
  const productRevenue = new Map<string, number>();
  const categoryRevenue = new Map<string, number>();
  for (const order of paidOrders) {
    for (const item of order.items) {
      const revenue = item.unitPriceCents * item.quantity;
      productRevenue.set(
        item.productName,
        (productRevenue.get(item.productName) ?? 0) + revenue
      );
      const categoryName = item.product.category.name;
      categoryRevenue.set(
        categoryName,
        (categoryRevenue.get(categoryName) ?? 0) + revenue
      );
    }
  }
  const topProducts = [...productRevenue.entries()]
    .map(([name, valueCents]) => ({ name, valueCents }))
    .sort((a, b) => b.valueCents - a.valueCents)
    .slice(0, 5);
  const categoryBreakdown = [...categoryRevenue.entries()]
    .map(([name, valueCents]) => ({ name, valueCents }))
    .sort((a, b) => b.valueCents - a.valueCents);

  const statusList = statusCounts.sort((a, b) => b._count._all - a._count._all);

  return (
    <div>
      <h1 className="font-display text-3xl font-semibold">Dashboard</h1>
      <p className="mt-1 text-muted-foreground">
        Sales performance across all paid orders.
      </p>

      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTile label="Total revenue" value={formatCents(totalRevenueCents)} />
        <StatTile label="Paid orders" value={totalOrders.toLocaleString()} />
        <StatTile
          label="Average order value"
          value={formatCents(avgOrderValueCents)}
        />
        <StatTile label="Items sold" value={totalItemsSold.toLocaleString()} />
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-border bg-surface p-5 lg:col-span-2">
          <h2 className="font-display text-lg font-semibold">
            Revenue — last 30 days
          </h2>
          <div className="mt-4">
            <RevenueChart data={revenueSeries} />
          </div>
        </div>

        <div className="rounded-2xl border border-border bg-surface p-5">
          <h2 className="font-display text-lg font-semibold">Orders by status</h2>
          <div className="mt-4 space-y-3">
            {statusList.map((s) => (
              <div key={s.status} className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2">
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ background: STATUS_COLORS[s.status] }}
                  />
                  {s.status}
                </span>
                <span className="font-medium">{s._count._all}</span>
              </div>
            ))}
            {statusList.length === 0 && (
              <p className="text-sm text-muted-foreground">No orders yet.</p>
            )}
          </div>
        </div>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-border bg-surface p-5">
          <h2 className="font-display text-lg font-semibold">
            Top products by revenue
          </h2>
          <div className="mt-4">
            <RankedBarChart data={topProducts} />
          </div>
        </div>
        <div className="rounded-2xl border border-border bg-surface p-5">
          <h2 className="font-display text-lg font-semibold">
            Revenue by category
          </h2>
          <div className="mt-4">
            <RankedBarChart data={categoryBreakdown} />
          </div>
        </div>
      </div>
    </div>
  );
}
