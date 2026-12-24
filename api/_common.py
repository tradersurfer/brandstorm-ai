"""Shared bits for the Vercel serverless functions (api/check.py, api/storm.py).

Searches arrive as POST bodies, not URL query strings, so a typed name
never lands in an access-log URL. Nothing is stored: each request runs
the checks and returns the result. That is the "nobody snipes your
search" rule — BrandStorm keeps no record of what anyone looked up.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

MAX_BODY = 8_000


def read_json(handler) -> dict:
    length = int(handler.headers.get("Content-Length") or 0)
    if length > MAX_BODY:
        raise ValueError("request too large")
    raw = handler.rfile.read(length) if length else b"{}"
    data = json.loads(raw or b"{}")
    if not isinstance(data, dict):
        raise ValueError("body must be a JSON object")
    return data


def send_json(handler, payload, status: int = 200, headers: dict | None = None) -> None:
    body = json.dumps(payload).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Cache-Control", "no-store")
    for k, v in (headers or {}).items():
        handler.send_header(k, v)
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def as_list(value, limit: int = 10) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [v for v in value.replace(";", ",").split(",")]
    out = []
    for v in value:
        v = str(v).strip()
        if v and v not in out:
            out.append(v)
    return out[:limit]


# Per-instance rate limit. Each warm serverless instance keeps its own
# counts, so this is a floor, not a guarantee: it stops one visitor from
# firing dozens of checks a minute through a single instance. A Vercel
# firewall rule on /api/* is the stronger layer when the plan allows it.
RATE_LIMIT = 10          # requests
RATE_WINDOW = 60.0       # seconds
_hits: dict[str, list[float]] = {}
_lock = threading.Lock()


def client_ip(handler) -> str:
    fwd = handler.headers.get("x-forwarded-for") or handler.headers.get("x-real-ip") or ""
    return fwd.split(",")[0].strip() or "unknown"


def rate_limited(handler, limit: int = RATE_LIMIT, window: float = RATE_WINDOW) -> bool:
    """True when this IP has used up its requests for the window.
    Only counts are kept in memory (never names), and they expire."""
    ip = client_ip(handler)
    now = time.monotonic()
    with _lock:
        recent = [t for t in _hits.get(ip, []) if now - t < window]
        if len(recent) >= limit:
            _hits[ip] = recent
            return True
        recent.append(now)
        _hits[ip] = recent
        if len(_hits) > 5000:  # keep memory bounded
            for key in list(_hits)[:2500]:
                _hits.pop(key, None)
    return False
