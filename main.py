"""TradePilot API: live public market intelligence; no private account access or order execution."""
from __future__ import annotations
import asyncio
from typing import Any
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
try:
    from .hyperliquid import wallet_fills, wallet_positions, validate_address
except ImportError:
    from hyperliquid import wallet_fills, wallet_positions, validate_address

app = FastAPI(title="TradePilot Market Intelligence API", version="2.0.0")
BINANCE = "https://fapi.binance.com"
VALID_SYMBOL = __import__('re').compile(r"^[A-Z0-9]{3,24}$")

class TradeProposal(BaseModel):
    symbol: str = Field(min_length=3, max_length=24)
    side: str
    entry: float = Field(gt=0)
    stop_loss: float = Field(gt=0)
    take_profit: float = Field(gt=0)
    leverage: int = Field(ge=1, le=50)
    risk_percent: float = Field(gt=0, le=1.0)
    account_equity: float | None = Field(default=None, gt=0)

async def binance_get(client: httpx.AsyncClient, path: str, params: dict[str, Any]):
    r = await client.get(BINANCE + path, params=params)
    r.raise_for_status()
    return r.json()

@app.get('/api/health')
def health():
    return {'status':'ok','version':'2.0.0','market_data':'public Binance USD-M Futures','execution_enabled':False,'account_connected':False}

@app.get('/api/market/{symbol}')
async def market_snapshot(symbol: str):
    symbol = symbol.upper()
    if not VALID_SYMBOL.fullmatch(symbol) or not symbol.endswith('USDT'):
        raise HTTPException(400, 'Use a valid USDT-margined futures symbol, e.g. BTCUSDT')
    timeout = httpx.Timeout(9.0, connect=4.0)
    try:
        async with httpx.AsyncClient(timeout=timeout, headers={'User-Agent':'TradePilot/2.0'}) as c:
            tasks = [
                binance_get(c,'/fapi/v1/premiumIndex',{'symbol':symbol}),
                binance_get(c,'/fapi/v1/openInterest',{'symbol':symbol}),
                binance_get(c,'/futures/data/openInterestHist',{'symbol':symbol,'period':'5m','limit':2}),
                binance_get(c,'/futures/data/globalLongShortAccountRatio',{'symbol':symbol,'period':'5m','limit':1}),
                binance_get(c,'/fapi/v1/depth',{'symbol':symbol,'limit':20}),
                binance_get(c,'/fapi/v1/klines',{'symbol':symbol,'interval':'5m','limit':2}),
                binance_get(c,'/fapi/v1/ticker/24hr',{'symbol':symbol}),
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
        names=['premium','oi','oi_hist','ls','depth','klines','ticker']
        d=dict(zip(names,results))
        def val(k, default=None): return d[k] if not isinstance(d[k], Exception) else default
        premium, oi, hist, ls, depth, klines, ticker = (val(k) for k in names)
        if not premium or not ticker: raise RuntimeError('Binance market feed unavailable')
        oi_change = None
        if isinstance(hist,list) and len(hist)>=2:
            old=float(hist[-2].get('sumOpenInterestValue') or hist[-2].get('sumOpenInterest') or 0)
            new=float(hist[-1].get('sumOpenInterestValue') or hist[-1].get('sumOpenInterest') or 0)
            if old: oi_change=(new/old-1)*100
        ratio = float(ls[0]['longShortRatio']) if isinstance(ls,list) and ls else None
        bid_usd=ask_usd=None
        if isinstance(depth,dict):
            bid_usd=sum(float(p)*float(q) for p,q in depth.get('bids',[])[:10])
            ask_usd=sum(float(p)*float(q) for p,q in depth.get('asks',[])[:10])
        candle_change=None
        if isinstance(klines,list) and len(klines)>=2 and float(klines[-2][4]):
            candle_change=(float(klines[-1][4])/float(klines[-2][4])-1)*100
        return {
            'symbol':symbol,'price':float(premium['markPrice']),'index_price':float(premium['indexPrice']),
            'funding_rate':float(premium['lastFundingRate']),'next_funding_time':int(premium['nextFundingTime']),
            'open_interest':float(oi['openInterest']) if isinstance(oi,dict) else None,
            'open_interest_change_5m_pct':oi_change,'long_short_account_ratio':ratio,
            'bid_depth_top10_usdt':bid_usd,'ask_depth_top10_usdt':ask_usd,
            'depth_imbalance_pct':((bid_usd-ask_usd)/(bid_usd+ask_usd)*100) if bid_usd is not None and ask_usd is not None and bid_usd+ask_usd else None,
            'book_bids':depth.get('bids',[])[:8] if isinstance(depth,dict) else [],
            'book_asks':depth.get('asks',[])[:8] if isinstance(depth,dict) else [],
            'last_5m_candle_change_pct':candle_change,'change_24h_pct':float(ticker['priceChangePercent']),
            'quote_volume_24h':float(ticker['quoteVolume']),'source':'Binance USD-M public market endpoints',
            'partial_data':any(isinstance(d[k],Exception) for k in ['oi','oi_hist','ls','depth','klines'])
        }
    except (httpx.HTTPError, KeyError, ValueError, TypeError, RuntimeError):
        raise HTTPException(502,'Binance market data temporarily unavailable; retry shortly')

@app.post('/api/trade/validate')
def validate_trade(p: TradeProposal):
    side=p.side.upper()
    if side not in {'LONG','SHORT'}: raise HTTPException(400,'Side must be LONG or SHORT')
    if side=='LONG' and not (p.stop_loss < p.entry < p.take_profit): raise HTTPException(400,'For LONG: stop loss < entry < take profit')
    if side=='SHORT' and not (p.take_profit < p.entry < p.stop_loss): raise HTTPException(400,'For SHORT: take profit < entry < stop loss')
    stop_pct=abs(p.entry-p.stop_loss)/p.entry*100
    target_pct=abs(p.take_profit-p.entry)/p.entry*100
    rr=target_pct/stop_pct if stop_pct else 0
    if rr < 1.0: raise HTTPException(400,'Risk/reward is below 1:1; improve the setup before considering it')
    qty=None; risk_amount=None
    if p.account_equity:
        risk_amount=p.account_equity*p.risk_percent
        qty=risk_amount/abs(p.entry-p.stop_loss)
    return {'valid':True,'requires_user_confirmation':True,'execution_enabled':False,
            'message':'Proposal structure and basic risk/reward checks passed. No order was sent.',
            'stop_distance_pct':round(stop_pct,4),'target_distance_pct':round(target_pct,4),
            'risk_reward':round(rr,2),'estimated_quantity':qty,'risk_amount_quote':risk_amount,
            'warning':'This does not verify live mark price, exchange filters, fees, slippage, margin, liquidation price or account equity.'}

@app.get('/api/hyperliquid/wallet/{address}/fills')
async def fills(address:str):
    try:
        validate_address(address)
        return {'source':'Hyperliquid public Info API','wallet':address,'fills':await wallet_fills(address)}
    except ValueError as e: raise HTTPException(400,str(e))
    except Exception: raise HTTPException(502,'Hyperliquid data temporarily unavailable')

@app.get('/api/hyperliquid/wallet/{address}/positions')
async def positions(address:str):
    try:
        validate_address(address)
        state = await wallet_positions(address)
        return {'source':'Hyperliquid public Info API','wallet':address,'positions':state.get('assetPositions', []) if isinstance(state, dict) else []}
    except ValueError as e: raise HTTPException(400,str(e))
    except Exception: raise HTTPException(502,'Hyperliquid data temporarily unavailable')
