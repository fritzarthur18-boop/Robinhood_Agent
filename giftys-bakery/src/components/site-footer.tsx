import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="border-t border-border bg-surface-muted">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-2xl">🧁</span>
            <span className="font-display text-lg font-semibold">
              Gifty&apos;s Bakery
            </span>
          </div>
          <p className="mt-2 max-w-xs text-sm text-muted-foreground">
            Fresh-baked Ghanaian pastries, breads, cakes, and drinks — made
            daily in Atlanta, GA.
          </p>
        </div>

        <div className="text-sm">
          <h3 className="font-display text-base font-semibold">Visit Us</h3>
          <p className="mt-2 text-muted-foreground">
            1420 Cascade Rd SW
            <br />
            Atlanta, GA 30311
          </p>
          <p className="mt-2 text-muted-foreground">
            Tue&ndash;Sat: 8am&ndash;6pm
            <br />
            Sun: 9am&ndash;3pm &middot; Mon: Closed
          </p>
        </div>

        <div className="text-sm">
          <h3 className="font-display text-base font-semibold">Get In Touch</h3>
          <p className="mt-2 text-muted-foreground">(404) 555-0142</p>
          <p className="text-muted-foreground">hello@giftysbakery.com</p>
          <div className="mt-4 flex gap-4 text-sm font-medium">
            <Link href="/menu" className="hover:text-primary">
              Order Online
            </Link>
            <Link href="/contact" className="hover:text-primary">
              Contact
            </Link>
          </div>
        </div>
      </div>
      <div className="border-t border-border py-4 text-center text-xs text-muted-foreground">
        © {new Date().getFullYear()} Gifty&apos;s Bakery. All rights reserved.
      </div>
    </footer>
  );
}
