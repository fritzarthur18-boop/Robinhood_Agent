# Transfer Package — Robinhood Mean-Reversion Agent

## What to Copy to Another Platform

### Required Files (7 files)
Copy all these files from `robinhood_agent/` directory:

1. **mean_reversion_validator.py** (340 lines)
   - Entry signal validation logic
   - Polygon.io & Yahoo Finance integration
   - Technical indicators (SMA, RSI, StdDev)
   - Earnings calendar checks

2. **mean_reversion_execution_engine.py** (320 lines)
   - Exit signal evaluation
   - Position sizing logic
   - Scan orchestration
   - Trade execution workflow

3. **robinhood_mcp_adapter.py** (360 lines)
   - Robinhood MCP API transport
   - Account data queries
   - Order placement & cancellation
   - Safety gates & constraints

4. **scan_runner.py** (135 lines)
   - Main entry point
   - Candidate universe (60 large-cap stocks)
   - Scan workflow orchestration

5. **smoke_test.py** (125 lines)
   - Read-only integration test
   - Pre-flight safety checks

6. **requirements.txt** (20 lines)
   - All Python dependencies

7. **README.md** (220 lines)
   - Complete documentation
   - Setup instructions
   - Strategy rules reference

### Optional Files
- `.env` — if you create one locally (NEVER commit to git)
- `__pycache__/` — ignore these (auto-generated)

---

## Credentials Still Needed

Even on another platform, you'll need these two API credentials:

### 1. Robinhood MCP Token
- **What:** OAuth bearer token for Robinhood's MCP API
- **Where to get:** https://agent.robinhood.com (requires Robinhood account)
- **Used for:** Account queries, order placement, portfolio data
- **Workaround:** None — required for live trading

### 2. Polygon.io API Key
- **What:** API key for historical stock data
- **Where to get:** https://polygon.io (free tier available)
- **Used for:** Daily price bars, market cap, technical indicators
- **Workaround:** Code already has Yahoo Finance fallback — can remove Polygon dependency

---

## How to Continue Without Corporate Credentials

### Option A: Work on Personal Device
1. Copy all 7 files to USB drive or cloud storage
2. Open on personal laptop/desktop
3. Install Python 3.9+
4. Run: `pip install -r requirements.txt`
5. Obtain credentials from personal Robinhood & Polygon accounts
6. Test with `python smoke_test.py`

### Option B: Use Claude Code Mobile App
1. Create new project in Claude app
2. Upload all 7 files
3. Install dependencies (if app supports)
4. Set environment variables in app settings
5. Run validation/backtesting logic without live broker

### Option C: Cloud Platform (Replit, Colab, etc.)
1. Create new Python project
2. Upload files or clone from git repo
3. Use platform's secrets management for API keys
4. Install: `!pip install -r requirements.txt`
5. Run smoke test to verify

### Option D: Develop Strategy Logic Only (No Credentials)
You can work on the strategy without credentials:

```python
# Test validator logic with dummy data
from mean_reversion_validator import ValidationResult

# Create mock results to test exit logic
from mean_reversion_execution_engine import ExitSignal

# Review and improve entry/exit criteria
# Add new indicators, tune thresholds, etc.
```

**What you CAN do without credentials:**
- Review and improve entry/exit logic
- Add new technical indicators
- Tune thresholds (RSI, StdDev, etc.)
- Add new candidates to universe
- Improve error handling
- Write unit tests
- Backtest strategy with historical data

**What you CANNOT do without credentials:**
- Query Robinhood account
- Fetch live quotes
- Place real orders
- Run live scans
- Test MCP integration

---

## Quick Setup Commands (Personal Device)

```bash
# 1. Copy files to personal machine
# (Use USB, email, OneDrive, etc.)

# 2. Create project folder
mkdir robinhood_agent
cd robinhood_agent

# 3. Copy all 7 files into this folder

# 4. Create virtual environment
python -m venv venv

# Windows
.\venv\Scripts\activate

# Mac/Linux  
source venv/bin/activate

# 5. Install dependencies
pip install -r requirements.txt

# 6. Set credentials (on personal machine)
# Windows PowerShell
$env:ROBINHOOD_MCP_TOKEN='<get from robinhood.com>'
$env:POLYGON_API_KEY='<get from polygon.io>'

# Mac/Linux
export ROBINHOOD_MCP_TOKEN='<get from robinhood.com>'
export POLYGON_API_KEY='<get from polygon.io>'

# 7. Run smoke test
python smoke_test.py

# 8. Run first scan (dry-run mode)
python scan_runner.py
```

---

## File Sizes (Approximate)

Total package: ~70 KB of source code

```
mean_reversion_validator.py       ~14 KB
mean_reversion_execution_engine.py ~12 KB
robinhood_mcp_adapter.py           ~15 KB
scan_runner.py                     ~6 KB
smoke_test.py                      ~5 KB
requirements.txt                   ~1 KB
README.md                          ~10 KB
TRANSFER.md (this file)            ~4 KB
```

Small enough to:
- Email to yourself
- Copy to USB drive
- Upload to cloud storage
- Paste into chat/code editor
- Clone from GitHub (if you commit)

---

## Next Steps

1. **Copy files** — Transfer all 7 required files to your chosen platform
2. **Get credentials** — Sign up for Robinhood agent access + Polygon.io free tier
3. **Install dependencies** — Run `pip install -r requirements.txt`
4. **Smoke test** — Verify connection with `python smoke_test.py`
5. **Run scans** — Start in dry-run mode with `python scan_runner.py`

---

## Alternative: Work Without Polygon (Yahoo Finance Only)

If you can get Robinhood token but not Polygon key:

1. Remove `polygon-api-client` from requirements.txt
2. Set `POLYGON_API_KEY=dummy` (validator will auto-fallback to Yahoo)
3. Accept slower data fetches (Yahoo is rate-limited)

The code already has full Yahoo Finance fallback built-in!

---

## Questions?

All strategy rules and logic are documented in the code comments.
Review the README.md for complete strategy specification.
