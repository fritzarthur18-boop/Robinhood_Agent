#!/usr/bin/env python3
"""
options_scout.py — scan option chains for cheap, liquid contracts near the money.

Usage:
    pip install yfinance pandas numpy anthropic
    export ANTHROPIC_API_KEY=sk-...   # optional — enables Claude narrative analysis
    python options_scout.py AAPL TSLA AMD --max-cost 75
"""

import argparse
import logging
import math
import os
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional

import numpy as np
import pandas as pd
import yfinance as yf

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ── Data classes ──────────────────────────────────────────────────────────────

@dataclass
class OptionCandidate:
    ticker: str
    underlying_price: float
    option_type: str        # "call" or "put"
    expiry: str             # YYYY-MM-DD
    days_to_expiry: int
    strike: float
    last_price: float       # option mid-price per share
    contract_cost: float    # last_price × 100 (one standard contract)
    bid: float
    ask: float
    volume: int
    open_interest: int
    implied_volatility: float  # as percentage, e.g. 42.3
    # (strike − spot) / spot × 100 — positive = OTM for call, negative = OTM for put
    moneyness_pct: float
    score: float = 0.0

    @property
    def contract_id(self) -> str:
        flag = "C" if self.option_type == "call" else "P"
        return f"{self.ticker} {self.expiry} {self.strike:.0f}{flag}"


@dataclass
class TickerResult:
    ticker: str
    spot: float
    candidates: list[OptionCandidate] = field(default_factory=list)
    error: Optional[str] = None


# ── Scoring ───────────────────────────────────────────────────────────────────

def _score(c: OptionCandidate) -> float:
    """
    Higher is better. Combines four independent dimensions (max 100 pts):
      - Liquidity     0–40 pts  log-scaled volume + open interest
      - Moneyness     0–30 pts  reward near-ATM, penalise deep OTM/ITM
      - DTE           0–20 pts  sweet spot 21–60 days
      - Spread        0–10 pts  tight bid/ask relative to mid
    """
    # Liquidity (0–40)
    liq = math.log1p(c.volume) * 2.0 + math.log1p(c.open_interest)
    liq_score = min(liq, 40.0)

    # Moneyness (0–30) — each percentage point away from ATM costs 3 pts
    money_score = max(0.0, 30.0 - abs(c.moneyness_pct) * 3.0)

    # DTE sweet spot (0–20)
    dte = c.days_to_expiry
    if 21 <= dte <= 60:
        dte_score = 20.0
    elif dte < 21:
        dte_score = max(0.0, dte / 21.0 * 15.0)
    else:
        dte_score = max(0.0, 20.0 - (dte - 60) * 0.2)

    # Spread quality (0–10) — spread% from mid
    mid = (c.bid + c.ask) / 2.0 if c.bid > 0 and c.ask > 0 else c.last_price
    if mid > 0 and c.bid > 0:
        spread_pct = (c.ask - c.bid) / mid * 100.0
        spread_score = max(0.0, 10.0 - spread_pct)
    else:
        spread_score = 0.0

    return liq_score + money_score + dte_score + spread_score


# ── Data fetching ─────────────────────────────────────────────────────────────

