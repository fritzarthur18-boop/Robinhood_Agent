"""
Mean Reversion Execution Engine
================================
Orchestrates the mean-reversion strategy:
- Evaluates exit signals for all open positions
- Scans entry candidates using MeanReversionValidator
- Places/cancels orders via RobinhoodMCPAdapter
- Generates scan summaries

Exit signals (ANY triggers sell):
- Price >= SMA20 (take profit)
- Price >= entry +5% (hard profit cap)
- Price <= entry -4% (hard stop-loss)
- RSI > 55 (momentum recovered)
- Position held >= 10 trading days (time stop)
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import pandas as pd
import yfinance as yf

from robinhood_mcp_adapter import RobinhoodMCPAdapter, Position, Quote


# ── Exit result ────────────────────────────────────────────────────────────────
@dataclass
class ExitSignal:
    should_exit: bool
    reasons: List[str] = field(default_factory=list)
    snapshot: Dict = field(default_factory=dict)


@dataclass
class TradeAction:
    action: str  # "buy" | "sell" | "skip"
    symbol: str
    quantity: float = 0.0
    limit_price: float = 0.0
    reason: str = ""


@dataclass
class ScanResult:
    timestamp: dt.datetime
    candidates_found: int
    positions_opened: List[Dict]
    positions_closed: List[Dict]
    open_positions: List[str]
    account_cash: float
    account_value: float
    errors: List[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            f"\nSCAN SUMMARY — {self.timestamp.strftime('%Y-%m-%d %H:%M:%S ET')}",
            f"Candidates found: {self.candidates_found}",
            f"Positions opened: {len(self.positions_opened)}",
        ]
        for p in self.positions_opened:
            lines.append(
                f"  {p['symbol']} | entry ${p['entry_price']:.2f} | "
                f"size ${p['position_value']:.2f}"
            )
        lines.append(f"Positions closed: {len(self.positions_closed)}")
        for p in self.positions_closed:
            pnl = p.get("pnl", 0)
            pnl_pct = p.get("pnl_pct", 0)
            lines.append(
                f"  {p['symbol']} | {p['exit_reason']} | "
                f"P&L ${pnl:+,.2f} ({pnl_pct:+.2f}%)"
            )
        lines.append(
            f"Current open positions: {', '.join(self.open_positions) if self.open_positions else 'none'}"
        )
        lines.append(
            f"Account cash remaining: ${self.account_cash:,.2f} "
            f"({self.account_cash / self.account_value * 100:.1f}%)"
        )
        if self.errors:
            lines.append("\nERRORS:")
            for e in self.errors:
                lines.append(f"  ⚠ {e}")
        return "\n".join(lines)


# ── Main engine ────────────────────────────────────────────────────────────────
class MeanReversionExecutionEngine:
    """
    Orchestrates the full mean-reversion strategy workflow:
    1. Cancel stale orders
    2. Evaluate exits for open positions
    3. Scan entry candidates
    4. Size and place orders (if not dry-run)
    """

    def __init__(
        self,
        adapter: RobinhoodMCPAdapter,
        validator,  # MeanReversionValidator instance
    ):
        self.adapter = adapter
        self.validator = validator
        self.position_metadata: Dict[str, Dict] = {}  # Track entry timestamps

    # ── Exit signal evaluation ─────────────────────────────────────────────────
    def _get_daily_bars_yf(
        self, ticker: str, end: dt.date, lookback_days: int = 60
    ) -> pd.DataFrame:
        """Fetch recent adjusted daily bars from Yahoo Finance."""
        start = end - dt.timedelta(days=lookback_days)
        hist = yf.Ticker(ticker).history(
            start=start.isoformat(),
            end=(end + dt.timedelta(days=1)).isoformat(),
            auto_adjust=True,
            actions=False,
            interval="1d",
        )
        if hist is None or hist.empty:
            return pd.DataFrame()

        hist = hist.reset_index()
        date_col = "Date" if "Date" in hist.columns else "Datetime"
        out = pd.DataFrame(
            {
                "ts": pd.to_datetime(hist[date_col], utc=True),
                "close": hist["Close"].astype(float),
            }
        )
        return out.sort_values("ts").reset_index(drop=True)

    @staticmethod
    def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
        import numpy as np
        delta = series.diff()
        gain = delta.clip(lower=0).rolling(period).mean()
        loss = (-delta.clip(upper=0)).rolling(period).mean()
        rs = gain / loss.replace(0, np.nan)
        return 100 - (100 / (1 + rs))

    def evaluate_exit(
        self,
        position: Position,
        quote: Quote,
        today: dt.date,
    ) -> ExitSignal:
        """
        Returns ExitSignal with should_exit=True if ANY exit rule triggers:
        - Price >= SMA20
        - Price >= entry +5%
        - Price <= entry -4%
        - RSI > 55
        - Position held >= 10 trading days
        """
        reasons = []
        snapshot = {
            "symbol": position.symbol,
            "current_price": quote.last_trade_price,
            "entry_price": position.average_buy_price,
        }

        current = quote.last_trade_price
        entry = position.average_buy_price

        # Profit/loss checks
        gain_pct = ((current - entry) / entry) * 100
        snapshot["gain_pct"] = round(gain_pct, 2)

        if gain_pct >= 5.0:
            reasons.append(f"Price +{gain_pct:.2f}% above entry (profit cap)")
        if gain_pct <= -4.0:
            reasons.append(f"Price {gain_pct:.2f}% below entry (stop-loss)")

        # Fetch bars for SMA20 and RSI
        try:
            df = self._get_daily_bars_yf(position.symbol, end=today, lookback_days=60)
            if len(df) >= 20:
                df["sma20"] = df["close"].rolling(20).mean()
                df["rsi14"] = self._rsi(df["close"], 14)
                row = df.iloc[-1]
                sma20 = float(row["sma20"])
                rsi14 = float(row["rsi14"])

                snapshot["sma20"] = round(sma20, 4)
                snapshot["rsi14"] = round(rsi14, 2)

                if current >= sma20:
                    reasons.append(f"Price reverted to SMA20 (${sma20:.2f})")
                if rsi14 > 55:
                    reasons.append(f"RSI {rsi14:.1f} crossed above 55")
            else:
                reasons.append("Insufficient bars for exit signal calculation")
        except Exception as exc:
            reasons.append(f"Exit signal fetch error: {exc}")

        # Time stop (placeholder — requires tracking entry timestamps)
        meta = self.position_metadata.get(position.symbol, {})
        entry_date = meta.get("entry_date")
        if entry_date:
            days_held = (today - entry_date).days
            snapshot["days_held"] = days_held
            if days_held >= 10:
                reasons.append(f"Position held {days_held} days (time stop)")

        return ExitSignal(
            should_exit=len(reasons) > 0,
            reasons=reasons,
            snapshot=snapshot,
        )

    # ── Position sizing ────────────────────────────────────────────────────────
    def compute_entry_size(
        self, symbol: str, current_price: float
    ) -> Optional[int]:
        """
        Returns share quantity to buy, respecting max position size and cash reserve.
        Returns None if constraints prevent entry.
        """
        constraints = self.adapter.compute_buy_constraints()
        if not constraints["can_add_position"]:
            return None

        max_value = constraints["max_new_position_value"]
        if max_value < current_price:
            return None

        qty = int(max_value / current_price)
        return qty if qty > 0 else None

    # ── Main scan orchestration ────────────────────────────────────────────────
    def run_scan(
        self,
        candidate_symbols: List[str],
        now_et: dt.datetime,
    ) -> ScanResult:
        """
        Full scan workflow:
        1. Cancel stale unfilled orders
        2. Evaluate exits for all open positions
        3. Check entry candidates against validator
        4. Place buy/sell orders (if not dry_run)
        5. Return scan summary
        """
        today = now_et.date()
        errors = []
        positions_opened = []
        positions_closed = []

        # ── Step 1: Cancel stale orders ────────────────────────────────────────
        try:
            cancelled = self.adapter.cancel_stale_orders()
            if cancelled:
                print(f"[INFO] Cancelled {len(cancelled)} stale order(s)")
        except Exception as exc:
            errors.append(f"Stale order cleanup failed: {exc}")

        # ── Step 2: Evaluate exits ─────────────────────────────────────────────
        try:
            positions = self.adapter.get_open_positions()
            for pos in positions:
                quote = self.adapter.get_quote(pos.symbol)
                exit_sig = self.evaluate_exit(pos, quote, today)

                if exit_sig.should_exit:
                    # Sell limit at ask - $0.01
                    sell_price = max(quote.ask - 0.01, quote.bid)
                    qty = int(pos.shares_available_for_sells)

                    result = self.adapter.place_limit_order(
                        pos.symbol, "sell", qty, sell_price
                    )

                    pnl = (quote.last_trade_price - pos.average_buy_price) * qty
                    pnl_pct = (
                        (quote.last_trade_price - pos.average_buy_price)
                        / pos.average_buy_price
                        * 100
                    )

                    positions_closed.append(
                        {
                            "symbol": pos.symbol,
                            "exit_reason": " | ".join(exit_sig.reasons),
                            "quantity": qty,
                            "sell_price": sell_price,
                            "pnl": pnl,
                            "pnl_pct": pnl_pct,
                            "order_id": result.order_id,
                            "success": result.success,
                        }
                    )
        except Exception as exc:
            errors.append(f"Exit evaluation failed: {exc}")

        # ── Step 3: Scan entry candidates ──────────────────────────────────────
        candidates_found = 0
        for symbol in candidate_symbols:
            try:
                validation = self.validator.validate(symbol, now_et)
                if validation.allowed:
                    candidates_found += 1
                    quote = self.adapter.get_quote(symbol)
                    qty = self.compute_entry_size(symbol, quote.last_trade_price)

                    if qty:
                        # Buy limit at bid + $0.01
                        buy_price = quote.bid + 0.01
                        result = self.adapter.place_limit_order(
                            symbol, "buy", qty, buy_price
                        )

                        positions_opened.append(
                            {
                                "symbol": symbol,
                                "entry_price": buy_price,
                                "quantity": qty,
                                "position_value": qty * buy_price,
                                "order_id": result.order_id,
                                "success": result.success,
                            }
                        )

                        # Track entry metadata
                        self.position_metadata[symbol] = {"entry_date": today}
                    else:
                        print(
                            f"[SKIP] {symbol} passed validation but sizing blocked"
                        )
            except Exception as exc:
                errors.append(f"Entry scan failed for {symbol}: {exc}")

        # ── Step 4: Build result ───────────────────────────────────────────────
        try:
            snap = self.adapter.get_account_snapshot()
            current_positions = self.adapter.get_open_positions()
            open_symbols = [p.symbol for p in current_positions]
        except Exception as exc:
            errors.append(f"Account snapshot fetch failed: {exc}")
            snap = type("Snap", (), {"cash": 0, "account_value": 1})()
            open_symbols = []

        return ScanResult(
            timestamp=now_et,
            candidates_found=candidates_found,
            positions_opened=positions_opened,
            positions_closed=positions_closed,
            open_positions=open_symbols,
            account_cash=snap.cash,
            account_value=snap.account_value,
            errors=errors,
        )
