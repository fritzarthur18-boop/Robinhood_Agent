import type { Metadata } from "next";
import { prisma } from "@/lib/prisma";
import { formatCents } from "@/lib/cart-store";
import { AddToCartButton } from "@/components/add-to-cart-button";

export const metadata: Metadata = {
  title: "Menu | Gifty's Bakery",
};

export const dynamic = "force-dynamic";

export default async function MenuPage() {
  const categories = await prisma.category.findMany({
    orderBy: { sortOrder: "asc" },
    include: {
      products: {
        where: { isAvailable: true },
        orderBy: { sortOrder: "asc" },
      },
    },
  });

  return (
    <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
      <div className="text-center">
        <p className="font-display text-sm font-semibold uppercase tracking-widest text-primary">
          Our Menu
        </p>
        <h1 className="font-display mt-2 text-4xl font-semibold">
          Fresh-Baked Every Day
        </h1>
        <p className="mx-auto mt-3 max-w-xl text-muted-foreground">
          Order online for pickup at our Atlanta location. All prices in USD.
        </p>
      </div>

      <div className="mt-8 flex flex-wrap justify-center gap-2">
        {categories.map((category) => (
          <a
            key={category.id}
            href={`#${category.slug}`}
            className="rounded-full border border-border px-4 py-2 text-sm font-medium hover:border-primary hover:text-primary"
          >
            {category.name}
          </a>
        ))}
      </div>

      {categories.map((category) => (
        <section key={category.id} id={category.slug} className="mt-14 scroll-mt-20">
          <h2 className="font-display text-2xl font-semibold">
            {category.name}
          </h2>
          <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {category.products.map((product) => (
              <div
                key={product.id}
                className="flex flex-col rounded-2xl border border-border bg-surface p-5 shadow-sm"
              >
                <span className="text-4xl">{product.imageEmoji}</span>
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
      ))}
    </div>
  );
}
