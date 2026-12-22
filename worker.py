"""Cloudflare Python Worker entrypoint for TradePilot.

API routes are handled by FastAPI. All other paths are resolved through the
Workers Static Assets binding.
"""
from fastapi import Request
from fastapi.responses import Response
from workers import asgi

from backend.main import app


async def _asset_response(path: str, request: Request) -> Response:
    env = request.scope["env"]
    asset_path = path or "/"
    asset_url = "https://tradepilot-assets.invalid" + asset_path
    result = await env.ASSETS.fetch(asset_url)
    body = await result.bytes()
    headers = dict(result.headers)
    return Response(content=body, status_code=result.status, headers=headers)


@app.get("/", include_in_schema=False)
async def serve_home(request: Request):
    return await _asset_response("/", request)


@app.get("/{path:path}", include_in_schema=False)
async def serve_frontend(path: str, request: Request):
    return await _asset_response("/" + path, request)


Default = asgi.entrypoint(app)
