"""
Smoke test — run before ever enabling live orders.

Usage:
    set ROBINHOOD_MCP_TOKEN=<your_oauth_bearer_token>
    python smoke_test.py

All steps are read-only.  The adapter is locked in dry_run=True.
"""

import os
import sys
from dotenv import load_dotenv
load_dotenv()
from robinhood_mcp_adapter import RobinhoodMCPAdapter

PASS = "  PASS"
FAIL = "  FAIL"
TEST_SYMBOL = "AAPL"


def run():
    token = os.environ.get("ROBINHOOD_MCP_TOKEN")
    if not token:
        print(
            "[ERROR] Set the ROBINHOOD_MCP_TOKEN environment variable first.\n"
            "  Windows:  $env:ROBINHOOD_MCP_TOKEN='<token>'\n"
            "  Unix:     export ROBINHOOD_MCP_TOKEN='<token>'"
        )
        sys.exit(1)

    adapter = RobinhoodMCPAdapter(bearer_token=token, dry_run=True)
    failed = 0

    # ── Step 1: Portfolio snapshot ─────────────────────────────────────────────
    print("\n[1] get_account_snapshot")
    try:
        snap = adapter.get_account_snapshot()
        assert snap.account_value >= 0
        assert snap.cash >= 0
        print(f"{PASS}  account_value=${snap.account_value:.2f}  "
              f"cash=${snap.cash:.2f}  buying_power=${snap.buying_power:.2f}")
    except Exception as e:
        print(f"{FAIL}  {e}")
        failed += 1

    # ── Step 2: Open equity positions ──────────────────────────────────────────
    print("\n[2] get_open_positions")
    try:
        positions = adapter.get_open_positions()
        print(f"{PASS}  {len(positions)} open position(s)")
        for p in positions:
            print(f"       {p.symbol}  qty={p.quantity}  avg_cost={p.average_buy_price}")
    except Exception as e:
        print(f"{FAIL}  {e}")
        failed += 1

    # ── Step 3: Open orders ────────────────────────────────────────────────────
    print("\n[3] get_open_orders")
    try:
        orders = adapter.get_open_orders()
        print(f"{PASS}  {len(orders)} open order(s)")
        for o in orders:
            print(f"       {o.symbol}  {o.side}  {o.state}  id={o.order_id}")
    except Exception as e:
        print(f"{FAIL}  {e}")
        failed += 1

    # ── Step 4: Quote ──────────────────────────────────────────────────────────
    print(f"\n[4] get_quote({TEST_SYMBOL})")
    try:
        quote = adapter.get_quote(TEST_SYMBOL)
        assert quote.bid > 0
        assert quote.ask > 0
        assert quote.ask >= quote.bid
        print(f"{PASS}  bid=${quote.bid:.2f}  ask=${quote.ask:.2f}  "
              f"last=${quote.last_trade_price:.2f}")
    except Exception as e:
        print(f"{FAIL}  {e}")
        failed += 1

    # ── Step 5: Position sizing constraints ────────────────────────────────────
    print("\n[5] compute_buy_constraints")
    try:
        c = adapter.compute_buy_constraints()
        print(f"{PASS}  can_add={c['can_add_position']}  "
              f"max_new_pos=${c['max_new_position_value']:.2f}  "
              f"open_positions={c['open_position_count']}")
    except Exception as e:
        print(f"{FAIL}  {e}")
        failed += 1

    # ── Step 6: Dry-run order (no real order sent) ─────────────────────────────
    print(f"\n[6] place_limit_order DRY-RUN ({TEST_SYMBOL} buy 1 @ $1.00)")
    try:
        result = adapter.place_limit_order(TEST_SYMBOL, "buy", 1, 1.00)
        assert result.success
        assert result.order_id == "DRY-RUN"
        print(f"{PASS}  dry-run order blocked correctly, id={result.order_id}")
    except Exception as e:
        print(f"{FAIL}  {e}")
        failed += 1

    # ── Step 7: Cancel stale orders (dry-run, nothing to cancel normally) ──────
    print("\n[7] cancel_stale_orders (dry-run)")
    try:
        cancelled = adapter.cancel_stale_orders()
        print(f"{PASS}  {len(cancelled)} stale order(s) would have been cancelled")
    except Exception as e:
        print(f"{FAIL}  {e}")
        failed += 1

    # ── Summary ────────────────────────────────────────────────────────────────
    print("\n" + "=" * 50)
    if failed == 0:
        print("ALL CHECKS PASSED.  Safe to proceed to dry_run=True live scan.")
        print("\nNext step: run the agent with dry_run=True for 3-5 sessions,")
        print("then set dry_run=False only after reviewing scan summaries.")
    else:
        print(f"{failed} CHECK(S) FAILED.  Fix errors above before live use.")

    return failed == 0


if __name__ == "__main__":
    ok = run()
    sys.exit(0 if ok else 1)
