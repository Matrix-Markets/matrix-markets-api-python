from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from typing import Any

from .auth import sign
from .errors import MatrixApiError

DEFAULT_BASE_URL = "https://matrix.markets"
DEFAULT_TIMEOUT = 10


class MatrixMarkets:
    """Synchronous Matrix Markets API client."""

    def __init__(
        self,
        *,
        base_url: str = DEFAULT_BASE_URL,
        api_key: str | None = None,
        api_secret: str | None = None,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._api_secret = api_secret
        self._timeout = timeout

    # -- HTTP helpers --

    def _request(
        self,
        method: str,
        path: str,
        body: Any = None,
        auth: bool = False,
    ) -> Any:
        url = self._base_url + path
        body_str = json.dumps(body) if body is not None else ""
        data = body_str.encode() if body_str else None

        headers = {"Content-Type": "application/json"}

        if auth:
            if not self._api_key or not self._api_secret:
                raise MatrixApiError(
                    "API key and secret are required for authenticated endpoints",
                    401,
                )
            timestamp = str(int(time.time() * 1000))
            signature = sign(self._api_secret, timestamp, method, path, body_str)
            headers["X-API-KEY"] = self._api_key
            headers["X-API-SIGNATURE"] = signature
            headers["X-API-TIMESTAMP"] = timestamp

        req = urllib.request.Request(url, data=data, headers=headers, method=method)

        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            resp_body = exc.read()
            try:
                err_data = json.loads(resp_body)
            except (json.JSONDecodeError, ValueError):
                err_data = None

            msg = exc.reason
            code = None
            if isinstance(err_data, dict):
                err_obj = err_data.get("error", {})
                if isinstance(err_obj, dict):
                    msg = err_obj.get("message", msg)
                    code = err_obj.get("code")
                elif isinstance(err_obj, str):
                    msg = err_obj

            raise MatrixApiError(msg, exc.code, code, err_data) from exc

    def _get(self, path: str, auth: bool = False) -> Any:
        return self._request("GET", path, auth=auth)

    def _post(self, path: str, body: Any = None, auth: bool = False) -> Any:
        return self._request("POST", path, body, auth)

    def _delete(self, path: str, auth: bool = False) -> Any:
        return self._request("DELETE", path, auth=auth)

    # -- Market Data (Public) --

    def get_markets(self) -> dict:
        """Get all available markets with metadata."""
        return self._get("/api/markets")

    def get_meta(self) -> Any:
        """Get perpetuals metadata (leverage, szDecimals)."""
        return self._get("/api/meta")

    def get_asset_contexts(self) -> Any:
        """Get asset contexts (funding, OI, mark price)."""
        return self._get("/api/asset-ctxs")

    def get_prices(self) -> dict[str, str]:
        """Get mid prices for all markets."""
        return self._get("/api/prices")

    def get_orderbook(self, coin: str) -> dict:
        """Get L2 orderbook for a market."""
        return self._get(f"/api/orderbook/{urllib.parse.quote(coin, safe='')}")

    def get_candles(
        self,
        coin: str,
        *,
        interval: str | None = None,
        start_time: int | None = None,
        end_time: int | None = None,
    ) -> list[dict]:
        """Get candlestick data."""
        params: dict[str, str] = {}
        if interval:
            params["interval"] = interval
        if start_time is not None:
            params["start_time"] = str(start_time)
        if end_time is not None:
            params["end_time"] = str(end_time)
        qs = urllib.parse.urlencode(params)
        path = f"/api/candles/{urllib.parse.quote(coin, safe='')}"
        if qs:
            path += f"?{qs}"
        return self._get(path)

    # -- Orders (Authenticated) --

    def place_order(
        self,
        *,
        coin: str,
        is_buy: bool,
        price: float,
        size: float,
        user_address: str,
        order_type: str | None = None,
        reduce_only: bool | None = None,
    ) -> dict:
        """Place a limit or IOC order."""
        body: dict[str, Any] = {
            "coin": coin,
            "isBuy": is_buy,
            "price": price,
            "size": size,
            "userAddress": user_address,
        }
        if order_type is not None:
            body["orderType"] = order_type
        if reduce_only is not None:
            body["reduceOnly"] = reduce_only
        return self._post("/api/orders", body, auth=True)

    def place_tp_sl(
        self,
        *,
        coin: str,
        is_long: bool,
        size: float,
        user_address: str,
        take_profit: float | None = None,
        stop_loss: float | None = None,
    ) -> dict:
        """Place take-profit and/or stop-loss trigger orders."""
        body: dict[str, Any] = {
            "coin": coin,
            "isLong": is_long,
            "size": size,
            "userAddress": user_address,
        }
        if take_profit is not None:
            body["takeProfit"] = take_profit
        if stop_loss is not None:
            body["stopLoss"] = stop_loss
        return self._post("/api/orders/tpsl", body, auth=True)

    def cancel_order(
        self, oid: int, *, coin: str, user_address: str
    ) -> dict:
        """Cancel an open order."""
        qs = urllib.parse.urlencode({"coin": coin, "userAddress": user_address})
        return self._delete(f"/api/orders/{oid}?{qs}", auth=True)

    def get_open_orders(self, address: str) -> list[dict]:
        """Get all open orders for a user."""
        return self._get(
            f"/api/orders/open/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    # -- Account --

    def get_account_state(self, address: str) -> dict:
        """Get full account state (margin, positions, collateral)."""
        return self._get(
            f"/api/account/state/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    def get_positions(self, address: str) -> Any:
        """Get open positions."""
        return self._get(
            f"/api/account/positions/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    def get_fills(self, address: str) -> list[dict]:
        """Get recent trade fills."""
        return self._get(
            f"/api/account/fills/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    def get_funding(
        self,
        address: str,
        *,
        start_time: int | None = None,
        end_time: int | None = None,
    ) -> list[dict]:
        """Get funding payment history."""
        params: dict[str, str] = {}
        if start_time is not None:
            params["start_time"] = str(start_time)
        if end_time is not None:
            params["end_time"] = str(end_time)
        qs = urllib.parse.urlencode(params)
        path = f"/api/account/funding/{urllib.parse.quote(address, safe='')}"
        if qs:
            path += f"?{qs}"
        return self._get(path, auth=True)

    def get_order_history(
        self,
        address: str,
        *,
        start_time: int | None = None,
        end_time: int | None = None,
    ) -> Any:
        """Get historical orders."""
        params: dict[str, str] = {}
        if start_time is not None:
            params["start_time"] = str(start_time)
        if end_time is not None:
            params["end_time"] = str(end_time)
        qs = urllib.parse.urlencode(params)
        path = f"/api/account/order-history/{urllib.parse.quote(address, safe='')}"
        if qs:
            path += f"?{qs}"
        return self._get(path, auth=True)

    def get_activity(self, address: str) -> Any:
        """Get account activity (deposits, withdrawals, transfers, liquidations)."""
        return self._get(
            f"/api/account/activity/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    # -- Leverage --

    def set_leverage(
        self,
        *,
        coin: str,
        leverage: int,
        is_cross: bool,
        user_address: str,
    ) -> dict:
        """Update leverage for a coin."""
        return self._post(
            "/api/leverage",
            {
                "coin": coin,
                "leverage": leverage,
                "isCross": is_cross,
                "userAddress": user_address,
            },
            auth=True,
        )

    # -- Withdraw & Transfer --

    def withdraw(
        self, *, user_address: str, destination: str, amount: str
    ) -> dict:
        """Initiate USDC withdrawal to Arbitrum."""
        return self._post(
            "/api/withdraw",
            {"userAddress": user_address, "destination": destination, "amount": amount},
            auth=True,
        )

    def transfer(
        self, *, user_address: str, destination: str, amount: str
    ) -> dict:
        """Internal transfer to another Hyperliquid user."""
        return self._post(
            "/api/transfer",
            {"userAddress": user_address, "destination": destination, "amount": amount},
            auth=True,
        )

    # -- Agent Wallet --

    def get_agent_info(self, user_address: str) -> dict:
        """Get agent wallet status."""
        return self._get(
            f"/api/agent/info?userAddress={urllib.parse.quote(user_address, safe='')}",
            auth=True,
        )

    def generate_agent(self, user_address: str) -> dict:
        """Generate agent wallet for user."""
        return self._post(
            "/api/agent/generate", {"userAddress": user_address}, auth=True
        )

    def get_agent_approve_data(self, user_address: str) -> dict:
        """Get EIP-712 typed data for agent approval."""
        return self._post(
            "/api/agent/approve-data", {"userAddress": user_address}, auth=True
        )

    def approve_agent(
        self, *, user_address: str, signature: str, nonce: int
    ) -> dict:
        """Submit signed agent approval."""
        return self._post(
            "/api/agent/approve",
            {"userAddress": user_address, "signature": signature, "nonce": nonce},
            auth=True,
        )

    # -- Builder Fee --

    def get_builder_approve_data(self, user_address: str) -> dict:
        """Get EIP-712 typed data for builder fee approval."""
        return self._post(
            "/api/builder/approve-data", {"userAddress": user_address}, auth=True
        )

    def approve_builder(
        self, *, user_address: str, signature: str, nonce: int
    ) -> dict:
        """Submit signed builder fee approval."""
        return self._post(
            "/api/builder/approve",
            {"userAddress": user_address, "signature": signature, "nonce": nonce},
            auth=True,
        )

    # -- Users --

    def register(self, wallet_address: str) -> dict:
        """Register or login by wallet address."""
        return self._post("/api/users/register", {"walletAddress": wallet_address})

    def get_user(self, address: str) -> dict:
        """Get user info."""
        return self._get(f"/api/users/{urllib.parse.quote(address, safe='')}")

    # -- API Keys --

    def create_api_key(
        self, *, wallet_address: str, label: str, scopes: list[str]
    ) -> dict:
        """Create a new API key/secret pair."""
        return self._post(
            "/api/keys",
            {"walletAddress": wallet_address, "label": label, "scopes": scopes},
            auth=True,
        )

    def get_api_keys(self, address: str) -> dict:
        """List API keys for a user."""
        return self._get(
            f"/api/keys/{urllib.parse.quote(address, safe='')}", auth=True
        )

    def delete_api_key(self, key_id: str, wallet_address: str) -> dict:
        """Revoke an API key."""
        qs = urllib.parse.urlencode({"walletAddress": wallet_address})
        return self._delete(
            f"/api/keys/{urllib.parse.quote(key_id, safe='')}/delete?{qs}",
            auth=True,
        )

    # -- Points & Rewards --

    def get_points(self, address: str) -> dict:
        """Get user's points summary."""
        return self._get(f"/api/points/{urllib.parse.quote(address, safe='')}")

    def get_points_history(self, address: str) -> dict:
        """Get points history by epoch."""
        return self._get(
            f"/api/points/{urllib.parse.quote(address, safe='')}/history"
        )

    def claim_points(self, address: str) -> dict:
        """Claim available points."""
        return self._post(
            f"/api/points/{urllib.parse.quote(address, safe='')}/claim"
        )

    def get_points_leaderboard(self) -> Any:
        """Get points leaderboard."""
        return self._get("/api/points/leaderboard")

    # -- Platform --

    def get_leaderboard(self) -> dict:
        """Get trading leaderboard."""
        return self._get("/api/leaderboard")

    def get_stats(self) -> dict:
        """Get platform statistics."""
        return self._get("/api/stats")

    # -- OTP / Email --

    def request_otp(self, email: str) -> dict:
        """Send OTP code to email."""
        return self._post("/api/otp/request", {"email": email})

    def verify_otp(self, email: str, code: str) -> dict:
        """Verify OTP code."""
        return self._post("/api/otp/verify", {"email": email, "code": code})

    def link_email(self, email: str, wallet_address: str) -> dict:
        """Link verified email to wallet."""
        return self._post(
            "/api/otp/link-email",
            {"email": email, "walletAddress": wallet_address},
        )

    def get_wallet_by_email(self, email: str) -> dict:
        """Get wallet address by email."""
        return self._post("/api/mobile/wallet-by-email", {"email": email})
