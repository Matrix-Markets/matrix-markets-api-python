from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Callable

import websockets
import websockets.client

from .auth import sign

WsHandler = Callable[[str, Any, str | None], Any]
WsErrorHandler = Callable[[Exception], Any]


class MatrixWebSocket:
    """Async WebSocket client for real-time Matrix Markets data.

    Usage::

        ws = MatrixWebSocket(api_key="brx_...", api_secret="...")
        ws.on_message = lambda ch, data, sym: print(ch, sym, data)

        ws.subscribe("orderbook", "BTC")
        ws.subscribe("trades", "ETH")

        await ws.connect()   # runs forever, auto-reconnects
    """

    def __init__(
        self,
        *,
        url: str = "wss://matrix.markets",
        api_key: str | None = None,
        api_secret: str | None = None,
        reconnect: bool = True,
        reconnect_delay: float = 3.0,
    ) -> None:
        self._url = url
        self._api_key = api_key
        self._api_secret = api_secret
        self._reconnect = reconnect
        self._reconnect_delay = reconnect_delay
        self._subscriptions: list[dict[str, str]] = []
        self._ws: websockets.client.WebSocketClientProtocol | None = None
        self._closed = False

        self.on_message: WsHandler | None = None
        self.on_error: WsErrorHandler | None = None
        self.on_connect: Callable[[], Any] | None = None
        self.on_disconnect: Callable[[int, str], Any] | None = None
        self.on_reconnect: Callable[[int], Any] | None = None

    async def connect(self) -> None:
        """Connect and listen forever. Reconnects automatically on failure."""
        self._closed = False
        attempt = 0

        while not self._closed:
            try:
                async with websockets.client.connect(self._url) as ws:
                    self._ws = ws
                    attempt = 0

                    if self.on_connect:
                        self.on_connect()

                    # Re-subscribe
                    for sub in self._subscriptions:
                        await self._send({"action": "subscribe", **sub})

                    # Authenticate
                    if self._api_key and self._api_secret:
                        await self._authenticate()

                    # Read loop
                    async for raw in ws:
                        try:
                            msg = json.loads(raw)
                            if self.on_message:
                                self.on_message(
                                    msg.get("channel", ""),
                                    msg.get("data"),
                                    msg.get("symbol"),
                                )
                        except (json.JSONDecodeError, TypeError):
                            pass

            except (
                websockets.exceptions.ConnectionClosed,
                websockets.exceptions.WebSocketException,
                OSError,
            ) as exc:
                if self._closed:
                    return

                if self.on_disconnect:
                    code = getattr(exc, "code", 0) or 0
                    self.on_disconnect(code, str(exc))

                if not self._reconnect:
                    return

                attempt += 1
                if self.on_reconnect:
                    self.on_reconnect(attempt)

                await asyncio.sleep(self._reconnect_delay)

    def disconnect(self) -> None:
        """Signal the client to stop and close the connection."""
        self._closed = True
        if self._ws:
            asyncio.ensure_future(self._ws.close())

    def subscribe(self, channel: str, symbol: str | None = None) -> None:
        """Subscribe to a channel. Can be called before connect()."""
        sub: dict[str, str] = {"channel": channel}
        if symbol:
            sub["symbol"] = symbol

        if sub not in self._subscriptions:
            self._subscriptions.append(sub)

        if self._ws and not self._ws.closed:
            asyncio.ensure_future(self._send({"action": "subscribe", **sub}))

    def unsubscribe(self, channel: str, symbol: str | None = None) -> None:
        """Unsubscribe from a channel."""
        sub: dict[str, str] = {"channel": channel}
        if symbol:
            sub["symbol"] = symbol

        self._subscriptions = [s for s in self._subscriptions if s != sub]

        if self._ws and not self._ws.closed:
            asyncio.ensure_future(self._send({"action": "unsubscribe", **sub}))

    async def _authenticate(self) -> None:
        if not self._api_key or not self._api_secret:
            return
        timestamp = int(time.time() * 1000)
        signature = sign(self._api_secret, str(timestamp), "GET", "/ws")
        await self._send({
            "action": "auth",
            "apiKey": self._api_key,
            "signature": signature,
            "timestamp": timestamp,
        })

    async def _send(self, data: Any) -> None:
        if self._ws and not self._ws.closed:
            await self._ws.send(json.dumps(data))
