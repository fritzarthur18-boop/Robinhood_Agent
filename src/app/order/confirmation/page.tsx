import Link from "next/link";
import { prisma } from "@/lib/prisma";
import { stripe } from "@/lib/stripe";
import { formatCents } from "@/lib/pricing";
import { ClearCartOnMount } from "@/components/clear-cart-on-mount";

export const dynamic = "force-dynamic";

async function syncOrderFromStripe(sessionId: string) {
  const order = await prisma.order.findUnique({
    where: { stripeCheckoutSessionId: sessionId },
    include: { items: true },
  });

  if (!order || order.status !== "PENDING") {
    return order;
  }

  try {
    const session = await stripe.checkout.sessions.retrieve(sessionId);
    if (session.payment_status === "paid") {
      return prisma.order.update({
        where: { id: order.id },
        data: {
          status: "PAID",
          stripePaymentIntentId:
            typeof session.payment_intent === "string"
              ? session.payment_intent
              : null,
        },
        include: { items: true },
      });
    }
  } catch (error) {
    console.error("Failed to sync order from Stripe", error);
  }

  return order;
}

export default async function OrderConfirmationPage({
  searchParams,
}: {
  searchParams: Promise<{ session_id?: string }>;
}) {
  const { session_id: sessionId } = await searchParams;

  if (!sessionId) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-24 text-center sm:px-6">
        <h1 className="font-display text-3xl font-semibold">
          No order found
        </h1>
        <Link
          href="/menu"
          className="mt-6 inline-block rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground"
        >
          Browse Menu
        </Link>
      </div>
    );
  }

  const order = await syncOrderFromStripe(sessionId);

  if (!order) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-24 text-center sm:px-6">
        <h1 className="font-display text-3xl font-semibold">
          We couldn&apos;t find that order
        </h1>
        <Link
          href="/menu"
          className="mt-6 inline-block rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground"
        >
          Browse Menu
        </Link>
      </div>
    );
  }

  const isPaid = order.status === "PAID" || order.status === "FULFILLED";

  return (
    <div className="mx-auto max-w-2xl px-4 py-16 sm:px-6">
      {isPaid && <ClearCartOnMount />}
      <div className="text-center">
        <p className="text-5xl">{isPaid ? "✅" : "⏳"}</p>
        <h1 className="font-display mt-4 text-3xl font-semibold">
          {isPaid ? "Thank you, your order is confirmed!" : "Payment processing…"}
        </h1>
        <p className="mt-2 text-muted-foreground">
          {isPaid
            ? `A confirmation has been sent to ${order.customerEmail}.`
            : "We're still confirming your payment. Refresh this page in a moment."}
        </p>
      </div>

      <div className="mt-8 rounded-2xl border border-border bg-surface p-6">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-lg font-semibold">
            Order #{order.id.slice(-8).toUpperCase()}
          </h2>
          <span className="rounded-full bg-surface-muted px-3 py-1 text-xs font-semibold uppercase tracking-wide">
            {order.status}
          </span>
        </div>
        <div className="mt-4 divide-y divide-border">
          {order.items.map((item) => (
            <div key={item.id} className="flex justify-between py-2 text-sm">
              <span>
                {item.quantity} × {item.productName}
              </span>
              <span>{formatCents(item.unitPriceCents * item.quantity)}</span>
            </div>
          ))}
        </div>
        <div className="mt-4 space-y-1 border-t border-border pt-4 text-sm">
          <div className="flex justify-between">
            <span className="text-muted-foreground">Subtotal</span>
            <span>{formatCents(order.subtotalCents)}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Tax</span>
            <span>{formatCents(order.taxCents)}</span>
          </div>
          <div className="flex justify-between font-display text-base font-semibold">
            <span>Total</span>
            <span>{formatCents(order.totalCents)}</span>
          </div>
        </div>
      </div>

      <div className="mt-8 text-center">
        <Link href="/menu" className="text-sm font-semibold text-primary hover:underline">
          ← Back to Menu
        </Link>
      </div>
    </div>
  );
}
