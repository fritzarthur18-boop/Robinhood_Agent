import { prisma } from "@/lib/prisma";
import { ProductRow } from "@/components/admin/product-row";
import { AddProductForm } from "@/components/admin/add-product-form";

export const dynamic = "force-dynamic";

export default async function AdminProductsPage() {
  const [products, categories] = await Promise.all([
    prisma.product.findMany({
      include: { category: true },
      orderBy: [{ category: { sortOrder: "asc" } }, { sortOrder: "asc" }],
    }),
    prisma.category.findMany({ orderBy: { sortOrder: "asc" } }),
  ]);

  return (
    <div>
      <h1 className="font-display text-3xl font-semibold">Products</h1>
      <p className="mt-1 text-muted-foreground">
        Manage pricing and availability for the menu.
      </p>

      <div className="mt-6 overflow-x-auto rounded-2xl border border-border bg-surface">
        <table className="w-full min-w-[720px] text-left text-sm">
          <thead className="border-b border-border text-muted-foreground">
            <tr>
              <th className="px-4 py-3 font-medium">Item</th>
              <th className="px-4 py-3 font-medium">Category</th>
              <th className="px-4 py-3 font-medium">Price</th>
              <th className="px-4 py-3 font-medium">Available</th>
              <th className="px-4 py-3 font-medium">Featured</th>
              <th className="px-4 py-3 font-medium"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {products.map((product) => (
              <ProductRow
                key={product.id}
                product={{
                  id: product.id,
                  name: product.name,
                  imageEmoji: product.imageEmoji,
                  categoryName: product.category.name,
                  priceCents: product.priceCents,
                  isAvailable: product.isAvailable,
                  isFeatured: product.isFeatured,
                }}
              />
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-8 rounded-2xl border border-border bg-surface p-6">
        <h2 className="font-display text-lg font-semibold">Add a new item</h2>
        <AddProductForm
          categories={categories.map((c) => ({ id: c.id, name: c.name }))}
        />
      </div>
    </div>
  );
}
