import Link from "next/link";
import { prisma } from "@/lib/prisma";
import { formatCents } from "@/lib/cart-store";
import { AddToCartButton } from "@/components/add-to-cart-button";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  const featured = await prisma.product.findMany({
    where: { isFeatured: true, isAvailable: true },
    include: { category: true },
    orderBy: { sortOrder: "asc" },
    take: 6,
  });

  const categories = await prisma.category.findMany({
    orderBy: { sortOrder: "asc" },
  });

  return (
    <div>
      <section className="relative overflow-hidden bg-surface-muted">
        <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-16 sm:px-6 md:grid-cols-2 md:py-24">
          <div>
            <p className="font-display text-sm font-semibold uppercase tracking-widest text-primary">
              Atlanta, GA
            </p>
            <h1 className="font-display mt-3 text-4xl font-semibold leading-tight sm:text-5xl">
              Ghanaian pastries, baked fresh every day.
            </h1>
            <p className="mt-4 max-w-md text-lg text-muted-foreground">
              From flaky meat pies to sweet chin chin and coconut bread,
              Gifty&apos;s Bakery brings the taste of Ghana to your table.
              Order online for pickup.
            </p>
            <div className="mt-8 flex flex-wrap gap-4">
              <Link
                href="/menu"
                className="rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground transition hover:bg-primary-hover"
              >
                View Menu &amp; Order
              </Link>
              <Link
                href="/about"
                className="rounded-full border border-border px-6 py-3 text-sm font-semibold transition hover:bg-surface"
              >
                Our Story
              </Link>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-4 text-6xl sm:text-7xl">
            <div className="flex aspect-square items-center justify-center rounded-2xl bg-surface shadow-sm">
              🥧
            </div>
            <div className="mt-6 flex aspect-square items-center justify-center rounded-2xl bg-surface shadow-sm">
              🍩
            </div>
            <div className="flex aspect-square items-center justify-center rounded-2xl bg-surface shadow-sm">
              🍰
            </div>
            <div className="mt-3 flex aspect-square items-center justify-center rounded-2xl bg-surface shadow-sm">
              🍞
            </div>
            <div className="mt-9 flex aspect-square items-center justify-center rounded-2xl bg-surface shadow-sm">
              🌺
            </div>
            <div className="mt-1 flex aspect-square items-center justify-center rounded-2xl bg-surface shadow-sm">
              🍪
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="flex items-end justify-between">
          <div>
            <h2 className="font-display text-3xl font-semibold">
              Customer Favorites
            </h2>
            <p className="mt-1 text-muted-foreground">
              The treats people order again and again.
            </p>
          </div>
          <Link
            href="/menu"
            className="hidden text-sm font-semibold text-primary hover:underline sm:block"
          >
            See full menu →
          </Link>
        </div>

        <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {featured.map((product) => (
            <div
              key={product.id}
              className="flex flex-col rounded-2xl border border-border bg-surface p-5 shadow-sm"
            >
              <div className="flex items-start justify-between">
                <span className="text-4xl">{product.imageEmoji}</span>
                <span className="rounded-full bg-surface-muted px-2 py-1 text-xs font-medium text-muted-foreground">
                  {product.category.name}
                </span>
              </div>
              <h3 className="font-display mt-4 text-lg font-semibold">
                {product.name}
              </h3>
              <p className="mt-1 flex-1 text-sm text-muted-foreground">
                {product.description}
              </p>
              <div className="mt-4 flex items-center justify-between">
                <span className="font-display text-lg font-semibold">
                  {formatCents(product.priceCents)}
                </span>
                <AddToCartButton
                  product={{
                    productId: product.id,
                    slug: product.slug,
                    name: product.name,
                    priceCents: product.priceCents,
                    imageEmoji: product.imageEmoji,
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-surface-muted">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <h2 className="font-display text-3xl font-semibold">
            Shop by Category
          </h2>
          <div className="mt-8 grid gap-4 sm:grid-cols-3 md:grid-cols-5">
            {categories.map((category) => (
              <Link
                key={category.id}
                href={`/menu#${category.slug}`}
                className="rounded-xl border border-border bg-surface px-4 py-6 text-center font-medium shadow-sm transition hover:border-primary hover:text-primary"
              >
                {category.name}
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="grid gap-8 rounded-2xl border border-border bg-surface p-8 sm:p-12 md:grid-cols-2 md:items-center">
          <div>
            <h2 className="font-display text-3xl font-semibold">
              Ready to place an order?
            </h2>
            <p className="mt-3 text-muted-foreground">
              Order online for pickup at our Cascade Rd location. Pay
              securely with card, Apple Pay, Google Pay, or PayPal.
            </p>
          </div>
          <div className="flex md:justify-end">
            <Link
              href="/menu"
              className="rounded-full bg-primary px-8 py-4 text-center text-sm font-semibold text-primary-foreground transition hover:bg-primary-hover"
            >
              Start Your Order
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
