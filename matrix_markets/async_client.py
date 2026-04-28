from __future__ import annotations

import json
import time
import urllib.parse
from typing import Any

import aiohttp

from .auth import sign
from .errors import MatrixApiError

DEFAULT_BASE_URL = "https://matrix.markets"
DEFAULT_TIMEOUT = 10


class AsyncMatrixMarkets:
    """Async Matrix Markets API client using aiohttp."""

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
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=self._timeout)
        return self._session

    async def close(self) -> None:
        """Close the underlying HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()

    async def __aenter__(self) -> AsyncMatrixMarkets:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    # -- HTTP helpers --

    async def _request(
        self,
        method: str,
        path: str,
        body: Any = None,
        auth: bool = False,
    ) -> Any:
        url = self._base_url + path
        body_str = json.dumps(body) if body is not None else ""
        headers: dict[str, str] = {"Content-Type": "application/json"}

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

        session = await self._get_session()
        async with session.request(
            method,
            url,
            headers=headers,
            data=body_str if body_str else None,
        ) as resp:
            data = await resp.json()

            if resp.status >= 400:
                msg = resp.reason or "Unknown error"
                code = None
                if isinstance(data, dict):
                    err_obj = data.get("error", {})
                    if isinstance(err_obj, dict):
                        msg = err_obj.get("message", msg)
                        code = err_obj.get("code")
                    elif isinstance(err_obj, str):
                        msg = err_obj
                raise MatrixApiError(msg, resp.status, code, data)

            return data

    async def _get(self, path: str, auth: bool = False) -> Any:
        return await self._request("GET", path, auth=auth)

    async def _post(self, path: str, body: Any = None, auth: bool = False) -> Any:
        return await self._request("POST", path, body, auth)

    async def _delete(self, path: str, auth: bool = False) -> Any:
        return await self._request("DELETE", path, auth=auth)

    # -- Market Data (Public) --

    async def get_markets(self) -> dict:
        """Get all available markets with metadata."""
        return await self._get("/api/markets")

    async def get_meta(self) -> Any:
        """Get perpetuals metadata (leverage, szDecimals)."""
        return await self._get("/api/meta")

    async def get_asset_contexts(self) -> Any:
        """Get asset contexts (funding, OI, mark price)."""
        return await self._get("/api/asset-ctxs")

    async def get_prices(self) -> dict[str, str]:
        """Get mid prices for all markets."""
        return await self._get("/api/prices")

    async def get_orderbook(self, coin: str) -> dict:
        """Get L2 orderbook for a market."""
        return await self._get(f"/api/orderbook/{urllib.parse.quote(coin, safe='')}")

    async def get_candles(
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
        return await self._get(path)

    # -- Orders (Authenticated) --

    async def place_order(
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
        return await self._post("/api/orders", body, auth=True)

    async def place_tp_sl(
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
        return await self._post("/api/orders/tpsl", body, auth=True)

    async def cancel_order(
        self, oid: int, *, coin: str, user_address: str
    ) -> dict:
        """Cancel an open order."""
        qs = urllib.parse.urlencode({"coin": coin, "userAddress": user_address})
        return await self._delete(f"/api/orders/{oid}?{qs}", auth=True)

    async def get_open_orders(self, address: str) -> list[dict]:
        """Get all open orders for a user."""
        return await self._get(
            f"/api/orders/open/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    # -- Account --

    async def get_account_state(self, address: str) -> dict:
        """Get full account state (margin, positions, collateral)."""
        return await self._get(
            f"/api/account/state/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    async def get_positions(self, address: str) -> Any:
        """Get open positions."""
        return await self._get(
            f"/api/account/positions/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    async def get_fills(self, address: str) -> list[dict]:
        """Get recent trade fills."""
        return await self._get(
            f"/api/account/fills/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    async def get_funding(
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
        return await self._get(path, auth=True)

    async def get_order_history(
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
        return await self._get(path, auth=True)

    async def get_activity(self, address: str) -> Any:
        """Get account activity."""
        return await self._get(
            f"/api/account/activity/{urllib.parse.quote(address, safe='')}",
            auth=True,
        )

    # -- Leverage --

    async def set_leverage(
        self,
        *,
        coin: str,
        leverage: int,
        is_cross: bool,
        user_address: str,
    ) -> dict:
        """Update leverage for a coin."""
        return await self._post(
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

    async def withdraw(
        self, *, user_address: str, destination: str, amount: str
    ) -> dict:
        """Initiate USDC withdrawal to Arbitrum."""
        return await self._post(
            "/api/withdraw",
            {"userAddress": user_address, "destination": destination, "amount": amount},
            auth=True,
        )

    async def transfer(
        self, *, user_address: str, destination: str, amount: str
    ) -> dict:
        """Internal transfer to another Hyperliquid user."""
        return await self._post(
            "/api/transfer",
            {"userAddress": user_address, "destination": destination, "amount": amount},
            auth=True,
        )

    # -- Agent Wallet --

    async def get_agent_info(self, user_address: str) -> dict:
        """Get agent wallet status."""
        return await self._get(
            f"/api/agent/info?userAddress={urllib.parse.quote(user_address, safe='')}",
            auth=True,
        )

    async def generate_agent(self, user_address: str) -> dict:
        """Generate agent wallet for user."""
        return await self._post(
            "/api/agent/generate", {"userAddress": user_address}, auth=True
        )

    async def get_agent_approve_data(self, user_address: str) -> dict:
        """Get EIP-712 typed data for agent approval."""
        return await self._post(
            "/api/agent/approve-data", {"userAddress": user_address}, auth=True
        )

    async def approve_agent(
        self, *, user_address: str, signature: str, nonce: int
    ) -> dict:
        """Submit signed agent approval."""
        return await self._post(
            "/api/agent/approve",
            {"userAddress": user_address, "signature": signature, "nonce": nonce},
            auth=True,
        )

    # -- Builder Fee --

    async def get_builder_approve_data(self, user_address: str) -> dict:
        """Get EIP-712 typed data for builder fee approval."""
        return await self._post(
            "/api/builder/approve-data", {"userAddress": user_address}, auth=True
        )

    async def approve_builder(
        self, *, user_address: str, signature: str, nonce: int
    ) -> dict:
        """Submit signed builder fee approval."""
        return await self._post(
            "/api/builder/approve",
            {"userAddress": user_address, "signature": signature, "nonce": nonce},
            auth=True,
        )

    # -- Users --

    async def register(self, wallet_address: str) -> dict:
        """Register or login by wallet address."""
        return await self._post(
            "/api/users/register", {"walletAddress": wallet_address}
        )

    async def get_user(self, address: str) -> dict:
        """Get user info."""
        return await self._get(f"/api/users/{urllib.parse.quote(address, safe='')}")

    # -- API Keys --

    async def create_api_key(
        self, *, wallet_address: str, label: str, scopes: list[str]
    ) -> dict:
        """Create a new API key/secret pair."""
        return await self._post(
            "/api/keys",
            {"walletAddress": wallet_address, "label": label, "scopes": scopes},
            auth=True,
        )

    async def get_api_keys(self, address: str) -> dict:
        """List API keys for a user."""
        return await self._get(
            f"/api/keys/{urllib.parse.quote(address, safe='')}", auth=True
        )

    async def delete_api_key(self, key_id: str, wallet_address: str) -> dict:
        """Revoke an API key."""
        qs = urllib.parse.urlencode({"walletAddress": wallet_address})
        return await self._delete(
            f"/api/keys/{urllib.parse.quote(key_id, safe='')}/delete?{qs}",
            auth=True,
        )

    # -- Points & Rewards --

    async def get_points(self, address: str) -> dict:
        """Get user's points summary."""
        return await self._get(f"/api/points/{urllib.parse.quote(address, safe='')}")

    async def get_points_history(self, address: str) -> dict:
        """Get points history by epoch."""
        return await self._get(
            f"/api/points/{urllib.parse.quote(address, safe='')}/history"
        )

    async def claim_points(self, address: str) -> dict:
        """Claim available points."""
        return await self._post(
            f"/api/points/{urllib.parse.quote(address, safe='')}/claim"
        )

    async def get_points_leaderboard(self) -> Any:
        """Get points leaderboard."""
        return await self._get("/api/points/leaderboard")

    # -- Platform --

    async def get_leaderboard(self) -> dict:
        """Get trading leaderboard."""
        return await self._get("/api/leaderboard")

    async def get_stats(self) -> dict:
        """Get platform statistics."""
        return await self._get("/api/stats")

    # -- OTP / Email --

    async def request_otp(self, email: str) -> dict:
        """Send OTP code to email."""
        return await self._post("/api/otp/request", {"email": email})

    async def verify_otp(self, email: str, code: str) -> dict:
        """Verify OTP code."""
        return await self._post("/api/otp/verify", {"email": email, "code": code})

    async def link_email(self, email: str, wallet_address: str) -> dict:
        """Link verified email to wallet."""
        return await self._post(
            "/api/otp/link-email",
            {"email": email, "walletAddress": wallet_address},
        )

    async def get_wallet_by_email(self, email: str) -> dict:
        """Get wallet address by email."""
        return await self._post("/api/mobile/wallet-by-email", {"email": email})
