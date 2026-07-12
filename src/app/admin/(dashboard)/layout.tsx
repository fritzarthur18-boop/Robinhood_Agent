import Link from "next/link";
import { LogoutButton } from "@/components/admin/logout-button";

export default function AdminDashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="mx-auto flex min-h-[calc(100vh-64px)] max-w-7xl">
      <aside className="hidden w-56 shrink-0 border-r border-border px-4 py-8 sm:block">
        <p className="px-2 font-display text-lg font-semibold">Admin</p>
        <nav className="mt-6 flex flex-col gap-1 text-sm font-medium">
          <Link
            href="/admin"
            className="rounded-lg px-3 py-2 hover:bg-surface-muted"
          >
            📊 Dashboard
          </Link>
          <Link
            href="/admin/orders"
            className="rounded-lg px-3 py-2 hover:bg-surface-muted"
          >
            🧾 Orders
          </Link>
          <Link
            href="/admin/products"
            className="rounded-lg px-3 py-2 hover:bg-surface-muted"
          >
            🥐 Products
          </Link>
        </nav>
        <div className="mt-8 px-2">
          <LogoutButton />
        </div>
      </aside>
      <div className="flex-1 px-4 py-8 sm:px-8">{children}</div>
    </div>
  );
}