def _fetch_ticker(ticker: str, max_cost: float) -> TickerResult:
    """Download the options chain for *ticker* and return filtered candidates."""
    try:
        t = yf.Ticker(ticker)
        hist = t.history(period="2d")
        if hist.empty:
            return TickerResult(ticker=ticker, spot=0.0, error="No price data returned")
        spot = float(hist["Close"].iloc[-1])
    except Exception as exc:
        return TickerResult(ticker=ticker, spot=0.0, error=str(exc))

    expirations = t.options
    if not expirations:
        return TickerResult(ticker=ticker, spot=spot, error="No option expirations available")

    today = date.today()
    candidates: list[OptionCandidate] = []

    # Scan the nearest four expirations (≈ 0–90 days for most liquid tickers)
    for expiry_str in expirations[:4]:
        try:
            chain = t.option_chain(expiry_str)
        except Exception as exc:
            log.debug("%s %s chain fetch error: %s", ticker, expiry_str, exc)
            continue

        expiry_date = datetime.strptime(expiry_str, "%Y-%m-%d").date()
        dte = (expiry_date - today).days
        if dte < 1:
            continue

        for opt_type, df in (("call", chain.calls), ("put", chain.puts)):
            if df is None or df.empty:
                continue
            for _, row in df.iterrows():
                bid  = float(row.get("bid", 0) or 0)
                ask  = float(row.get("ask", 0) or 0)
                last = float(row.get("lastPrice", 0) or 0)

                # Prefer mid-price over last (staler) when both sides are quoted
                mid = (bid + ask) / 2.0 if bid > 0 and ask > 0 else last
                if mid <= 0:
                    continue

                cost = mid * 100.0  # 1 standard contract = 100 shares
                if cost > max_cost:
                    continue

                strike = float(row.get("strike", 0) or 0)
                if strike <= 0:
                    continue

                # moneyness: positive → OTM for call, negative → OTM for put
                moneyness = (strike - spot) / spot * 100.0

                cand = OptionCandidate(
                    ticker=ticker,
                    underlying_price=spot,
                    option_type=opt_type,
                    expiry=expiry_str,
                    days_to_expiry=dte,
                    strike=strike,
                    last_price=mid,
                    contract_cost=cost,
                    bid=bid,
                    ask=ask,
                    volume=int(row.get("volume", 0) or 0),
                    open_interest=int(row.get("openInterest", 0) or 0),
                    implied_volatility=float(row.get("impliedVolatility", 0) or 0) * 100.0,
                    moneyness_pct=moneyness,
                )
                cand.score = _score(cand)
                candidates.append(cand)

    candidates.sort(key=lambda c: c.score, reverse=True)
    return TickerResult(ticker=ticker, spot=spot, candidates=candidates)


# ── Display ───────────────────────────────────────────────────────────────────

_COL_WIDTH = 94

def _print_results(results: list[TickerResult], top_n: int = 5) -> None:
    sep = "─" * _COL_WIDTH
    print(f"\n{'OPTIONS SCOUT':^{_COL_WIDTH}}")
    print(sep)

    for r in results:
        if r.error:
            print(f"\n  {r.ticker:<6}  ERROR: {r.error}")
            continue

        print(f"\n  {r.ticker:<6}  underlying ${r.spot:.2f}")
        top = r.candidates[:top_n]
        if not top:
            print("  No contracts met the cost filter.")
            continue

        hdr = (
            f"  {'Contract':<24} {'Type':<5} {'Strike':>7} {'DTE':>4} "
            f"{'Mid':>6} {'Cost':>6} {'Volume':>7} {'OI':>8} "
            f"{'IV%':>6} {'Δmoney%':>8} {'Score':>6}"
        )
        print(hdr)
        print("  " + "─" * 90)
        for c in top:
            print(
                f"  {c.contract_id:<24} {c.option_type:<5} ${c.strike:>6.1f} "
                f"{c.days_to_expiry:>4}d "
                f"${c.last_price:>5.2f} ${c.contract_cost:>5.0f} "
                f"{c.volume:>7,} {c.open_interest:>8,} "
                f"{c.implied_volatility:>5.1f}% "
                f"{c.moneyness_pct:>+7.1f}% "
                f"{c.score:>6.1f}"
            )

    print(f"\n{sep}\n")


# ── Claude narrative analysis ─────────────────────────────────────────────────

def _build_data_summary(results: list[TickerResult], max_cost: float) -> str:
    lines = [f"Options Scout scan — max contract cost ${max_cost:.0f}\n"]
    for r in results:
        if r.error:
            lines.append(f"{r.ticker}: scan error — {r.error}")
            continue
        lines.append(f"\n{r.ticker} (underlying ${r.spot:.2f}) — top scored candidates:")
        for c in r.candidates[:5]:
            lines.append(
                f"  {c.contract_id}  type={c.option_type}  DTE={c.days_to_expiry}"
                f"  mid=${c.last_price:.2f}  cost=${c.contract_cost:.0f}"
                f"  vol={c.volume:,}  OI={c.open_interest:,}"
                f"  IV={c.implied_volatility:.1f}%"
                f"  moneyness={c.moneyness_pct:+.1f}%  score={c.score:.1f}"
            )
        if not r.candidates:
            lines.append("  No contracts met the filter.")
    return "\n".join(lines)


