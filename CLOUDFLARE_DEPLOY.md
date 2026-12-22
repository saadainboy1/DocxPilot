# Cloudflare quick deployment

1. Extract the ZIP on a computer and open a terminal in `TradePilot_PWA`.
2. Install Node.js LTS and `uv` if they are not already installed.
3. Run `uv run python --version` and verify Python 3.13.x.
4. Run `uv sync`.
5. Run `uv run pywrangler login` and complete Cloudflare sign-in.
6. Run `uv run pywrangler dev` and test `/api/health` and the dashboard.
7. Run `uv run pywrangler deploy`.
8. Open the generated `workers.dev` HTTPS address in Safari on iPhone, then Share → Add to Home Screen.

The project pins Python 3.13.11 and a compatible Workers runtime date to avoid the previously reported Python 3.14 / PyO3 build failure. Keep these pins unchanged until the dependency stack is verified against a newer Python runtime.

A custom domain is optional. The parent domain must first exist as an Active zone in the same Cloudflare account. If it does not, use the generated `workers.dev` hostname.

**Execution is disabled in this release.** Do not add Binance API secrets to frontend files, GitHub or browser storage. This release reads public market data and validates proposals only.
