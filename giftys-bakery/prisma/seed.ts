import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

const TAX_RATE = 0.08;

const DEMO_CUSTOMERS = [
  { name: "Ama Boateng", email: "ama.boateng@example.com" },
  { name: "Kwame Mensah", email: "kwame.mensah@example.com" },
  { name: "Efua Owusu", email: "efua.owusu@example.com" },
  { name: "Kojo Asante", email: "kojo.asante@example.com" },
  { name: "Abena Darko", email: "abena.darko@example.com" },
  { name: "Yaw Appiah", email: "yaw.appiah@example.com" },
  { name: "Akosua Frimpong", email: "akosua.frimpong@example.com" },
  { name: "Nana Adjei", email: "nana.adjei@example.com" },
];


type SeedProduct = {
  name: string;
  slug: string;
  description: string;
  priceCents: number;
  imageEmoji: string;
  isFeatured?: boolean;
};

type SeedCategory = {
  name: string;
  slug: string;
  sortOrder: number;
  products: SeedProduct[];
};

const categories: SeedCategory[] = [
  {
    name: "Savory Pastries",
    slug: "savory-pastries",
    sortOrder: 1,
    products: [
      {
        name: "Ghanaian Meat Pie",
        slug: "meat-pie",
        description:
          "Flaky golden pastry filled with seasoned ground beef, onions, carrots, and Ghanaian spices.",
        priceCents: 450,
        imageEmoji: "🥧",
        isFeatured: true,
      },
      {
        name: "Chicken Pie",
        slug: "chicken-pie",
        description: "Buttery hand pie packed with shredded chicken, thyme, and peppers.",
        priceCents: 475,
        imageEmoji: "🥟",
      },
      {
        name: "Fish Pie",
        slug: "fish-pie",
        description: "Flaky pastry stuffed with flaked tilapia, scotch bonnet, and onions.",
        priceCents: 475,
        imageEmoji: "🐟",
      },
      {
        name: "Egg Pie",
        slug: "egg-pie",
        description: "A soft, savory baked pastry with egg custard filling, a Ghanaian favorite.",
        priceCents: 400,
        imageEmoji: "🥚",
      },
      {
        name: "Vegetable Spring Rolls (4pc)",
        slug: "vegetable-spring-rolls",
        description: "Crispy rolls filled with cabbage, carrots, and glass noodles, served with pepper sauce.",
        priceCents: 600,
        imageEmoji: "🌯",
      },
    ],
  },
  {
    name: "Sweet Treats & Chin Chin",
    slug: "sweet-treats",
    sortOrder: 2,
    products: [
      {
        name: "Chin Chin (8oz)",
        slug: "chin-chin",
        description: "Crunchy, lightly sweet fried pastry cubes dusted with sugar. A Ghanaian party staple.",
        priceCents: 650,
        imageEmoji: "🍪",
        isFeatured: true,
      },
      {
        name: "Puff-Puff / Bofrot (6pc)",
        slug: "puff-puff",
        description: "Pillowy soft deep-fried dough balls, lightly sweetened and golden brown.",
        priceCents: 550,
        imageEmoji: "🍩",
        isFeatured: true,
      },
      {
        name: "Coconut Rock Buns (4pc)",
        slug: "coconut-rock-buns",
        description: "Dense, lightly spiced buns studded with shredded coconut and a crisp crust.",
        priceCents: 500,
        imageEmoji: "🥥",
      },
      {
        name: "Classic Doughnuts (4pc)",
        slug: "doughnuts",
        description: "Soft glazed ring doughnuts, made fresh daily.",
        priceCents: 500,
        imageEmoji: "🍩",
      },
    ],
  },
  {
    name: "Breads",
    slug: "breads",
    sortOrder: 3,
    products: [
      {
        name: "Ghana Tea Bread Loaf",
        slug: "tea-bread",
        description: "Soft, subtly sweet white bread loaf, perfect for breakfast or tea time.",
        priceCents: 700,
        imageEmoji: "🍞",
        isFeatured: true,
      },
      {
        name: "Coconut Bread Loaf",
        slug: "coconut-bread",
        description: "Rich, fragrant loaf swirled with shredded coconut.",
        priceCents: 800,
        imageEmoji: "🍞",
      },
      {
        name: "Butter Bread Rolls (6pc)",
        slug: "butter-bread-rolls",
        description: "Soft, buttery dinner rolls baked golden brown.",
        priceCents: 650,
        imageEmoji: "🥖",
      },
      {
        name: "Banana Bread Loaf",
        slug: "banana-bread",
        description: "Moist banana bread loaf made with ripe bananas and a hint of cinnamon.",
        priceCents: 750,
        imageEmoji: "🍌",
      },
    ],
  },
  {
    name: "Cakes",
    slug: "cakes",
    sortOrder: 4,
    products: [
      {
        name: "Vanilla Butter Cake Slice",
        slug: "vanilla-cake-slice",
        description: "Moist vanilla butter cake with silky buttercream frosting.",
        priceCents: 550,
        imageEmoji: "🍰",
      },
      {
        name: "Chocolate Fudge Cake Slice",
        slug: "chocolate-cake-slice",
        description: "Rich chocolate layer cake with fudge frosting.",
        priceCents: 575,
        imageEmoji: "🍫",
        isFeatured: true,
      },
      {
        name: "Red Velvet Cake Slice",
        slug: "red-velvet-slice",
        description: "Classic red velvet with cream cheese frosting.",
        priceCents: 600,
        imageEmoji: "🎂",
      },
      {
        name: "Custom Celebration Cake (Whole)",
        slug: "celebration-cake",
        description: "Made-to-order whole cake for birthdays, weddings, and special occasions. Contact us for flavor and design options.",
        priceCents: 6500,
        imageEmoji: "🎂",
        isFeatured: true,
      },
    ],
  },
  {
    name: "Drinks",
    slug: "drinks",
    sortOrder: 5,
    products: [
      {
        name: "Sobolo (Hibiscus Drink)",
        slug: "sobolo",
        description: "Refreshing house-made hibiscus drink infused with ginger, pineapple, and warm spices.",
        priceCents: 450,
        imageEmoji: "🌺",
        isFeatured: true,
      },
      {
        name: "Asaana (Fermented Corn Drink)",
        slug: "asaana",
        description: "Traditional sweet fermented corn and caramel drink, served chilled.",
        priceCents: 450,
        imageEmoji: "🥤",
      },
      {
        name: "Ginger Tea",
        slug: "ginger-tea",
        description: "Warm, spiced fresh ginger tea.",
        priceCents: 350,
        imageEmoji: "🍵",
      },
      {
        name: "Brewed Coffee",
        slug: "coffee",
        description: "Freshly brewed hot coffee.",
        priceCents: 300,
        imageEmoji: "☕",
      },
    ],
  },
];