def _claude_analysis(results: list[TickerResult], max_cost: float) -> None:
    """Stream a Claude narrative for the top candidates (requires ANTHROPIC_API_KEY)."""
    try:
        import anthropic
    except ImportError:
        log.warning("'anthropic' package not installed — skipping AI analysis")
        return

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        log.info("ANTHROPIC_API_KEY not set — skipping AI analysis (pass --no-ai to suppress this)")
        return

    data_summary = _build_data_summary(results, max_cost)

    system = (
        "You are a concise options trading analyst. "
        "Given a list of scored option contracts, identify the 2–3 most interesting opportunities "
        "and explain the key rationale: liquidity profile, moneyness, IV environment, "
        "and risk/reward characteristics. "
        "Be contract-specific (use the contract ID). Flag any notable concerns. "
        "Keep the total response under 300 words. Use plain text, no markdown headers."
    )

    user_msg = (
        f"Here are the top-scoring option contracts found under a ${max_cost:.0f}/contract budget:\n\n"
        f"{data_summary}\n\n"
        "Which 2–3 contracts stand out as the most actionable, and why? "
        "What are the primary risks for each pick?"
    )

    client = anthropic.Anthropic(api_key=api_key)

    print("── Claude Analysis " + "─" * (_COL_WIDTH - 19))
    try:
        with client.messages.stream(
            model="claude-opus-4-8",
            max_tokens=600,
            thinking={"type": "adaptive"},
            system=system,
            messages=[{"role": "user", "content": user_msg}],
        ) as stream:
            for text in stream.text_stream:
                print(text, end="", flush=True)
    except anthropic.AuthenticationError:
        log.error("Invalid ANTHROPIC_API_KEY — skipping AI analysis")
        return
    except anthropic.RateLimitError:
        log.error("Claude rate limit hit — skipping AI analysis")
        return
    except Exception as exc:
        log.error("Claude API error: %s", exc)
        return

    print("\n" + "─" * _COL_WIDTH + "\n")


# ── CLI entry point ───────────────────────────────────────────────────────────

def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="options_scout",
        description="Scan option chains for cheap, liquid contracts near the money.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python options_scout.py AAPL TSLA AMD --max-cost 75\n"
            "  python options_scout.py SPY QQQ --max-cost 200 --top 10\n"
            "  python options_scout.py NVDA --max-cost 50 --no-ai\n"
        ),
    )
    p.add_argument(
        "tickers", nargs="+", metavar="TICKER",
        help="One or more stock tickers (e.g. AAPL TSLA AMD)",
    )
    p.add_argument(
        "--max-cost", type=float, default=100.0, metavar="DOLLARS",
        help="Maximum total contract cost in $ (mid-price × 100). Default: 100",
    )
    p.add_argument(
        "--top", type=int, default=5, metavar="N",
        help="Number of top candidates to display per ticker. Default: 5",
    )
    p.add_argument(
        "--no-ai", action="store_true",
        help="Skip the Claude AI narrative even if ANTHROPIC_API_KEY is set",
    )
    p.add_argument(
        "--verbose", "-v", action="store_true",
        help="Enable debug-level logging",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    tickers = [t.upper().strip() for t in args.tickers]
    log.info("Scanning %s  max-cost=$%.0f", ", ".join(tickers), args.max_cost)

    results: list[TickerResult] = []
    for ticker in tickers:
        log.info("Fetching %s …", ticker)
        r = _fetch_ticker(ticker, args.max_cost)
        results.append(r)
        if r.error:
            log.warning("%s: %s", ticker, r.error)
        else:
            log.info("%s: spot=%.2f  candidates=%d", ticker, r.spot, len(r.candidates))

    _print_results(results, top_n=args.top)

    if not args.no_ai:
        _claude_analysis(results, args.max_cost)

    return 0


if __name__ == "__main__":
    sys.exit(main())
