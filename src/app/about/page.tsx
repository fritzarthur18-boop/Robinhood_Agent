import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Our Story | Gifty's Bakery",
};

export default function AboutPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
      <p className="font-display text-sm font-semibold uppercase tracking-widest text-primary">
        Our Story
      </p>
      <h1 className="font-display mt-3 text-4xl font-semibold">
        Baking a taste of home in Atlanta
      </h1>
      <div className="mt-6 space-y-4 text-lg text-muted-foreground">
        <p>
          Gifty&apos;s Bakery started in a home kitchen, where family recipes
          for meat pies, chin chin, and coconut bread were passed down
          through generations. What began as treats for church gatherings
          and family parties grew into a full bakery serving the Atlanta
          community.
        </p>
        <p>
          Every item on our menu is baked fresh daily using traditional
          Ghanaian techniques and quality ingredients &mdash; from the
          buttery, flaky pastry in our meat pies to the warm spices in our
          sobolo. We&apos;re proud to share a taste of Ghana with our
          neighbors, one order at a time.
        </p>
        <p>
          Whether you&apos;re craving a savory pie for lunch, chin chin for a
          party, or a custom celebration cake, Gifty&apos;s Bakery is here to
          bring a little joy &mdash; and a lot of flavor &mdash; to your day.
        </p>
      </div>
    </div>
  );
}
