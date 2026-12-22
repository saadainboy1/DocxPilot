# TradePilot · AI Trading Terminal 2.0

A mobile-first, installable PWA and Cloudflare Python Worker for Binance USD-M Futures market intelligence. The dashboard is designed around the user's requested terminal workflow: market scanner, strategy engine, derivatives flow, risk desk, Hyperliquid wallet monitor, event log and an approval-first execution safety lock.

## What works in this release

- Live public Binance USD-M Futures watchlist: BTCUSDT, ETHUSDT, SOLUSDT and BNBUSDT.
- Live per-symbol public market snapshot: mark/index price, current funding rate, open interest, 5-minute OI change when available, global long/short account ratio, top-10 order-book depth imbalance, 5-minute price change and 24-hour quote volume.
- Multi-timeframe strategy research from Binance Futures candles, with seven selectable strategy families combined in the signal engine: MA Ribbon, Relative Strength/Weakness Exit, Momentum Scalping, Pivot Point Scalping, RMI Synchronization, Predictive Linear Regression Channel, and EMA Crossover + RSI Filter.
- Market-regime classification: Trending, Range-bound, High-volatility and Low-volatility. Low-volatility or weak/conflicting confluence returns NO TRADE.
- Derivatives context is appended to analysis when the Binance public endpoints respond. Missing fields are marked unavailable; no missing data is fabricated.
- Hyperliquid read-only monitoring for a public wallet address supplied by the user: recent fills and open positions.
- Trade proposal form with directional price-order validation, risk/reward check, optional account-equity risk estimate and leverage ceiling of 50x.
- Installable iPhone PWA, responsive layout and local event log.

## Important boundaries — read before using

This is a **market-intelligence and trade-planning release, not a live trading bot**. It does not connect to a private Binance account, read account equity or positions, submit orders, manage stops, or run unattended trades. The approval lock is intentional: the execution service has not been implemented or security-tested. The 50x value is a configured ceiling in the proposal planner, not a recommendation.

The strategy engine is a transparent, rule-based technical confluence model, not a trained AI model. Its score is not a probability of profit. It does not promise 90% or 99% success. The current build does not provide a liquidation heatmap, historical liquidation-cluster map, live liquidation websocket, news catalyst classifier, automatic Hyperliquid whale discovery, or verified whale copy-trading signal. A user-supplied wallet lookup is not a global whale feed. Do not interpret missing data as zero.

Never paste Binance API keys or secrets into the website, browser storage, a source file, or GitHub. This release does not ask for them. Before any future execution integration, it needs a separately deployed authenticated backend, encrypted server-side secret management, IP restrictions, no withdrawal permission, Binance Futures Testnet validation, exchange filter checks, mark-price and liquidation-distance checks, account-level risk sizing, idempotent order handling, audit logs, rate limits, kill switch and explicit per-order approval. Do not enable real-money execution until those controls are independently tested.

## Cloudflare deployment

This project is configured as a Cloudflare Python Worker with Workers Static Assets. It does not require Render or a separate Python server.

### Prerequisites

- Cloudflare account with Workers enabled.
- A computer with Node.js LTS and `uv` installed. The initial deployment uses the Wrangler CLI; the iPhone can use the deployed site afterward.
- Python 3.13 toolchain. `.python-version` pins `3.13.11`; `pyproject.toml` requires `>=3.13,<3.14` and `wrangler.jsonc` pins a Python-3.13-compatible Workers compatibility date to avoid the previously encountered PyO3/Python 3.14 build failure.

### Deploy

1. Extract this ZIP and open a terminal inside the `TradePilot_PWA` folder.
2. Confirm the toolchain: `uv run python --version` (must report Python 3.13.x).
3. Install/sync dependencies: `uv sync`.
4. Authenticate: `uv run pywrangler login`.
5. Test locally: `uv run pywrangler dev`.
6. In the local URL, check `/api/health`, the dashboard, market snapshot, analysis and proposal validation.
7. Publish: `uv run pywrangler deploy`.
8. Open the HTTPS `workers.dev` URL in Safari on iPhone → Share → Add to Home Screen.

Do not set a Python 3.14 runtime or change the compatibility date without first verifying that the full dependency toolchain supports it.

### Custom domain

A custom hostname such as `tradepilot.example.com` only works after the parent domain has been added to the same Cloudflare account and its zone is Active. Otherwise use the generated `workers.dev` URL. Do not guess or add DNS records for a domain that is not an active Cloudflare zone.

## API routes

- `GET /api/health` — service health and explicit execution/account state.
- `GET /api/market/{symbol}` — public Binance Futures market snapshot.
- `POST /api/trade/validate` — proposal structure and basic risk/reward validation; never sends an order.
- `GET /api/hyperliquid/wallet/{address}/fills` — public fills for a specified wallet.
- `GET /api/hyperliquid/wallet/{address}/positions` — open positions for a specified wallet.

## Local preview

For a simple local API preview outside Cloudflare, install `backend/requirements.txt` in Python 3.12+ and run `uvicorn backend.main:app --reload` from this folder. The PWA static files are normally served by the Cloudflare Worker; for local browser testing, use a static server for `frontend/` and configure same-origin API proxying, or use `pywrangler dev` for the intended full stack.
