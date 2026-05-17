from __future__ import annotations

import json
import logging
import socket
import ssl
import time
from http.cookies import SimpleCookie
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# State is persisted here — commit this file to share with teammates
STATE_FILE = Path(__file__).parent / "curler_data.json"

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("curler")

app = FastAPI(title="Curler API", version="1.0.0")


def _cors_headers(origin: str | None) -> dict[str, str]:
    """Return CORS headers. Echo the exact origin so credentials work too."""
    return {
        "Access-Control-Allow-Origin": origin or "*",
        "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS, HEAD",
        "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Credentials": "true",
        "Access-Control-Max-Age": "86400",
    }


@app.middleware("http")
async def cors_and_logging(request: Request, call_next) -> Response:
    origin = request.headers.get("origin")
    start = time.perf_counter()

    # Handle CORS preflight immediately — never reaches a route handler.
    if request.method == "OPTIONS":
        logger.info("→ OPTIONS (preflight) %s  origin=%s", request.url, origin)
        return Response(status_code=200, headers=_cors_headers(origin))

    logger.info("→ %s %s  origin=%s", request.method, request.url, origin)

    try:
        response = await call_next(request)
    except Exception as exc:
        elapsed = (time.perf_counter() - start) * 1000
        logger.error("  ✗ Unhandled exception after %.1f ms: %s", elapsed, exc, exc_info=True)
        # Return a JSON error with CORS headers so the browser can read the body.
        import json as _json
        return Response(
            content=_json.dumps({"detail": str(exc)}),
            status_code=500,
            media_type="application/json",
            headers=_cors_headers(origin),
        )

    # Attach CORS headers to every real response.
    for key, value in _cors_headers(origin).items():
        response.headers[key] = value

    elapsed = (time.perf_counter() - start) * 1000
    level = logging.WARNING if response.status_code >= 400 else logging.INFO
    logger.log(level, "← %s  %.1f ms  %s %s", response.status_code, elapsed, request.method, request.url)
    return response


class ResolveEntry(BaseModel):
    host: str           # e.g. "api.example.com"
    port: int           # e.g. 443
    address: str        # e.g. "192.168.1.10"


class RequestPayload(BaseModel):
    method: str
    url: str
    headers: dict[str, str] = {}
    body: Optional[str] = None
    body_type: str = "none"          # none | raw | form | json
    resolve: list[ResolveEntry] = []
    follow_redirects: bool = True
    verify_ssl: bool = True
    timeout: int = 30


class ResponseData(BaseModel):
    status_code: int
    headers: dict[str, str]
    body: str
    elapsed_ms: float
    cookies: dict[str, str]


def build_ssl_context(verify_ssl: bool) -> ssl.SSLContext | bool:
    if not verify_ssl:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
    return True


def build_transport(resolve_entries: list[ResolveEntry], verify_ssl: bool) -> httpx.AsyncHTTPTransport:
    """Build an async httpx transport that honours --resolve style entries."""
    ssl_arg = build_ssl_context(verify_ssl)

    if not resolve_entries:
        return httpx.AsyncHTTPTransport(verify=ssl_arg)

    # Map (host, port) -> override IP address
    resolve_map: dict[tuple[str, int], str] = {
        (e.host, e.port): e.address for e in resolve_entries
    }

    class ResolvingAsyncTransport(httpx.AsyncHTTPTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            host = request.url.host
            port = request.url.port or (443 if request.url.scheme == "https" else 80)
            override_ip = resolve_map.get((host, port))
            if override_ip:
                logger.debug("  --resolve: %s:%s → %s", host, port, override_ip)
                # Keep the original Host header, but route to the override IP
                request.headers["host"] = host
                new_url = request.url.copy_with(host=override_ip)
                request = httpx.Request(
                    method=request.method,
                    url=new_url,
                    headers=request.headers,
                    stream=request.stream,
                    extensions=request.extensions,
                )
            return await super().handle_async_request(request)

    return ResolvingAsyncTransport(verify=ssl_arg)


@app.post("/execute", response_model=ResponseData)
async def execute_request(payload: RequestPayload) -> ResponseData:
    transport = build_transport(payload.resolve, payload.verify_ssl)

    content: bytes | None = None
    headers = dict(payload.headers)

    if payload.body_type == "json" and payload.body:
        content = payload.body.encode()
        headers.setdefault("Content-Type", "application/json")
    elif payload.body_type == "raw" and payload.body:
        content = payload.body.encode()
    elif payload.body_type == "form" and payload.body:
        # body is URL-encoded string
        content = payload.body.encode()
        headers.setdefault("Content-Type", "application/x-www-form-urlencoded")

    try:
        async with httpx.AsyncClient(
            transport=transport,
            follow_redirects=payload.follow_redirects,
            timeout=payload.timeout,
        ) as client:
            response = await client.request(
                method=payload.method.upper(),
                url=payload.url,
                headers=headers,
                content=content,
            )
    except httpx.ConnectError as e:
        raise HTTPException(status_code=502, detail=f"Connection error: {e}")
    except httpx.TimeoutException as e:
        raise HTTPException(status_code=504, detail=f"Request timed out: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    elapsed_ms = response.elapsed.total_seconds() * 1000 if response.elapsed else 0.0

    # Collect all header values including duplicates (e.g. multiple Set-Cookie).
    # multi_items() returns every (name, value) pair without deduplication.
    headers_dict: dict[str, str] = {}
    for key, val in response.headers.multi_items():
        k_lower = key.lower()
        if k_lower in headers_dict:
            headers_dict[k_lower] = headers_dict[k_lower] + "\n" + val
        else:
            headers_dict[k_lower] = val

    # Parse cookies directly from every Set-Cookie header so domain filtering
    # by httpx's cookie jar doesn't silently drop cookies.
    cookies_dict: dict[str, str] = {}
    for key, val in response.headers.multi_items():
        if key.lower() == "set-cookie":
            sc = SimpleCookie()
            try:
                sc.load(val)
                for cookie_name, morsel in sc.items():
                    cookies_dict[cookie_name] = morsel.value
            except Exception:
                pass
    # Fall back to httpx cookie jar for any cookies it parsed that we may have missed.
    for k, v in response.cookies.items():
        cookies_dict.setdefault(k, v)

    return ResponseData(
        status_code=response.status_code,
        headers=headers_dict,
        body=response.text,
        elapsed_ms=elapsed_ms,
        cookies=cookies_dict,
    )


# ---------------------------------------------------------------------------
# State persistence endpoints
# ---------------------------------------------------------------------------

@app.get("/state")
async def get_state() -> JSONResponse:
    """Return the saved app state (collections + environments) from disk."""
    if not STATE_FILE.exists():
        logger.info("No state file found, returning empty state")
        return JSONResponse(content={})
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        logger.debug("Loaded state from %s", STATE_FILE)
        return JSONResponse(content=data)
    except Exception as e:
        logger.error("Failed to read state file: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to read state: {e}")


@app.put("/state", status_code=200)
async def put_state(request: Request) -> JSONResponse:
    """Persist the full app state to disk."""
    try:
        body = await request.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {e}")
    try:
        STATE_FILE.write_text(
            json.dumps(body, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        logger.debug("Saved state to %s", STATE_FILE)
        return JSONResponse(content={"ok": True})
    except Exception as e:
        logger.error("Failed to write state file: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to save state: {e}")
