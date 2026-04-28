from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# -- Market Data --

@dataclass
class MarketMeta:
    name: str
    sz_decimals: int
    max_leverage: int

@dataclass
class OrderbookLevel:
    px: str
    sz: str
    n: int

@dataclass
class OrderbookResponse:
    coin: str
    levels: tuple[list[OrderbookLevel], list[OrderbookLevel]]  # (bids, asks)
    time: int

@dataclass
class Candle:
    t: int
    o: str
    h: str
    l: str
    c: str
    v: str

# -- Orders --

@dataclass
class PlaceOrderParams:
    coin: str
    is_buy: bool
    price: float
    size: float
    user_address: str
    order_type: str | None = None        # "limit", "ioc", "gtc"
    reduce_only: bool | None = None

@dataclass
class PlaceOrderResponse:
    success: bool
    oid: int | None = None
    status: str | None = None
    error: str | None = None

@dataclass
class PlaceTpSlParams:
    coin: str
    is_long: bool
    size: float
    user_address: str
    take_profit: float | None = None
    stop_loss: float | None = None

@dataclass
class PlaceTpSlResponse:
    success: bool
    tp_oid: int | None = None
    sl_oid: int | None = None
    error: str | None = None

@dataclass
class CancelOrderResponse:
    success: bool
    oid: int
    status: str

@dataclass
class OpenOrder:
    coin: str
    oid: int
    side: str
    sz: str
    limit_px: str
    timestamp: int
    orig_sz: str

# -- Account --

@dataclass
class Leverage:
    type: str
    value: int

@dataclass
class Position:
    coin: str
    szi: str
    entry_px: str
    position_value: str
    unrealized_pnl: str
    return_on_equity: str
    leverage: Leverage
    liquidation_px: str

@dataclass
class AssetPosition:
    position: Position

@dataclass
class MarginSummary:
    account_value: str
    total_margin_used: str
    total_ntl_pos: str
    total_raw_usd: str

@dataclass
class AccountState:
    asset_positions: list[AssetPosition]
    cross_margin_summary: MarginSummary
    withdrawable: str

@dataclass
class Fill:
    coin: str
    px: str
    sz: str
    side: str
    time: int
    fee: str
    oid: int

@dataclass
class FundingDelta:
    type: str
    coin: str
    usdc: str
    szi: str
    funding_rate: str

@dataclass
class FundingEntry:
    time: int
    hash: str
    delta: FundingDelta

# -- Leverage --

@dataclass
class SetLeverageParams:
    coin: str
    leverage: int
    is_cross: bool
    user_address: str

@dataclass
class SetLeverageResponse:
    success: bool
    leverage: int
    is_cross: bool

# -- Agent --

@dataclass
class AgentInfo:
    configured: bool
    agent_approved: bool
    builder_approved: bool
    agent_address: str | None = None
    agent_approved_at: str | None = None

@dataclass
class AgentApproveDataResponse:
    success: bool
    typed_data: dict[str, Any]
    agent_address: str
    nonce: int
    is_mainnet: bool

# -- Users --

@dataclass
class User:
    id: int
    wallet_address: str
    agent_approved: bool
    builder_approved: bool
    created_at: str
    updated_at: str
    agent_address: str | None = None
    agent_approved_at: str | None = None

@dataclass
class RegisterResponse:
    success: bool
    user: User

# -- API Keys --

@dataclass
class ApiKeyResponse:
    success: bool
    key_id: str
    secret: str
    label: str
    scopes: str
    created_at: str

@dataclass
class ApiKeyInfo:
    id: int
    key_id: str
    full_key_id: str
    label: str
    scopes: str
    is_active: bool
    created_at: str
    last_used_at: str | None = None

# -- Points --

@dataclass
class PointsSummary:
    total_points: float
    claimed_points: float
    available_points: float
    tier: str
    tier_multiplier: float
    maker_volume_30d: float
    taker_volume_30d: float

@dataclass
class PointsHistoryEntry:
    epoch_date: str
    points_earned: float
    depth_score: float
    spread_score: float
    uptime_score: float
    maker_taker_ratio: float
    lus: float
    tier: str
    tier_multiplier: float

# -- Leaderboard & Stats --

@dataclass
class LeaderboardEntry:
    rank: int
    wallet_address: str
    account_value: float
    total_pnl: float
    total_volume: float
    win_rate: float
    positions_count: int
    agent_approved: bool
    builder_approved: bool

@dataclass
class PlatformStats:
    total_users: int
    active_users: int
    total_volume_24h: float
    total_trades_24h: int
    total_open_interest: float
    total_account_value: float

@dataclass
class MarketStats:
    coin: str
    open_interest: float
    volume_24h: float
    trades_24h: int
    pnl: float
    traders: int
