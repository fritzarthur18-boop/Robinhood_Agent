# Gifty's Bakery

A full-stack ordering site for Gifty's Bakery, a Ghanaian pastry bakery in
Atlanta, GA. Built with Next.js (App Router), Prisma/SQLite, and Stripe
Checkout.

## Features

- **Public site** — home, menu (with categories), cart, checkout, and order
  confirmation pages, all pulling live product data from the database.
- **Ordering & payments** — cart persists in the browser; checkout creates a
  Stripe Checkout Session (cards, Apple Pay, Google Pay, and PayPal) and
  records the order in the database. A webhook marks orders paid; the
  confirmation page also self-heals if the webhook hasn't landed yet.
- **Admin dashboard** (`/admin`, password-protected) — sales analytics
  (revenue over time, top products, revenue by category, order-status
  breakdown), an orders table with status management, and product
  management (pricing, availability, add/remove menu items).

## Getting started

```bash
npm install
cp .env.example .env   # then fill in real values, see below
npx prisma migrate dev
npm run db:seed        # seeds the menu + ~2 months of demo orders
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) for the site, and
[http://localhost:3000/admin](http://localhost:3000/admin) for the dashboard
(password is whatever you set as `ADMIN_PASSWORD`).

## Environment variables

See `.env.example`. You need to set:

- `STRIPE_SECRET_KEY` / `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` — from your
  [Stripe test-mode API keys](https://dashboard.stripe.com/test/apikeys).
- `STRIPE_WEBHOOK_SECRET` — from the Stripe CLI or Dashboard (see below).
- `ADMIN_PASSWORD` — the password for `/admin`.
- `ADMIN_SESSION_SECRET` — any long random string (used to sign admin
  session cookies).

Without real Stripe keys, the site still runs — checkout will fail
gracefully with an error message instead of redirecting to Stripe.

### Stripe webhook (local dev)

Use the [Stripe CLI](https://stripe.com/docs/stripe-cli) to forward events
to your local server:

```bash
stripe listen --forward-to localhost:3000/api/webhooks/stripe
```

This prints a `whsec_...` value — put it in `STRIPE_WEBHOOK_SECRET`.

In the Stripe Dashboard, also enable **Apple Pay**, **Google Pay**, and
**PayPal** as payment methods for your account (card is on by default) so
they show up at checkout — see *Settings → Payment methods*.

## Tech stack

- **Next.js 16** (App Router, Turbopack)
- **Prisma + SQLite** for products, categories, orders, and order items
- **Stripe Checkout** for payment processing
- **Zustand** for client-side cart state (persisted to `localStorage`)
- **Recharts** for the admin analytics charts
- **Tailwind CSS v4** for styling

## Project structure

```
src/
  app/                    # routes (home, menu, cart, checkout, order confirmation, admin)
    api/                  # checkout session creation, Stripe webhook, admin APIs
    admin/(dashboard)/    # password-protected dashboard, orders, products
  components/             # UI components (site header/footer, cart, admin widgets)
  lib/                    # prisma client, stripe client, cart store, auth, pricing
prisma/
  schema.prisma           # Category, Product, Order, OrderItem models
  seed.ts                 # menu items + demo order history
```

## Notes

- The database is SQLite (`prisma/dev.db`), good for getting started
  quickly. For production, swap the Prisma datasource to Postgres (e.g.
  Supabase/Neon/Railway) and re-run migrations — the schema doesn't need to
  change.
- Admin auth is a single shared password (`ADMIN_PASSWORD`) with a signed
  JWT session cookie — enough for one bakery owner/staff login, not a
  multi-user system.
