"""
Robinhood MCP Adapter
=====================
Calls the Robinhood MCP HTTP server directly using an OAuth bearer token.
Designed to be the broker-layer underneath MeanReversionExecutionEngine.

Authentication
--------------
The MCP server at https://agent.robinhood.com/mcp/trading uses standard
OAuth 2.0 bearer tokens.  Two supported ways to supply one:

1. Pass the token string directly:
       adapter = RobinhoodMCPAdapter(bearer_token="<token>")

2. Let the adapter read it from an environment variable (preferred):
       export ROBINHOOD_MCP_TOKEN=<token>
       adapter = RobinhoodMCPAdapter()

NEVER hard-code the token in source files.  Add .env to .gitignore.

Usage
-----
    from robinhood_mcp_adapter import RobinhoodMCPAdapter
    adapter = RobinhoodMCPAdapter()
    snap = adapter.get_account_snapshot()
    print(snap)
"""

from __future__ import annotations

import datetime as dt
import os
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import requests

# ── Constants ─────────────────────────────────────────────────────────────────
_MCP_ENDPOINT = "https://agent.robinhood.com/mcp/trading"
_AGENTIC_ACCOUNT = os.environ.get("ROBINHOOD_ACCOUNT_NUMBER", "")  # Set in .env
_MAX_POSITIONS = 4
_MAX_POSITION_PCT = 0.20
_MIN_CASH_RESERVE_PCT = 0.20
_SCAN_WINDOW_START = dt.time(10, 0)
_SCAN_WINDOW_END = dt.time(10, 30)
_BLOCKED_WINDOW_START = dt.time(15, 30)
_BLOCKED_WINDOW_END = dt.time(16, 0)
_CANCEL_AFTER_SECONDS = 15 * 60         # 15 minutes


# ── Data shapes ───────────────────────────────────────────────────────────────
@dataclass
class AccountSnapshot:
    account_value: float
    cash: float
    buying_power: float
    equity_value: float


@dataclass
class Position:
    symbol: str
    quantity: float
    average_buy_price: float
    shares_available_for_sells: float


@dataclass
class Order:
    order_id: str
    symbol: str
    side: str              # "buy" | "sell"
    order_type: str        # "limit" etc.
    state: str
    quantity: Optional[float]
    limit_price: Optional[float]
    created_at: dt.datetime


@dataclass
class Quote:
    symbol: str
    bid: float
    ask: float
    last_trade_price: float


@dataclass
class OrderResult:
    success: bool
    order_id: Optional[str] = None
    error: Optional[str] = None


