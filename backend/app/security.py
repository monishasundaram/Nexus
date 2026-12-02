"""Request-level protections. Plain ASGI middleware, so they behave the same under uvicorn and in tests.

NEXUS has no user accounts (documented limitation): these protections reduce accidents and abuse on a local or
controlled network; they are not a replacement for authentication if the app is ever exposed to the internet.
"""
import json
import re
import time
from collections import defaultdict, deque

from . import config

SECURITY_HEADERS = {
    b"x-content-type-options": b"nosniff",
    b"x-frame-options": b"DENY",
    b"referrer-policy": b"no-referrer",
    b"permissions-policy": b"camera=(), microphone=(), geolocation=()",
}

# Endpoints that run the engine many times or build files: these are rate limited.
HEAVY = re.compile(r"^/api/(scenarios/\d+/(simulate|sensitivity|monte-carlo)|simulations/\d+/(reports|explain)|comparisons)$")


async def _send_json(send, status: int, detail: str, extra: list[tuple[bytes, bytes]] | None = None) -> None:
    body = json.dumps({"detail": detail}).encode()
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()), *(extra or [])]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})


class SecurityHeadersMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def wrapped(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                present = {k.lower() for k, _ in headers}
                for k, v in SECURITY_HEADERS.items():
                    if k not in present:
                        headers.append((k, v))
                if scope["path"].startswith("/api") and b"cache-control" not in present:
                    headers.append((b"cache-control", b"no-store"))
                message = {**message, "headers": headers}
            await send(message)
        await self.app(scope, receive, wrapped)


class HostCheckMiddleware:
    """Refuse requests whose Host header is not on the allow list (protects a login-free local app from DNS rebinding)."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            host = dict(scope["headers"]).get(b"host", b"").decode("latin-1").rsplit(":", 1)[0].lower()
            if host not in {h.lower() for h in config.ALLOWED_HOSTS}:
                return await _send_json(send, 400, "Invalid host header.")
        await self.app(scope, receive, send)


class BodyLimitMiddleware:
    """Refuse oversized request bodies before any route runs.

    A declared Content-Length is checked straight away. A body with no declared length (chunked) is buffered up to the
    limit first, so an oversized one is refused with no side effects and a normal one is replayed to the app unchanged.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        limit = config.MAX_BODY_BYTES
        too_large = f"The request is larger than the limit of {limit} bytes."
        headers = dict(scope["headers"])
        declared = headers.get(b"content-length")
        if declared is not None:
            if not declared.isdigit() or int(declared) > limit:
                return await _send_json(send, 413, too_large)
            return await self.app(scope, receive, send)
        if scope["method"] not in ("POST", "PUT", "PATCH"):
            return await self.app(scope, receive, send)
        chunks, total = [], 0
        while True:
            message = await receive()
            if message["type"] != "http.request":
                return  # the client went away
            total += len(message.get("body", b""))
            if total > limit:
                return await _send_json(send, 413, too_large)
            chunks.append(message)
            if not message.get("more_body", False):
                break

        async def replay():
            return chunks.pop(0) if chunks else await receive()
        await self.app(scope, replay, send)


class RateLimiter:
    """Sliding one-minute window per client address, kept in memory (a restart clears it)."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.hits: dict[str, deque] = defaultdict(deque)

    def reset(self) -> None:
        self.hits.clear()

    def check(self, key: str, limit: int, window: float = 60.0) -> float | None:
        """None if allowed, otherwise the seconds to wait."""
        now, q = self.clock(), self.hits[key]
        while q and now - q[0] >= window:
            q.popleft()
        if len(q) >= limit:
            return max(1.0, window - (now - q[0]))
        q.append(now)
        return None


limiter = RateLimiter()


class RateLimitMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "POST" and HEAVY.match(scope["path"]):
            client = (scope.get("client") or ("unknown", 0))[0]
            wait = limiter.check(client, config.HEAVY_LIMIT_PER_MINUTE)
            if wait is not None:
                return await _send_json(send, 429, "Too many heavy requests. Wait a moment and try again.",
                                        [(b"retry-after", str(int(wait + 0.999)).encode())])
        await self.app(scope, receive, send)
