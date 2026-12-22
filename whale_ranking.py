"""
Transparent Hyperliquid watchlist scoring scaffold.

Input metrics must be collected from documented public data sources and stored
with timestamps/provenance. This module does not discover wallets or claim to
calculate a definitive global top-100 leaderboard.
"""
from dataclasses import dataclass

@dataclass
class WalletMetrics:
    address: str
    account_value_usd: float | None
    realised_pnl_30d_usd: float | None
    realised_pnl_90d_usd: float | None
    max_drawdown_pct: float | None
    profitable_days_90d: int | None
    active_days_90d: int | None
    sample_trades_90d: int | None

def consistency_rate(m: WalletMetrics) -> float | None:
    if not m.profitable_days_90d or not m.active_days_90d or m.active_days_90d <= 0:
        return None
    return max(0.0, min(1.0, m.profitable_days_90d / m.active_days_90d))

def eligible_for_smart_money(m: WalletMetrics) -> bool:
    rate = consistency_rate(m)
    return (
        rate is not None
        and m.sample_trades_90d is not None
        and m.sample_trades_90d >= 30
        and m.max_drawdown_pct is not None
        and m.max_drawdown_pct <= 35
        and m.realised_pnl_90d_usd is not None
        and m.realised_pnl_90d_usd > 0
    )

def categories(metrics: list[WalletMetrics]) -> dict[str, list[WalletMetrics]]:
    known_value = [m for m in metrics if m.account_value_usd is not None]
    known_pnl = [m for m in metrics if m.realised_pnl_90d_usd is not None]
    smart = [m for m in metrics if eligible_for_smart_money(m)]
    return {
        "top_100_by_account_value": sorted(
            known_value, key=lambda m: m.account_value_usd or 0, reverse=True
        )[:100],
        "top_realised_pnl": sorted(
            known_pnl, key=lambda m: m.realised_pnl_90d_usd or 0, reverse=True
        )[:100],
        "smart_money": sorted(
            smart,
            key=lambda m: (
                consistency_rate(m) or 0,
                m.realised_pnl_90d_usd or 0,
                -(m.max_drawdown_pct or 100)
            ),
            reverse=True
        )[:100],
    }
