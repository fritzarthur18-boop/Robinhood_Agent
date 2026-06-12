#!/usr/bin/env python3
"""
Options Scout — flags & ranks cheap, high-risk options candidates.

Pipeline:
  1. Load ticker universe (CLI args or watchlist.txt)
  2. Pull recent news per ticker; score catalyst strength & direction
     (uses Claude API if ANTHROPIC_API_KEY is set, else keyword heuristic)
  3. Compute technical signals (RSI, volume spike, short-term momentum)
  4. Screen options chains for low-premium contracts that pass
     liquidity/spread filters, directionally matched to the signal
  5. Composite-score and rank; print table + write candidates.csv

This tool NEVER places trades. It is a research screener.
Not financial advice. Cheap OTM options frequently expire worthless —
size positions assuming total loss of premium.

Requires: pip install yfinance pandas numpy anthropic
Claude API docs: https://docs.claude.com/en/api/overview

Usage:
  python options_scout.py AAPL TSLA AMD
  python options_scout.py --watchlist watchlist.txt --max-cost 75
"""

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yfinance as yf

# ----------------------------- Config ---------------------------------


@dataclass
class Config:
    max_cost: float = 100.0          # max premium per contract, in dollars
    min_dte: int = 7                 # min days to expiration
    max_dte: int = 45                # max days to expiration
    min_open_interest: int = 200     # liquidity floor
    min_volume: int = 50             # today's contract volume floor
    max_spread_pct: float = 0.20     # (ask-bid)/mid must be under this
    min_abs_delta: float = 0.10      # avoid lottery tickets w/ ~0 delta
    max_abs_delta: float = 0.40      # stay OTM (that's the cheap zone)
    news_lookback_hours: int = 48
    top_n: int = 15
    out_csv: str = "candidates.csv"
    use_llm: bool = field(default_factory=lambda: bool(os.environ.get("ANTHROPIC_API_KEY")))


# ------------------------- News & catalysts ---------------------------

BULLISH_WORDS = {
    "beat", "beats", "surge", "upgrade", "upgraded", "raises", "record",
    "approval", "approved", "breakthrough", "partnership", "buyback",
    "acquisition", "outperform", "strong", "growth", "wins", "contract",
}
BEARISH_WORDS = {
    "miss", "misses", "plunge", "downgrade", "downgraded", "cuts", "probe",
    "lawsuit", "recall", "investigation", "warns", "warning", "layoffs",
    "bankruptcy", "halted", "fraud", "weak", "decline", "delisting",
}


def fetch_news(ticker: yf.Ticker, lookback_hours: int) -> list[dict]:
    """Return recent news items as [{title, age_hrs}], newest first."""
    items = []
    now = datetime.now(timezone.utc)
    try:
        raw = ticker.news or []
    except Exception:
        raw = []
    for item in raw:
        content = item.get("content", item)  # yfinance schema varies by version
        title = content.get("title") or ""
        ts = content.get("pubDate") or item.get("providerPublishTime")
        try:
            if isinstance(ts, (int, float)):
                pub = datetime.fromtimestamp(ts, tz=timezone.utc)
            else:
                pub = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
            age = (now - pub).total_seconds() / 3600
        except Exception:
            age = lookback_hours  # unknown age -> treat as edge of window
        if title and age <= lookback_hours:
            items.append({"title": title, "age_hrs": round(age, 1)})
    return items


def score_news_keywords(headlines: list[str]) -> tuple[float, str]:
    """Fallback scorer. Returns (catalyst_score 0..1, direction)."""
    bull = bear = 0
    for h in headlines:
        words = set(h.lower().replace(",", " ").split())
        bull += len(words & BULLISH_WORDS)
        bear += len(words & BEARISH_WORDS)
    total = bull + bear
    if total == 0:
        return 0.0, "neutral"
    direction = "bullish" if bull > bear else "bearish" if bear > bull else "neutral"
    # More hits and more lopsided = stronger catalyst signal
    strength = min(1.0, total / 5) * (abs(bull - bear) / total)
    return round(strength, 2), direction


