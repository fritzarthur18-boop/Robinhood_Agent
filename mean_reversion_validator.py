"""
Mean Reversion Validator
========================
Validates a ticker against all entry-signal and universe rules before
the execution engine is allowed to size or place a buy order.

Data sources
------------
- Historical OHLCV (adjusted):  Polygon.io Aggregates API
- Earnings calendar:            Yahoo Finance via yfinance
- Trading-day calendar:         pandas_market_calendars (NYSE)
- Market cap / metadata:        Polygon.io Ticker Details API

Environment variables
---------------------
    POLYGON_API_KEY   — required for price bars and ticker details
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np
import pandas as pd
import pandas_market_calendars as mcal
import yfinance as yf
from polygon import RESTClient


# ── Result container ───────────────────────────────────────────────────────────
@dataclass
class ValidationResult:
    allowed: bool
    reasons: List[str] = field(default_factory=list)
    snapshot: dict = field(default_factory=dict)

    def summary(self) -> str:
        status = "PASS" if self.allowed else "FAIL"
        lines = [f"[{status}] {self.snapshot.get('ticker', '?')}"]
        for k, v in self.snapshot.items():
            if k == "ticker":
                continue
            lines.append(f"  {k}: {v}")
        if self.reasons:
            lines.append("  Blocked reasons:")
            for r in self.reasons:
                lines.append(f"    - {r}")
        return "\n".join(lines)


# ── Main validator ─────────────────────────────────────────────────────────────
class MeanReversionValidator:
    def __init__(self, polygon_api_key: str):
        self.client = RESTClient(polygon_api_key)
        self.nyse = mcal.get_calendar("NYSE")

    # ── Calendar helpers ───────────────────────────────────────────────────────
    def _trading_sessions(self, start: dt.date, n: int = 10) -> pd.DatetimeIndex:
        """Return the next n NYSE trading sessions on or after start."""
        end = start + dt.timedelta(days=n * 2 + 14)
        sched = self.nyse.schedule(start_date=start, end_date=end)
        return sched.index[:n]

    def _is_options_expiration_friday(self, day: dt.date) -> bool:
        """Block the third Friday of every month (standard monthly OPEX)."""
        if day.weekday() != 4:
            return False
        first = day.replace(day=1)
        first_friday_offset = (4 - first.weekday()) % 7
        third_friday = first + dt.timedelta(days=first_friday_offset + 14)
        return day == third_friday

    def _is_day_before_holiday(self, today: dt.date) -> bool:
        """True when the next trading session is more than 1 calendar day away."""
        sessions = self._trading_sessions(today, n=2)
        if len(sessions) < 2:
            return False
        next_session = sessions[1].date()
        return (next_session - today).days > 1

    def _is_scan_window(self, now_et: dt.datetime) -> bool:
        t = now_et.time()
        return dt.time(10, 0) <= t <= dt.time(10, 30)

    def _is_blocked_close_window(self, now_et: dt.datetime) -> bool:
        t = now_et.time()
        return dt.time(15, 30) <= t <= dt.time(16, 0)

    # ── Earnings blackout via Yahoo Finance ────────────────────────────────────
    def has_earnings_within_5_sessions(
        self, ticker: str, today: dt.date
    ) -> bool:
        """
        Returns True when Yahoo Finance reports an earnings date within
        the next 5 NYSE trading sessions (T0 inclusive).

        yfinance surfaces the next earnings date in ticker.calendar under
        'Earnings Date'.  If the date cannot be determined, conservatively
        returns True (blocks the trade) to avoid entering ahead of surprises.
        """
        sessions = self._trading_sessions(today, n=5)
        if len(sessions) == 0:
            return True  # conservative block

        cutoff = sessions[-1].date()

        try:
            tk = yf.Ticker(ticker)
            cal = tk.calendar          # dict-like, may be empty
            if cal is None or len(cal) == 0:
                # yfinance returned nothing — treat as unknown, block to be safe
                return True

            # 'Earnings Date' can be a Timestamp, list, or None depending on version
            raw = cal.get("Earnings Date") if isinstance(cal, dict) else None
            if raw is None:
                # Newer yfinance versions store calendar as a DataFrame
                try:
                    raw = cal.loc["Earnings Date"].iloc[0]
                except (KeyError, IndexError, AttributeError):
                    return True  # unknown — block conservatively

            # Normalise to a date
            if isinstance(raw, (list, tuple)):
                raw = raw[0]
            earnings_date = pd.Timestamp(raw).date()

            return today <= earnings_date <= cutoff

        except Exception:
            # Any fetch/parse error → block conservatively
            return True

    # ── Historical bars from Polygon ───────────────────────────────────────────
    def _get_daily_bars(
        self, ticker: str, end: dt.date, lookback_days: int = 420
    ) -> pd.DataFrame:
        start = end - dt.timedelta(days=lookback_days)
        rows = []
        for agg in self.client.list_aggs(
            ticker=ticker,
            multiplier=1,
            timespan="day",
            from_=start.isoformat(),
            to=end.isoformat(),
            adjusted=True,
            sort="asc",
            limit=5000,
        ):
            rows.append(
                {
                    "ts": pd.to_datetime(agg.timestamp, unit="ms", utc=True),
                    "open": agg.open,
                    "high": agg.high,
                    "low": agg.low,
                    "close": agg.close,
                    "volume": agg.volume,
                }
            )
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(rows).sort_values("ts").reset_index(drop=True)

    def _get_daily_bars_yf(
        self, ticker: str, end: dt.date, lookback_days: int = 420
    ) -> pd.DataFrame:
        """Fallback adjusted daily bars from Yahoo Finance."""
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
        # yfinance may use "Date" or "Datetime"
        date_col = "Date" if "Date" in hist.columns else "Datetime"
        out = pd.DataFrame(
            {
                "ts": pd.to_datetime(hist[date_col], utc=True),
                "open": hist["Open"].astype(float),
                "high": hist["High"].astype(float),
                "low": hist["Low"].astype(float),
                "close": hist["Close"].astype(float),
                "volume": hist["Volume"].astype(float),
            }
        )
        return out.sort_values("ts").reset_index(drop=True)

    def _get_market_cap_yf(self, ticker: str) -> Optional[float]:
        """Fallback market cap from Yahoo Finance."""
        info = yf.Ticker(ticker).info
        cap = info.get("marketCap") if isinstance(info, dict) else None
        return float(cap) if cap is not None else None

    # ── RSI helper ─────────────────────────────────────────────────────────────
    @staticmethod
    def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
        delta = series.diff()
        gain = delta.clip(lower=0).rolling(period).mean()
        loss = (-delta.clip(upper=0)).rolling(period).mean()
        rs = gain / loss.replace(0, np.nan)
        return 100 - (100 / (1 + rs))

    # ── Main entry-point ───────────────────────────────────────────────────────
    def validate(
        self,
        ticker: str,
        now_et: dt.datetime,
    ) -> ValidationResult:
        """
        Runs every entry-rule filter in order.  Returns ValidationResult
        with allowed=True only when ALL rules pass.
        """
        reasons: List[str] = []
        today = now_et.date()
        snapshot = {"ticker": ticker}

        # ── 1. Timing guardrails ───────────────────────────────────────────────
        if not self._is_scan_window(now_et):
            reasons.append("Outside scan window (10:00–10:30 ET).")
        if self._is_blocked_close_window(now_et):
            reasons.append("Inside blocked close window (3:30–4:00 ET).")
        if self._is_options_expiration_friday(today):
            reasons.append("Options-expiration Friday — entries blocked.")
        if self._is_day_before_holiday(today):
            reasons.append("Day before market holiday — entries blocked.")

        # ── 2. Market cap (Polygon first, Yahoo fallback) ─────────────────────
        market_cap_source = "polygon"
        try:
            details = self.client.get_ticker_details(ticker)
            market_cap = getattr(details, "market_cap", None)
        except Exception as exc:
            market_cap_source = "yahoo_fallback"
            try:
                market_cap = self._get_market_cap_yf(ticker)
                reasons.append(f"Polygon ticker details error (fallback used): {exc}")
            except Exception as yf_exc:
                market_cap = None
                reasons.append(
                    f"Polygon ticker details error: {exc} | Yahoo fallback error: {yf_exc}"
                )

        snapshot["market_cap"] = market_cap
        snapshot["market_cap_source"] = market_cap_source
        if market_cap is None or market_cap < 2_000_000_000:
            reasons.append(
                f"Market cap ${market_cap:,.0f} below $2B minimum."
                if market_cap else "Market cap unavailable."
            )

        # ── 3. Historical bars (Polygon first, Yahoo fallback) ────────────────
        bars_source = "polygon"
        try:
            df = self._get_daily_bars(ticker, end=today, lookback_days=420)
        except Exception as exc:
            bars_source = "yahoo_fallback"
            try:
                df = self._get_daily_bars_yf(ticker, end=today, lookback_days=420)
                reasons.append(f"Polygon bars fetch error (fallback used): {exc}")
            except Exception as yf_exc:
                reasons.append(
                    f"Polygon bars fetch error: {exc} | Yahoo fallback error: {yf_exc}"
                )
                return ValidationResult(False, reasons, snapshot)

        if df.empty:
            bars_source = "yahoo_fallback"
            try:
                df = self._get_daily_bars_yf(ticker, end=today, lookback_days=420)
            except Exception as yf_exc:
                reasons.append(f"No Polygon bars and Yahoo fallback failed: {yf_exc}")
                return ValidationResult(False, reasons, snapshot)

        snapshot["bars_source"] = bars_source

        if len(df) < 220:
            reasons.append(
                f"Insufficient history: {len(df)} bars returned, need ≥220."
            )
            return ValidationResult(False, reasons, snapshot)

        # ── 4. Technical indicators ────────────────────────────────────────────
        df["sma20"]    = df["close"].rolling(20).mean()
        df["sma50"]    = df["close"].rolling(50).mean()
        df["sma200"]   = df["close"].rolling(200).mean()
        df["std20"]    = df["close"].rolling(20).std()
        df["avg_vol20"] = df["volume"].rolling(20).mean()
        df["rsi14"]    = self._rsi(df["close"], 14)

        row = df.iloc[-1]
        close    = float(row["close"])
        sma20    = float(row["sma20"])
        sma50    = float(row["sma50"])
        sma200   = float(row["sma200"])
        std20    = float(row["std20"])
        rsi14    = float(row["rsi14"])
        avg_vol  = float(row["avg_vol20"])

        snapshot.update(
            close=round(close, 4),
            sma20=round(sma20, 4),
            sma50=round(sma50, 4),
            sma200=round(sma200, 4),
            std20=round(std20, 4),
            deviation_sigmas=round((close - sma20) / std20, 3) if std20 else None,
            rsi14=round(rsi14, 2),
            avg_vol_20d=int(avg_vol),
        )

        # ── 5. Hard filters ────────────────────────────────────────────────────
        if close < 10:
            reasons.append(f"Price ${close:.2f} below $10 minimum.")
        if avg_vol < 500_000:
            reasons.append(f"Avg daily volume {avg_vol:,.0f} below 500k minimum.")

        # ── 6. Earnings blackout (Yahoo Finance) ───────────────────────────────
        if self.has_earnings_within_5_sessions(ticker, today):
            reasons.append("Earnings within next 5 trading sessions (Yahoo Finance).")

        # ── 7. Trend guard ─────────────────────────────────────────────────────
        trend_ok = sma50 > sma200 or sma50 >= 0.85 * sma200
        snapshot["trend_guard_pass"] = trend_ok
        if not trend_ok:
            reasons.append(
                f"Trend guard failed: SMA50 {sma50:.2f} is more than 15% "
                f"below SMA200 {sma200:.2f}."
            )

        # ── 8. Entry signal ────────────────────────────────────────────────────
        two_sigma_below = close <= (sma20 - 2 * std20)
        oversold        = rsi14 < 35
        snapshot["two_sigma_below"] = two_sigma_below
        snapshot["oversold"]        = oversold

        if not two_sigma_below:
            reasons.append(
                f"Price not ≥2σ below SMA20 "
                f"(need ≤{sma20 - 2*std20:.2f}, got {close:.2f})."
            )
        if not oversold:
            reasons.append(f"RSI14 {rsi14:.1f} is not below 35.")

        return ValidationResult(allowed=len(reasons) == 0, reasons=reasons, snapshot=snapshot)
