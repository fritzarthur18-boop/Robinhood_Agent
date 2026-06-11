#!/usr/bin/env python3
"""
Mean Reversion Scan Runner
===========================
Executes a single scan of the mean-reversion strategy:
- Evaluates exits for all open positions
- Scans entry candidates from a predefined universe
- Generates and displays a scan summary

Environment variables required:
    ROBINHOOD_MCP_TOKEN    — OAuth bearer token for Robinhood MCP
    POLYGON_API_KEY        — Polygon.io API key for price data

Default mode: REPORT-ONLY (dry_run=True)
To enable live trading, the user must explicitly set dry_run=False in the code.

Usage:
    # Windows PowerShell
    $env:ROBINHOOD_MCP_TOKEN='<token>'
    $env:POLYGON_API_KEY='<key>'
    python scan_runner.py

    # Unix/Linux/macOS
    export ROBINHOOD_MCP_TOKEN='<token>'
    export POLYGON_API_KEY='<key>'
    python scan_runner.py
"""

import datetime as dt
import os
import sys
import zoneinfo

from mean_reversion_validator import MeanReversionValidator
from mean_reversion_execution_engine import MeanReversionExecutionEngine
from robinhood_mcp_adapter import RobinhoodMCPAdapter


# ── Candidate universe ─────────────────────────────────────────────────────────
# Large-cap US equities with high liquidity (suitable for mean reversion)
CANDIDATE_UNIVERSE = [
    # Mega-cap tech
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA",
    # Large-cap tech
    "AMD", "INTC", "NFLX", "CRM", "ADBE", "ORCL", "CSCO",
    # Finance
    "JPM", "BAC", "WFC", "GS", "MS", "C", "AXP",
    # Healthcare
    "JNJ", "UNH", "PFE", "ABBV", "TMO", "MRK", "LLY",
    # Consumer
    "WMT", "HD", "DIS", "NKE", "MCD", "SBUX", "TGT",
    # Industrials
    "CAT", "BA", "GE", "MMM", "UPS", "HON", "RTX",
    # Energy
    "XOM", "CVX", "COP", "SLB", "EOG",
    # Utilities / Staples
    "PG", "KO", "PEP", "COST",
]


def main():
    # ── 1. Environment checks ──────────────────────────────────────────────────
    mcp_token = os.environ.get("ROBINHOOD_MCP_TOKEN")
    polygon_key = os.environ.get("POLYGON_API_KEY")

    if not mcp_token:
        print(
            "[ERROR] Missing ROBINHOOD_MCP_TOKEN environment variable.\n"
            "  Windows:  $env:ROBINHOOD_MCP_TOKEN='<token>'\n"
            "  Unix:     export ROBINHOOD_MCP_TOKEN='<token>'"
        )
        sys.exit(1)

    if not polygon_key:
        print(
            "[ERROR] Missing POLYGON_API_KEY environment variable.\n"
            "  Windows:  $env:POLYGON_API_KEY='<key>'\n"
            "  Unix:     export POLYGON_API_KEY='<key>'"
        )
        sys.exit(1)

    # ── 2. Initialize components ───────────────────────────────────────────────
    print("[INIT] Initializing mean-reversion strategy components...")

    validator = MeanReversionValidator(polygon_api_key=polygon_key)
    adapter = RobinhoodMCPAdapter(bearer_token=mcp_token, dry_run=True)
    engine = MeanReversionExecutionEngine(adapter=adapter, validator=validator)

    mode = "REPORT-ONLY (dry_run=True)" if adapter.dry_run else "LIVE TRADING"
    print(f"[MODE] {mode}")
    print(f"[ACCOUNT] Agentic (••••{adapter.account_number[-4:]})")

    # ── 3. Pre-flight check: drawdown guard ────────────────────────────────────
    try:
        snap = adapter.get_account_snapshot()
        print(
            f"[ACCOUNT] Value: ${snap.account_value:,.2f}  |  "
            f"Cash: ${snap.cash:,.2f}  |  Buying Power: ${snap.buying_power:,.2f}"
        )

        # Drawdown guard (requires baseline — placeholder for now)
        # In production, store starting_value in a config file and compare
        # if snap.account_value < 0.85 * starting_value:
        #     print("[HALT] Account down ≥15% from starting value. Pausing new entries.")
        #     sys.exit(1)
    except Exception as exc:
        print(f"[ERROR] Pre-flight account snapshot failed: {exc}")
        sys.exit(1)

    # ── 4. Determine current ET time ───────────────────────────────────────────
    et_tz = zoneinfo.ZoneInfo("America/New_York")
    now_et = dt.datetime.now(et_tz)
    print(f"[TIME] Scan started at {now_et.strftime('%Y-%m-%d %H:%M:%S %Z')}")

    # ── 5. Run scan ────────────────────────────────────────────────────────────
    print(f"[SCAN] Scanning {len(CANDIDATE_UNIVERSE)} candidates...")
    result = engine.run_scan(candidate_symbols=CANDIDATE_UNIVERSE, now_et=now_et)

    # ── 6. Display summary ─────────────────────────────────────────────────────
    print(result.summary())

    # ── 7. Exit code ───────────────────────────────────────────────────────────
    if result.errors:
        print(
            f"\n[WARNING] Scan completed with {len(result.errors)} error(s). "
            "Review above."
        )
        return 1
    else:
        print("\n[SUCCESS] Scan completed successfully.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