def score_news_llm(symbol: str, headlines: list[str]) -> tuple[float, str]:
    """Use Claude to judge catalyst strength/direction. Falls back on error."""
    import anthropic  # pip install anthropic

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
    prompt = (
        f"Headlines for {symbol} from the last 2 days:\n"
        + "\n".join(f"- {h}" for h in headlines[:12])
        + "\n\nAssess whether these represent a meaningful near-term price "
        "catalyst. Respond with ONLY a JSON object, no markdown fences:\n"
        '{"catalyst_score": <float 0-1>, "direction": '
        '"bullish"|"bearish"|"neutral", "reason": "<one short sentence>"}'
    )
    try:
        msg = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(b.text for b in msg.content if b.type == "text")
        data = json.loads(text.replace("```json", "").replace("```", "").strip())
        return float(data["catalyst_score"]), str(data["direction"])
    except Exception as e:
        print(f"  [warn] LLM scoring failed for {symbol} ({e}); using keywords")
        return score_news_keywords(headlines)


# ------------------------- Technical signals --------------------------


def technicals(ticker: yf.Ticker) -> dict | None:
    """RSI(14), 5-day momentum, volume spike ratio from 3 months of dailies."""
    try:
        hist = ticker.history(period="3mo", interval="1d")
    except Exception:
        return None
    if hist is None or len(hist) < 20:
        return None

    close, vol = hist["Close"], hist["Volume"]
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = float((100 - 100 / (1 + rs)).iloc[-1])

    momentum_5d = float(close.iloc[-1] / close.iloc[-6] - 1)
    vol_spike = float(vol.iloc[-1] / max(vol.iloc[-21:-1].mean(), 1))

    return {
        "price": round(float(close.iloc[-1]), 2),
        "rsi": round(rsi, 1),
        "momentum_5d": round(momentum_5d, 4),
        "vol_spike": round(vol_spike, 2),
    }


# -------------------------- Options screen ----------------------------


def approx_delta(spot: float, strike: float, dte: int, is_call: bool, iv: float) -> float:
    """Rough Black-Scholes delta (r=0) — good enough for screening."""
    from math import erf, log, sqrt

    t = max(dte, 1) / 365
    iv = max(iv, 0.05)
    d1 = (log(spot / strike) + 0.5 * iv**2 * t) / (iv * sqrt(t))
    n = 0.5 * (1 + erf(d1 / sqrt(2)))
    return n if is_call else n - 1


def screen_chain(ticker: yf.Ticker, spot: float, direction: str, cfg: Config) -> list[dict]:
    """Return contracts matching the direction that pass all filters."""
    out = []
    is_call = direction == "bullish"
    today = datetime.now().date()
    try:
        expiries = ticker.options or []
    except Exception:
        return out

    for exp in expiries:
        dte = (datetime.strptime(exp, "%Y-%m-%d").date() - today).days
        if not (cfg.min_dte <= dte <= cfg.max_dte):
            continue
        try:
            chain = ticker.option_chain(exp)
        except Exception:
            continue
        df = chain.calls if is_call else chain.puts

        for _, r in df.iterrows():
            bid, ask = float(r.get("bid") or 0), float(r.get("ask") or 0)
            if bid <= 0 or ask <= 0:
                continue
            mid = (bid + ask) / 2
            cost = mid * 100
            spread_pct = (ask - bid) / mid
            oi = int(r.get("openInterest") or 0)
            vol = int(r.get("volume") or 0)
            iv = float(r.get("impliedVolatility") or 0)
            strike = float(r["strike"])
            delta = approx_delta(spot, strike, dte, is_call, iv)

            if cost > cfg.max_cost or spread_pct > cfg.max_spread_pct:
                continue
            if oi < cfg.min_open_interest or vol < cfg.min_volume:
                continue
            if not (cfg.min_abs_delta <= abs(delta) <= cfg.max_abs_delta):
                continue

            out.append({
                "contract": r.get("contractSymbol", ""),
                "type": "call" if is_call else "put",
                "strike": strike,
                "expiry": exp,
                "dte": dte,
                "cost_$": round(cost, 0),
                "spread_%": round(spread_pct * 100, 1),
                "oi": oi,
                "opt_vol": vol,
                "iv": round(iv, 2),
                "delta": round(delta, 2),
            })
    return out


# ----------------------------- Scoring --------------------------------


