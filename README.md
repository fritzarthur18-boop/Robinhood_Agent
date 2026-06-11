# Robinhood Mean-Reversion Trading Agent

## Overview
Disciplined mean-reversion equity trading strategy for large-cap US stocks.

## Strategy Rules

### Entry Signals (ALL must be true)
1. Current price ≤ SMA20 − 2 × StdDev20
2. RSI (14-day) < 35
3. Average daily volume (20-day) ≥ 500,000 shares
4. No earnings release within the next 5 trading sessions
5. Trend guard: SMA50 > SMA200 OR SMA50 ≥ 85% of SMA200
6. Price ≥ $10/share
7. Market cap ≥ $2B
8. At least 220 adjusted daily bars of history available

### Exit Signals (ANY triggers a sell)
- Price reverts to SMA20 (take profit)
- Price +5% above entry (hard profit cap)
- Price −4% below entry (hard stop-loss — never override)
- RSI crosses above 55 (momentum recovered)
- Position held ≥ 10 trading days without another exit (time stop)

### Risk Management
- Max position size: 20% of account value per trade
- Max concurrent open positions: 4
- Minimum cash reserve: 20% of account value at all times
- No leverage, no margin — only use settled cash
- Drawdown pause: if account value drops ≥15% from starting value, halt all new entries

### Execution Rules
- Limit orders ONLY (no market orders)
  - Buy limit: current bid + $0.01
  - Sell limit: current ask − $0.01
- Cancel unfilled limit orders after 15 minutes
- Scan window: 10:00–10:30 AM ET only
- Blocked window: do not trade 3:30–4:00 PM ET
- Block entries on: options-expiration Fridays, day before market holidays

## Project Structure

```
robinhood_agent/
├── mean_reversion_validator.py       # Entry signal validation logic
├── mean_reversion_execution_engine.py # Exit evaluation & orchestration
├── robinhood_mcp_adapter.py          # Broker adapter (MCP transport)
├── scan_runner.py                     # Main scan entry point
├── smoke_test.py                      # Read-only integration test
├── requirements.txt                   # Python dependencies
└── README.md                          # This file
```

## Environment Variables Required

### For Production Use
- `ROBINHOOD_MCP_TOKEN` — OAuth bearer token for Robinhood MCP API
- `POLYGON_API_KEY` — Polygon.io API key for historical price data

### Optional
- Use a `.env` file with `python-dotenv` for local development

## Installation

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Activate (Unix/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### 1. Smoke Test (Read-Only)
```bash
# Set credentials
export ROBINHOOD_MCP_TOKEN='<token>'
export POLYGON_API_KEY='<key>'

# Run preflight check
python smoke_test.py
```

### 2. Run Scan (Default: Report-Only Mode)
```bash
python scan_runner.py
```

By default, `dry_run=True` — no real orders are placed. The scan will:
- Evaluate exits for all open positions
- Scan 60 large-cap candidates for entry signals
- Display a comprehensive scan summary
- Report what *would* have been traded

### 3. Enable Live Trading
**⚠️ CAUTION:** Only after reviewing multiple dry-run scan summaries.

Edit `scan_runner.py` and change:
```python
adapter = RobinhoodMCPAdapter(bearer_token=mcp_token, dry_run=False)
```

## Safety Guardrails

The code enforces these non-negotiable rules:
- Never override a stop-loss, even if analysis suggests holding
- Never trade outside the allowed scan window
- Never use accounts other than the agentic-enabled account (••••0469)
- Never place market orders
- Pause all new entries and alert if drawdown ≥ 15% from starting value
- Halt immediately on MCP errors

## Data Sources

### Primary
- **Historical OHLCV (adjusted):** Polygon.io Aggregates API
- **Market cap / metadata:** Polygon.io Ticker Details API
- **Account data & order placement:** Robinhood MCP API

### Fallback
- **Historical OHLCV:** Yahoo Finance via `yfinance`
- **Earnings calendar:** Yahoo Finance via `yfinance`
- **Market cap:** Yahoo Finance via `yfinance`

### Trading Calendar
- **NYSE holidays & sessions:** `pandas_market_calendars`

## Transferring to Another Platform

### Files to Copy
All files in the `robinhood_agent/` directory:
- `*.py` (all Python source files)
- `requirements.txt`
- `README.md`
- `.env` (if you create one — never commit to git)

### Dependencies to Install
See `requirements.txt`:
- `requests` — HTTP client for MCP
- `polygon-api-client` — Polygon.io SDK
- `yfinance` — Yahoo Finance fallback
- `numpy`, `pandas`, `pandas-ta` — Data wrangling & indicators
- `pandas-market-calendars` — NYSE trading calendar
- `python-dotenv` — Environment variable management (optional)

### Alternative Platforms
This code works on any Python 3.9+ environment:
- **Claude Code Mobile App** — if it supports Python execution
- **Google Colab** — use `!pip install -r requirements.txt`
- **Replit** — Python repl with secret management
- **Local machine** — any OS with Python 3.9+
- **Cloud VMs** — AWS, GCP, Azure

### Credentials Required
You will still need:
1. **Robinhood MCP token** — Obtain from Robinhood's agent platform
2. **Polygon.io API key** — Free tier available at polygon.io

If you cannot obtain these due to corporate constraints, you can:
- Use only the Yahoo Finance fallback (no Polygon key needed)
- Mock the Robinhood adapter for strategy backtesting
- Test validation logic without live broker connection

## Testing Without Credentials

You can test the validation logic without API keys:

```python
# Test with mock data
from mean_reversion_validator import MeanReversionValidator

# This will fail at API calls but you can see the logic flow
validator = MeanReversionValidator(polygon_api_key="dummy")

# Or modify the code to use only Yahoo Finance (no Polygon needed)
```

## License & Disclaimer

This is a trading algorithm. Use at your own risk.
- No warranties or guarantees of profitability
- Past performance does not guarantee future results
- Review all code before enabling live trading
- Start with small position sizes
- Monitor closely during initial live sessions

## Next Steps

1. ✅ Run `smoke_test.py` to verify broker connection
2. ✅ Run `scan_runner.py` in dry-run mode for 3-5 sessions
3. ✅ Review scan summaries and validate logic
4. ✅ Set `dry_run=False` only after confirming strategy behavior
5. ✅ Monitor live sessions closely and be ready to halt

## Contact

For questions or issues, review the code and adjust parameters as needed.
All strategy rules are encoded in:
- Entry rules: `mean_reversion_validator.py`
- Exit rules: `mean_reversion_execution_engine.py`
- Execution constraints: `robinhood_mcp_adapter.py`
