import { NextRequest, NextResponse } from "next/server";
import { z } from "zod";
import { prisma } from "@/lib/prisma";
import { stripe } from "@/lib/stripe";
import { computeTotals } from "@/lib/pricing";

const checkoutSchema = z.object({
  items: z
    .array(
      z.object({
        productId: z.string().min(1),
        quantity: z.number().int().min(1).max(50),
      })
    )
    .min(1),
  customer: z.object({
    name: z.string().min(1).max(200),
    email: z.string().email(),
    phone: z.string().max(30).optional(),
    pickupNote: z.string().max(500).optional(),
  }),
});

export async function POST(request: NextRequest) {
  const body = await request.json().catch(() => null);
  const parsed = checkoutSchema.safeParse(body);

  if (!parsed.success) {
    return NextResponse.json(
      { error: "Invalid request", details: parsed.error.flatten() },
      { status: 400 }
    );
  }

  const { items, customer } = parsed.data;

  const productIds = items.map((i) => i.productId);
  const products = await prisma.product.findMany({
    where: { id: { in: productIds }, isAvailable: true },
  });

  if (products.length !== new Set(productIds).size) {
    return NextResponse.json(
      { error: "One or more items are no longer available." },
      { status: 400 }
    );
  }

  const orderItemsInput = items.map((item) => {
    const product = products.find((p) => p.id === item.productId)!;
    return {
      productId: product.id,
      productName: product.name,
      unitPriceCents: product.priceCents,
      quantity: item.quantity,
    };
  });

  const { subtotalCents, taxCents, totalCents } = computeTotals(
    orderItemsInput.map((i) => ({
      priceCents: i.unitPriceCents,
      quantity: i.quantity,
    }))
  );

  const order = await prisma.order.create({
    data: {
      customerName: customer.name,
      customerEmail: customer.email,
      customerPhone: customer.phone,
      pickupNote: customer.pickupNote,
      subtotalCents,
      taxCents,
      totalCents,
      items: { create: orderItemsInput },
    },
  });

  const origin =
    request.headers.get("origin") ??
    process.env.NEXT_PUBLIC_SITE_URL ??
    "http://localhost:3000";

  try {
    const session = await stripe.checkout.sessions.create({
      mode: "payment",
      customer_email: customer.email,
      // Checkout Sessions automatically offer whichever payment methods
      // (card, Apple Pay, Google Pay, PayPal, etc.) are enabled in the
      // Stripe Dashboard - no payment_method_types needed here.
      line_items: orderItemsInput.map((item) => ({
        quantity: item.quantity,
        price_data: {
          currency: "usd",
          unit_amount: item.unitPriceCents,
          product_data: { name: item.productName },
        },
      })),
      tax_id_collection: { enabled: false },
      metadata: { orderId: order.id },
      success_url: `${origin}/order/confirmation?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${origin}/cart`,
    });

    await prisma.order.update({
      where: { id: order.id },
      data: { stripeCheckoutSessionId: session.id },
    });

    return NextResponse.json({ url: session.url });
  } catch (error) {
    console.error("Stripe checkout session creation failed", error);
    await prisma.order.update({
      where: { id: order.id },
      data: { status: "CANCELED" },
    });
    return NextResponse.json(
      { error: "Unable to start checkout. Please try again." },
      { status: 502 }
    );
  }
}
