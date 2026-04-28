# Matrix Markets API - Python SDK

Official Python client for the [Matrix Markets](https://matrix.markets) trading platform API. Trade perpetual futures on Hyperliquid L1 with full REST and WebSocket support.

Includes both **synchronous** and **async** clients.

## Installation

```bash
pip install matrix-markets-api
```

## Quick Start

### Sync

```python
from matrix_markets import MatrixMarkets

# Public endpoints — no auth needed
client = MatrixMarkets()

prices = client.get_prices()
print(prices)  # {"BTC": "76584.0", "ETH": "1456.2", ...}

# Authenticated endpoints
client = MatrixMarkets(
    api_key="brx_your_api_key",
    api_secret="your_api_secret",
)

state = client.get_account_state("0xYourWallet")
print(state["crossMarginSummary"]["accountValue"])
```

### Async

```python
import asyncio
from matrix_markets import AsyncMatrixMarkets

async def main():
    async with AsyncMatrixMarkets(
        api_key="brx_...",
        api_secret="...",
    ) as client:
        prices = await client.get_prices()
        book = await client.get_orderbook("BTC")
        print(prices, book)

asyncio.run(main())
```

## Configuration

```python
client = MatrixMarkets(
    base_url="https://matrix.markets",  # default
    api_key="brx_...",                   # required for private endpoints
    api_secret="...",                     # required for private endpoints
    timeout=10,                          # request timeout in seconds (default: 10)
)
```

## Authentication

Private endpoints require an API key and secret. Generate them from the [Settings](https://matrix.markets) page or programmatically.

Every authenticated request is signed with HMAC-SHA256:

```
signature = HMAC-SHA256(
    key   = api_secret,
    msg   = timestamp + method + path + body
)
```

The SDK handles this automatically — just provide your `api_key` and `api_secret`.

### Headers sent on authenticated requests

| Header | Description |
|--------|-------------|
| `X-API-KEY` | Your API key (`brx_...`) |
| `X-API-SIGNATURE` | HMAC-SHA256 signature |
| `X-API-TIMESTAMP` | Unix timestamp in milliseconds |

---

## REST API Reference

All methods are available on both `MatrixMarkets` (sync) and `AsyncMatrixMarkets` (async, prefix with `await`).

### Market Data (Public)

#### `get_markets()`

Get all available markets with metadata.

```python
markets = client.get_markets()
# {
#   "universe": [
#     {"name": "BTC", "szDecimals": 5, "maxLeverage": 50},
#     {"name": "ETH", "szDecimals": 4, "maxLeverage": 50},
#   ]
# }
```

#### `get_prices()`

Get mid prices for all markets.

```python
prices = client.get_prices()
# {"BTC": "76584.0", "ETH": "1456.2", "SOL": "84.51", ...}
```

#### `get_orderbook(coin)`

Get L2 orderbook for a market.

```python
book = client.get_orderbook("BTC")
# {
#   "coin": "BTC",
#   "levels": [
#     [{"px": "76711.0", "sz": "20.123", "n": 78}, ...],  # bids
#     [{"px": "76712.0", "sz": "15.450", "n": 52}, ...]   # asks
#   ],
#   "time": 1705312200000
# }
```

#### `get_candles(coin, *, interval, start_time, end_time)`

Get candlestick data.

```python
candles = client.get_candles(
    "ETH",
    interval="1h",             # 1m, 5m, 15m, 1h, 4h, 1d
    start_time=1705000000000,
    end_time=1705312200000,
)
# [{"t": 1705312200000, "o": "1450.0", "h": "1460.0", "l": "1448.0", "c": "1456.2", "v": "12345.6"}]
```

#### `get_meta()`

Get perpetuals metadata (leverage limits, size decimals).

```python
meta = client.get_meta()
```

#### `get_asset_contexts()`

Get asset contexts (funding rates, open interest, mark prices).

```python
ctx = client.get_asset_contexts()
```

---

### Orders (Authenticated)

#### `place_order(**kwargs)`

Place a limit or IOC order.

```python
order = client.place_order(
    coin="BTC",
    is_buy=True,
    price=76000,
    size=0.01,
    order_type="gtc",          # "limit", "ioc", "gtc"
    reduce_only=False,         # optional
    user_address="0x...",
)
# {"success": True, "oid": 123456, "status": "order:accepted"}
```

#### `place_tp_sl(**kwargs)`

Place take-profit and/or stop-loss trigger orders.

```python
tpsl = client.place_tp_sl(
    coin="BTC",
    is_long=True,
    size=0.01,
    take_profit=80000,         # optional
    stop_loss=72000,           # optional
    user_address="0x...",
)
# {"success": True, "tpOid": 123457, "slOid": 123458}
```

#### `cancel_order(oid, *, coin, user_address)`

Cancel an open order.

```python
result = client.cancel_order(123456, coin="BTC", user_address="0x...")
# {"success": True, "oid": 123456, "status": "order:cancelled"}
```

#### `get_open_orders(address)`

Get all open orders for a user.

```python
orders = client.get_open_orders("0x...")
# [{"coin": "BTC", "oid": 123456, "side": "B", "sz": "0.01", "limitPx": "76000.0", ...}]
```

---

### Account (Authenticated)

#### `get_account_state(address)`

Get full account state including margin and positions.

```python
state = client.get_account_state("0x...")
# {
#   "assetPositions": [{
#     "position": {
#       "coin": "BTC", "szi": "0.5", "entryPx": "76000.0",
#       "positionValue": "38340.0", "unrealizedPnl": "340.0",
#       "returnOnEquity": "0.089",
#       "leverage": {"type": "cross", "value": 10},
#       "liquidationPx": "68500.0"
#     }
#   }],
#   "crossMarginSummary": {
#     "accountValue": "50000.00", "totalMarginUsed": "3834.00",
#     "totalNtlPos": "38340.00", "totalRawUsd": "50000.00"
#   },
#   "withdrawable": "46000.00"
# }
```

#### `get_positions(address)`

Get open positions.

```python
positions = client.get_positions("0x...")
```

#### `get_fills(address)`

Get recent trade fills.

```python
fills = client.get_fills("0x...")
# [{"coin": "BTC", "px": "76584.0", "sz": "0.01", "side": "B", "time": 1705312200000, "fee": "0.383", "oid": 123456}]
```

#### `get_funding(address, *, start_time, end_time)`

Get funding payment history.

```python
funding = client.get_funding("0x...", start_time=1705000000000, end_time=1705312200000)
# [{"time": ..., "hash": "0x...", "delta": {"type": "funding", "coin": "BTC", "usdc": "-1.23", ...}}]
```

#### `get_order_history(address, *, start_time, end_time)`

Get historical orders (last 30 days by default).

```python
history = client.get_order_history("0x...")
```

#### `get_activity(address)`

Get account activity (deposits, withdrawals, transfers, liquidations).

```python
activity = client.get_activity("0x...")
```

---

### Leverage

#### `set_leverage(**kwargs)`

Update leverage for a coin.

```python
result = client.set_leverage(
    coin="BTC",
    leverage=10,
    is_cross=False,            # False = isolated, True = cross
    user_address="0x...",
)
# {"success": True, "leverage": 10, "isCross": False}
```

---

### Withdraw & Transfer (Authenticated)

#### `withdraw(**kwargs)`

Initiate USDC withdrawal to Arbitrum.

```python
result = client.withdraw(
    user_address="0x...",
    destination="0xArbitrumAddress...",
    amount="1000.50",
)
# {"success": True, "message": "Withdrawal initiated successfully"}
```

#### `transfer(**kwargs)`

Internal transfer to another Hyperliquid user.

```python
result = client.transfer(
    user_address="0x...",
    destination="0xRecipient...",
    amount="500.00",
)
```

---

### Agent Wallet

Matrix Markets uses per-user agent wallets for trading. The agent wallet can only place trades — it cannot withdraw funds.

#### `get_agent_info(user_address)`

Get agent wallet status and approval state.

```python
info = client.get_agent_info("0x...")
# {"configured": True, "agentAddress": "0x...", "agentApproved": True, "builderApproved": False}
```

#### `generate_agent(user_address)`

Generate a new agent wallet for a user.

```python
agent = client.generate_agent("0x...")
# {"agentAddress": "0x..."}
```

#### `get_agent_approve_data(user_address)`

Get EIP-712 typed data for agent approval signing.

```python
data = client.get_agent_approve_data("0x...")
# {"success": True, "typedData": {...}, "agentAddress": "0x...", "nonce": 1234567890, "isMainnet": True}
```

#### `approve_agent(**kwargs)`

Submit signed agent approval to Hyperliquid.

```python
result = client.approve_agent(
    user_address="0x...",
    signature="0xSignedData...",
    nonce=1234567890,
)
```

---

### Builder Fee

The platform collects a builder fee (0.1%) on every trade. Users must approve once via EIP-712 signature.

#### `get_builder_approve_data(user_address)`

```python
data = client.get_builder_approve_data("0x...")
```

#### `approve_builder(**kwargs)`

```python
result = client.approve_builder(
    user_address="0x...",
    signature="0xSignedData...",
    nonce=1234567890,
)
```

---

### Users

#### `register(wallet_address)`

Register or login by wallet address. Automatically generates an agent wallet.

```python
result = client.register("0x...")
# {"success": True, "user": {"id": 1, "walletAddress": "0x...", "agentAddress": "0x...", ...}}
```

#### `get_user(address)`

Get user info by wallet address.

```python
user = client.get_user("0x...")
```

---

### API Keys

#### `create_api_key(**kwargs)`

Create a new API key/secret pair.

```python
key = client.create_api_key(
    wallet_address="0x...",
    label="Trading Bot v1",
    scopes=["trade", "read"],  # "trade", "read", "withdraw"
)
# {"success": True, "keyId": "brx_abc123...", "secret": "def456...", ...}
```

#### `get_api_keys(address)`

List all API keys for a user.

```python
keys = client.get_api_keys("0x...")
# {"success": True, "keys": [{"keyId": "brx_...", "label": "...", "scopes": "trade,read", ...}]}
```

#### `delete_api_key(key_id, wallet_address)`

Revoke an API key.

```python
client.delete_api_key("brx_abc123...", "0x...")
```

---

### Points & Rewards

#### `get_points(address)`

Get user's points summary.

```python
points = client.get_points("0x...")
# {"success": True, "points": {"totalPoints": 1000, "tier": "gold", "tierMultiplier": 1.5, ...}}
```

#### `get_points_history(address)`

Get points history by epoch.

```python
history = client.get_points_history("0x...")
```

#### `claim_points(address)`

Claim available points.

```python
client.claim_points("0x...")
```

#### `get_points_leaderboard()`

```python
leaderboard = client.get_points_leaderboard()
```

---

### Platform

#### `get_leaderboard()`

Get the trading leaderboard.

```python
lb = client.get_leaderboard()
# {"success": True, "leaderboard": [{"rank": 1, "walletAddress": "0x...", ...}], "stats": {...}}
```

#### `get_stats()`

Get platform statistics.

```python
stats = client.get_stats()
# {"success": True, "stats": {"totalVolume24h": 5000000, ...}, "markets": [...]}
```

---

### OTP & Email

#### `request_otp(email)`

Send an OTP code to email (email must be whitelisted).

```python
client.request_otp("user@example.com")
```

#### `verify_otp(email, code)`

Verify an OTP code.

```python
client.verify_otp("user@example.com", "123456")
```

#### `link_email(email, wallet_address)`

Link a verified email to a wallet address.

```python
client.link_email("user@example.com", "0x...")
```

#### `get_wallet_by_email(email)`

Get the wallet address linked to an email.

```python
result = client.get_wallet_by_email("user@example.com")
# {"walletAddress": "0x..."}
```

---

## WebSocket

Real-time market data and order updates via WebSocket. Fully async with auto-reconnect.

```python
import asyncio
from matrix_markets import MatrixWebSocket
```

### Connection

```python
ws = MatrixWebSocket(
    url="wss://matrix.markets",   # default
    api_key="brx_...",             # optional, for authenticated channels
    api_secret="...",              # optional, for authenticated channels
    reconnect=True,                # auto-reconnect (default: True)
    reconnect_delay=3.0,           # reconnect delay in seconds (default: 3.0)
)
```

### Subscribing to Channels

```python
# Subscribe before or after connecting
ws.subscribe("orderbook", "BTC")
ws.subscribe("trades", "ETH")
ws.subscribe("candle", "SOL")
ws.subscribe("allMids")

# User events (requires api_key/api_secret)
ws.subscribe("userEvents")
```

### Receiving Messages

```python
def on_message(channel: str, data, symbol: str | None):
    match channel:
        case "orderbook":
            print(f"{symbol} orderbook:", data)
        case "trades":
            print(f"{symbol} trade:", data)
        case "allMids":
            print("prices:", data)
        case "userEvents":
            print("user event:", data)

ws.on_message = on_message
```

### Events

```python
ws.on_connect = lambda: print("connected")
ws.on_disconnect = lambda code, reason: print(f"disconnected: {code} {reason}")
ws.on_error = lambda err: print("error:", err)
ws.on_reconnect = lambda attempt: print("reconnecting...", attempt)
```

### Running

```python
async def main():
    ws = MatrixWebSocket(api_key="brx_...", api_secret="...")
    ws.on_message = lambda ch, data, sym: print(ch, sym, data)
    ws.subscribe("orderbook", "BTC")
    await ws.connect()  # runs forever

asyncio.run(main())
```

### Disconnecting

```python
ws.disconnect()
```

### Unsubscribing

```python
ws.unsubscribe("orderbook", "BTC")
```

---

## Async Client

The `AsyncMatrixMarkets` class provides the same API as `MatrixMarkets` but with `async/await`. It uses `aiohttp` under the hood and supports context manager usage.

```python
import asyncio
from matrix_markets import AsyncMatrixMarkets

async def main():
    async with AsyncMatrixMarkets(
        api_key="brx_...",
        api_secret="...",
    ) as client:
        # All methods are async
        prices = await client.get_prices()
        order = await client.place_order(
            coin="BTC",
            is_buy=True,
            price=76000,
            size=0.01,
            user_address="0x...",
        )
        print(prices, order)

asyncio.run(main())
```

Or manage the session manually:

```python
client = AsyncMatrixMarkets(api_key="brx_...", api_secret="...")
prices = await client.get_prices()
await client.close()
```

---

## Error Handling

All methods raise `MatrixApiError` on failure.

```python
from matrix_markets import MatrixApiError

try:
    client.place_order(...)
except MatrixApiError as e:
    print(e)            # "Not enough balance"
    print(e.status)     # 400
    print(e.code)       # "INSUFFICIENT_BALANCE"
    print(e.response)   # full response dict
```

---

## Rate Limits

| Endpoint Type | Limit |
|---------------|-------|
| Public | 100 requests/min |
| Private | 300 requests/min |
| Order Placement | 50 requests/sec |

---

## Symbol Formats

Matrix Markets supports native Hyperliquid perps, spot pairs, and HIP-3 deployed tradfi assets.

| Type | Format | Examples |
|------|--------|---------|
| Native Perps | `SYMBOL` | `BTC`, `ETH`, `SOL` |
| Spot Pairs | `@INDEX` | `@264` |
| HIP-3 Perps | `DEX:SYMBOL` | `xyz:TSLA`, `km:US500`, `cash:GOOGL` |

---

## Dataclasses

The SDK exports typed dataclasses in `matrix_markets.types` for reference, though the REST methods return plain dicts for flexibility:

```python
from matrix_markets.types import (
    MarketMeta, OrderbookLevel, Candle,
    PlaceOrderParams, AccountState, Position, Fill,
    PointsSummary, LeaderboardEntry, PlatformStats,
    # ... and more
)
```

---

## Requirements

- Python >= 3.10
- `aiohttp` >= 3.9 (for async client)
- `websockets` >= 12.0 (for WebSocket client)

The sync client (`MatrixMarkets`) uses only the standard library — no extra dependencies required.

## License

MIT