def composite_score(catalyst: float, tech: dict, contract: dict, direction: str) -> float:
    """0-100. Catalyst-led, confirmed by technicals, adjusted for contract quality."""
    s = 45 * catalyst  # news catalyst is the anchor

    # Technical confirmation in the catalyst's direction
    mom = tech["momentum_5d"]
    aligned = (direction == "bullish" and mom > 0) or (direction == "bearish" and mom < 0)
    s += 15 * min(abs(mom) / 0.05, 1.0) * (1 if aligned else -0.5)
    s += 10 * min(max(tech["vol_spike"] - 1, 0) / 2, 1.0)  # unusual volume
    rsi = tech["rsi"]
    if direction == "bullish" and rsi < 35:
        s += 5   # oversold + bullish catalyst
    if direction == "bearish" and rsi > 65:
        s += 5   # overbought + bearish catalyst

    # Contract quality: tighter spread, more liquidity, healthier delta
    s += 10 * (1 - contract["spread_%"] / 20)
    s += 5 * min(contract["oi"] / 2000, 1.0)
    s += 10 * (abs(contract["delta"]) - 0.10) / 0.30  # closer to 0.40 = likelier

    return round(max(0, min(100, s)), 1)


# ------------------------------ Main ----------------------------------


def run(symbols: list[str], cfg: Config) -> pd.DataFrame:
    rows = []
    scorer = score_news_llm if cfg.use_llm else (lambda s, h: score_news_keywords(h))
    print(f"News scoring: {'Claude API' if cfg.use_llm else 'keyword heuristic'}\n")

    for sym in symbols:
        sym = sym.upper().strip()
        print(f"Scanning {sym} ...")
        tk = yf.Ticker(sym)

        news = fetch_news(tk, cfg.news_lookback_hours)
        if not news:
            print("  no recent news — skipping")
            continue
        catalyst, direction = scorer(sym, [n["title"] for n in news])
        if direction == "neutral" or catalyst < 0.2:
            print(f"  weak/neutral catalyst ({catalyst}) — skipping")
            continue

        tech = technicals(tk)
        if tech is None:
            print("  no price history — skipping")
            continue

        contracts = screen_chain(tk, tech["price"], direction, cfg)
        print(f"  {direction} catalyst {catalyst} | {len(contracts)} contracts pass filters")

        for c in contracts:
            rows.append({
                "symbol": sym,
                "score": composite_score(catalyst, tech, c, direction),
                "direction": direction,
                "catalyst": catalyst,
                **c,
                "spot": tech["price"],
                "rsi": tech["rsi"],
                "mom_5d_%": round(tech["momentum_5d"] * 100, 1),
                "vol_spike": tech["vol_spike"],
                "top_headline": news[0]["title"][:80],
            })

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values("score", ascending=False).head(cfg.top_n).reset_index(drop=True)


def main() -> int:
    p = argparse.ArgumentParser(description="Rank cheap, catalyst-driven options candidates.")
    p.add_argument("symbols", nargs="*", help="Ticker symbols")
    p.add_argument("--watchlist", help="Path to a text file, one ticker per line")
    p.add_argument("--max-cost", type=float, default=100.0, help="Max premium per contract ($)")
    p.add_argument("--top", type=int, default=15, help="How many candidates to show")
    p.add_argument("--no-llm", action="store_true", help="Force keyword news scoring")
    args = p.parse_args()

    symbols = list(args.symbols)
    if args.watchlist:
        with open(args.watchlist) as f:
            symbols += [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    if not symbols:
        p.error("Provide tickers or --watchlist")

    cfg = Config(max_cost=args.max_cost, top_n=args.top)
    if args.no_llm:
        cfg.use_llm = False

    df = run(symbols, cfg)
    if df.empty:
        print("\nNo candidates passed the filters today.")
        return 0

    cols = ["score", "symbol", "direction", "contract", "cost_$", "dte",
            "delta", "iv", "spread_%", "oi", "catalyst", "rsi", "top_headline"]
    print("\n=== Ranked candidates (research only — NOT trade recommendations) ===")
    print(df[cols].to_string(index=False))
    df.to_csv(cfg.out_csv, index=False)
    print(f"\nFull detail written to {cfg.out_csv}")
    print("Reminder: |delta| roughly approximates the market-implied probability "
          "of finishing ITM — e.g. 0.20 delta ≈ ~20%. Most of these will expire "
          "worthless; size accordingly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
