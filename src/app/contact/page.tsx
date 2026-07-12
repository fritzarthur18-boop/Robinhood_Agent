import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Contact | Gifty's Bakery",
};

export default function ContactPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
      <p className="font-display text-sm font-semibold uppercase tracking-widest text-primary">
        Contact
      </p>
      <h1 className="font-display mt-3 text-4xl font-semibold">
        We&apos;d love to hear from you
      </h1>
      <div className="mt-8 grid gap-8 sm:grid-cols-2">
        <div className="rounded-2xl border border-border bg-surface p-6">
          <h2 className="font-display text-lg font-semibold">Visit</h2>
          <p className="mt-2 text-muted-foreground">
            1420 Cascade Rd SW
            <br />
            Atlanta, GA 30311
          </p>
          <h2 className="font-display mt-6 text-lg font-semibold">Hours</h2>
          <p className="mt-2 text-muted-foreground">
            Tue&ndash;Sat: 8am&ndash;6pm
            <br />
            Sun: 9am&ndash;3pm
            <br />
            Mon: Closed
          </p>
        </div>
        <div className="rounded-2xl border border-border bg-surface p-6">
          <h2 className="font-display text-lg font-semibold">Reach Us</h2>
          <p className="mt-2 text-muted-foreground">
            Phone: (404) 555-0142
            <br />
            Email: hello@giftysbakery.com
          </p>
          <h2 className="font-display mt-6 text-lg font-semibold">
            Custom Cakes
          </h2>
          <p className="mt-2 text-muted-foreground">
            Planning a birthday, wedding, or special event? Email us at
            least one week in advance for custom celebration cake orders.
          </p>
        </div>
      </div>
    </div>
  );
}