async function main() {
  for (const category of categories) {
    const createdCategory = await prisma.category.upsert({
      where: { slug: category.slug },
      update: { name: category.name, sortOrder: category.sortOrder },
      create: {
        name: category.name,
        slug: category.slug,
        sortOrder: category.sortOrder,
      },
    });

    for (const [index, product] of category.products.entries()) {
      await prisma.product.upsert({
        where: { slug: product.slug },
        update: {
          name: product.name,
          description: product.description,
          priceCents: product.priceCents,
          imageEmoji: product.imageEmoji,
          isFeatured: product.isFeatured ?? false,
          sortOrder: index,
          categoryId: createdCategory.id,
        },
        create: {
          name: product.name,
          slug: product.slug,
          description: product.description,
          priceCents: product.priceCents,
          imageEmoji: product.imageEmoji,
          isFeatured: product.isFeatured ?? false,
          sortOrder: index,
          categoryId: createdCategory.id,
        },
      });
    }
  }

  await seedDemoOrders();

  console.log("Seed complete.");
}

async function seedDemoOrders() {
  const existingOrderCount = await prisma.order.count();
  if (existingOrderCount > 0) {
    console.log("Orders already exist, skipping demo order seed.");
    return;
  }

  const allProducts = await prisma.product.findMany();
  const now = Date.now();
  let orderCount = 0;

  // Walk each of the last 30 days so the revenue chart has even coverage,
  // including today, instead of clustering randomly.
  for (let daysAgo = 29; daysAgo >= 0; daysAgo--) {
    const ordersToday = 1 + Math.floor(Math.random() * 3);

    for (let n = 0; n < ordersToday; n++) {
      const createdAt = new Date(
        now - daysAgo * 24 * 60 * 60 * 1000 - Math.floor(Math.random() * 10) * 60 * 60 * 1000
      );
      const customer = DEMO_CUSTOMERS[Math.floor(Math.random() * DEMO_CUSTOMERS.length)];

      const lineItemCount = 1 + Math.floor(Math.random() * 3);
      const chosenProducts = new Set<string>();
      while (chosenProducts.size < lineItemCount) {
        chosenProducts.add(allProducts[Math.floor(Math.random() * allProducts.length)].id);
      }

      const items = [...chosenProducts].map((productId) => {
        const product = allProducts.find((p) => p.id === productId)!;
        const quantity = 1 + Math.floor(Math.random() * 3);
        return {
          productId: product.id,
          productName: product.name,
          unitPriceCents: product.priceCents,
          quantity,
        };
      });

      const subtotalCents = items.reduce((sum, i) => sum + i.unitPriceCents * i.quantity, 0);
      const taxCents = Math.round(subtotalCents * TAX_RATE);
      const totalCents = subtotalCents + taxCents;
      const status = daysAgo === 0 && Math.random() < 0.3 ? "PENDING" : "PAID";

      await prisma.order.create({
        data: {
          status,
          customerName: customer.name,
          customerEmail: customer.email,
          subtotalCents,
          taxCents,
          totalCents,
          createdAt,
          updatedAt: createdAt,
          items: { create: items },
        },
      });
      orderCount++;
    }
  }

  console.log(`Seeded ${orderCount} demo orders.`);
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