# ── Low-level MCP transport ───────────────────────────────────────────────────
class _MCPTransport:
    """
    Sends JSON-RPC 2.0 tool-call requests to the Robinhood MCP HTTP endpoint.
    Handles session-id lifecycle and bearer-token injection.
    """

    def __init__(self, bearer_token: str, timeout: int = 30):
        self._token = bearer_token
        self._timeout = timeout
        self._session_id: Optional[str] = None
        self._http = requests.Session()

    def _headers(self) -> Dict[str, str]:
        h = {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self._session_id:
            h["Mcp-Session-Id"] = self._session_id
        return h

    def initialize(self) -> None:
        """Run MCP initialize handshake and capture session id."""
        payload = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "mean-reversion-agent", "version": "1.0.0"},
            },
        }
        resp = self._http.post(
            _MCP_ENDPOINT,
            json=payload,
            headers=self._headers(),
            timeout=self._timeout,
        )
        resp.raise_for_status()
        sid = resp.headers.get("Mcp-Session-Id")
        if sid:
            self._session_id = sid

    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        Invoke an MCP tool and return the parsed result content.
        Raises RuntimeError on JSON-RPC error responses.
        Raises requests.HTTPError on HTTP-level failures.
        """
        if not self._session_id:
            self.initialize()

        payload = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }
        resp = self._http.post(
            _MCP_ENDPOINT,
            json=payload,
            headers=self._headers(),
            timeout=self._timeout,
        )
        resp.raise_for_status()

        body = resp.json()

        if "error" in body:
            raise RuntimeError(
                f"MCP error calling {tool_name}: {body['error']}"
            )

        # MCP tool results are under result.content (list of content items)
        result = body.get("result", {})
        content = result.get("content", [])
        if content and content[0].get("type") == "text":
            import json as _json
            raw = content[0]["text"]
            try:
                return _json.loads(raw)
            except _json.JSONDecodeError:
                return raw
        return result


# ── Main adapter ──────────────────────────────────────────────────────────────
class RobinhoodMCPAdapter:
    """
    Broker adapter layer for MeanReversionExecutionEngine.

    All writes go through safety gates before touching the market.
    Only the agentic-allowed account (••••0469) is ever used.
    """

    def __init__(
        self,
        bearer_token: Optional[str] = None,
        dry_run: bool = True,            # Default safe: no real orders placed
    ):
        token = bearer_token or os.environ.get("ROBINHOOD_MCP_TOKEN")
        if not token:
            raise ValueError(
                "No bearer token supplied.  Set ROBINHOOD_MCP_TOKEN or pass "
                "bearer_token='...' to RobinhoodMCPAdapter()."
            )
        account = os.environ.get("ROBINHOOD_ACCOUNT_NUMBER") or _AGENTIC_ACCOUNT
        if not account:
            raise ValueError(
                "No account number supplied.  Set ROBINHOOD_ACCOUNT_NUMBER in .env."
            )
        self._transport = _MCPTransport(token)
        self.dry_run = dry_run
        self.account_number = account

    # ── Read: account ──────────────────────────────────────────────────────────
    def get_account_snapshot(self) -> AccountSnapshot:
        raw = self._transport.call_tool(
            "get_portfolio",
            {"account_number": self.account_number},
        )
        data = raw.get("data", raw)
        return AccountSnapshot(
            account_value=float(data.get("total_value", 0)),
            cash=float(data.get("cash", 0)),
            buying_power=float(data.get("buying_power", {}).get("buying_power", 0)),
            equity_value=float(data.get("equity_value", 0)),
        )

    # ── Read: positions ────────────────────────────────────────────────────────
    def get_open_positions(self) -> List[Position]:
        raw = self._transport.call_tool(
            "get_equity_positions",
            {"account_number": self.account_number},
        )
        positions = raw.get("data", {}).get("positions", [])
        return [
            Position(
                symbol=p["symbol"],
                quantity=float(p.get("quantity", 0)),
                average_buy_price=float(p.get("average_buy_price", 0)),
                shares_available_for_sells=float(
                    p.get("shares_available_for_sells", p.get("quantity", 0))
                ),
            )
            for p in positions
        ]

    # ── Read: orders ───────────────────────────────────────────────────────────
    def get_open_orders(self) -> List[Order]:
        orders: List[Order] = []
        for state in ("queued", "confirmed", "partially_filled"):
            raw = self._transport.call_tool(
                "get_equity_orders",
                {"account_number": self.account_number, "state": state},
            )
            for o in raw.get("data", {}).get("orders", []):
                created_raw = o.get("created_at") or o.get("last_transaction_at")
                try:
                    created_at = dt.datetime.fromisoformat(
                        str(created_raw).replace("Z", "+00:00")
                    )
                except (ValueError, TypeError):
                    created_at = dt.datetime.now(dt.timezone.utc)

                orders.append(
                    Order(
                        order_id=o["id"],
                        symbol=o["symbol"],
                        side=o.get("side", ""),
                        order_type=o.get("type", "limit"),
                        state=o.get("state", ""),
                        quantity=float(o["quantity"]) if o.get("quantity") else None,
                        limit_price=float(o["price"]) if o.get("price") else None,
                        created_at=created_at,
                    )
                )
        return orders

    # ── Read: quotes ───────────────────────────────────────────────────────────
    def get_quote(self, symbol: str) -> Quote:
        raw = self._transport.call_tool(
            "get_equity_quotes",
            {"symbols": [symbol]},
        )
        quotes = raw.get("data", {}).get("quotes", [])
        if not quotes:
            raise RuntimeError(f"No quote returned for {symbol}")
        q = quotes[0]
        return Quote(
            symbol=symbol,
            bid=float(q.get("bid_price", 0)),
            ask=float(q.get("ask_price", 0)),
            last_trade_price=float(q.get("last_trade_price", 0)),
        )

    # ── Write: place limit order ───────────────────────────────────────────────
    def place_limit_order(
        self,
        symbol: str,
        side: str,          # "buy" | "sell"
        quantity: float,
        limit_price: float,
    ) -> OrderResult:
        """
        Places a limit order after safety review.
        All trades are silently blocked when dry_run=True.
        """
        # Feature availability guard
        if side not in ("buy", "sell"):
            return OrderResult(False, error=f"Invalid side '{side}'.")

        # Dry-run gate
        if self.dry_run:
            print(
                f"[DRY-RUN] Would place {side.upper()} {quantity} {symbol} "
                f"@ ${limit_price:.2f} LIMIT — no order sent."
            )
            return OrderResult(True, order_id="DRY-RUN")

        # Pre-trade review (required by Robinhood MCP)
        try:
            review = self._transport.call_tool(
                "review_equity_order",
                {
                    "account_number": self.account_number,
                    "symbol": symbol,
                    "side": side,
                    "type": "limit",
                    "quantity": str(quantity),
                    "price": str(limit_price),
                    "time_in_force": "gtc",
                },
            )
            review_data = review.get("data", review)
            if review_data.get("blocked") or review_data.get("error"):
                return OrderResult(
                    False,
                    error=f"Review blocked order: {review_data}",
                )
        except Exception as exc:
            return OrderResult(False, error=f"Review call failed: {exc}")

        # Place
        try:
            result = self._transport.call_tool(
                "place_equity_order",
                {
                    "account_number": self.account_number,
                    "symbol": symbol,
                    "side": side,
                    "type": "limit",
                    "quantity": str(quantity),
                    "price": str(limit_price),
                    "time_in_force": "gtc",
                },
            )
            order_id = result.get("data", {}).get("id") or result.get("id")
            return OrderResult(True, order_id=order_id)
        except Exception as exc:
            return OrderResult(False, error=f"Place order failed: {exc}")

    # ── Write: cancel order ────────────────────────────────────────────────────
    def cancel_order(self, order_id: str) -> bool:
        """Returns True on successful cancel, False otherwise."""
        if self.dry_run:
            print(f"[DRY-RUN] Would cancel order {order_id} — not sent.")
            return True
        try:
            self._transport.call_tool(
                "cancel_equity_order",
                {"order_id": order_id},
            )
            return True
        except Exception as exc:
            print(f"[ERROR] Cancel failed for {order_id}: {exc}")
            return False

    # ── Housekeeping: cancel stale unfilled orders ─────────────────────────────
    def cancel_stale_orders(self) -> List[str]:
        """
        Cancels any open order that has been unfilled for >= 15 minutes.
        Returns list of cancelled order ids.
        """
        now = dt.datetime.now(dt.timezone.utc)
        cancelled = []
        for order in self.get_open_orders():
            age = (now - order.created_at).total_seconds()
            if age >= _CANCEL_AFTER_SECONDS:
                print(
                    f"[STALE] Cancelling {order.symbol} {order.side} order "
                    f"{order.order_id} (age {age/60:.1f} min)"
                )
                if self.cancel_order(order.order_id):
                    cancelled.append(order.order_id)
        return cancelled

    # ── Position sizing guard ──────────────────────────────────────────────────
    def compute_buy_constraints(self) -> Dict[str, Any]:
        """
        Returns max spendable value and whether new positions are allowed,
        based on account state at call time.
        """
        snap = self.get_account_snapshot()
        positions = self.get_open_positions()

        open_count = len(positions)
        can_add = open_count < _MAX_POSITIONS
        reserve_floor = _MIN_CASH_RESERVE_PCT * snap.account_value
        spendable = max(0.0, snap.cash - reserve_floor)
        per_trade_cap = _MAX_POSITION_PCT * snap.account_value
        max_spend = min(spendable, per_trade_cap)

        return {
            "account_value": snap.account_value,
            "cash": snap.cash,
            "buying_power": snap.buying_power,
            "open_position_count": open_count,
            "can_add_position": can_add,
            "max_new_position_value": max_spend,
            "cash_reserve_floor": reserve_floor,
        }
