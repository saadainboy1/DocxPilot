"""
Read-only Hyperliquid wallet data adapter.

Hyperliquid public Info API:
POST https://api.hyperliquid.xyz/info
No wallet private key is needed to read public account data.

This adapter is for explicitly watched wallet addresses. It is not a
market-wide feed of every trader and does not label wallets as "whales".
"""
from typing import Any
import httpx

INFO_URL = "https://api.hyperliquid.xyz/info"

async def info(payload: dict[str, Any]) -> Any:
    async with httpx.AsyncClient(timeout=12.0) as client:
        response = await client.post(INFO_URL, json=payload)
        response.raise_for_status()
        return response.json()

async def wallet_fills(address: str) -> list[dict[str, Any]]:
    validate_address(address)
    return await info({
        "type": "userFills",
        "user": address,
        "aggregateByTime": True
    })

async def wallet_positions(address: str) -> dict[str, Any]:
    validate_address(address)
    return await info({
        "type": "clearinghouseState",
        "user": address
    })

def validate_address(address: str) -> None:
    if len(address) != 42 or not address.startswith("0x"):
        raise ValueError("Expected a 42-character 0x wallet address")
    try:
        int(address[2:], 16)
    except ValueError as exc:
        raise ValueError("Wallet address must be hexadecimal") from exc
