"""KH: the guard at the web entrance (D101): security headers on every answer and a brake per sender address against
bots and password guessing, so nobody can send endless requests. Behind the Cloudflare tunnel the sender address
is Cloudflare's CF-Connecting-IP."""

import json
import time

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from mealie.kh.i18n.locale import DEFAULT_LOCALE, accept_language_locale
from mealie.kh.i18n.messages import say

# Sent with every answer unless the route set its own: no MIME guessing, no address leaks to other sites, no
# embedding in foreign pages, no browser features Kochheft never uses, no search engines (a private family app)
HEADERS: list[tuple[bytes, bytes]] = [
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"same-origin"),
    (b"x-frame-options", b"SAMEORIGIN"),
    (b"content-security-policy", b"frame-ancestors 'self'"),
    (b"permissions-policy", b"geolocation=(), payment=(), usb=(), browsing-topics=()"),
    (b"x-robots-tag", b"noindex, nofollow"),
]
HSTS = (b"strict-transport-security", b"max-age=31536000")  # only on HTTPS, else a LAN install could lock itself out
# Where a guess costs a password or sends mail: these get the tight brake on top of the general one
LOGIN_PATHS = frozenset({"/api/auth/token", "/api/users/forgot-password", "/api/users/reset-password"})
# The app's scripts and styles count on their own: a device loads about 600 of them at once to work offline (D94), so
# a few phones behind one address would use up everybody's share. Three times the general limit serves six a minute
APP_FILES = "/_nuxt/"
APP_FILES_FACTOR = 3


class MinuteWindow:
    """Counts requests per address in the current minute; every minute starts from zero, so memory stays small."""

    def __init__(self, limit: int) -> None:
        self.limit = limit  # 0 switches the brake off
        self.minute = -1
        self.counts: dict[str, int] = {}

    def allow(self, address: str, now: float) -> bool:
        """Count one request from ADDRESS; False once it has used up this minute's share."""
        minute = int(now // 60)
        if minute != self.minute:
            self.minute, self.counts = minute, {}
        self.counts[address] = self.counts.get(address, 0) + 1
        return self.limit <= 0 or self.counts[address] <= self.limit


def sender(scope: Scope, headers: dict[bytes, bytes]) -> str:
    """The sender address: Cloudflare's CF-Connecting-IP when present, else the direct peer."""
    # ponytail: trusts the header from anybody, so somebody in the home network (KH_BIND) could dodge the brake with it;
    # Mealie still locks an account after five wrong passwords. If that is not enough, trust only the tunnel's address
    forwarded = headers.get(b"cf-connecting-ip")
    if forwarded:
        return forwarded.decode("latin-1").strip()
    client = scope.get("client")
    return client[0] if client else "unknown"


class KhGuardMiddleware:
    """Answers 429 when an address sends too many requests and adds the security headers to every HTTP answer."""

    # ponytail: counts per process; with several workers each one brakes on its own (Kochheft runs one)
    def __init__(self, app: ASGIApp, every_minute: int, login_minute: int) -> None:
        self.app = app
        self.every = MinuteWindow(every_minute)
        self.app_files = MinuteWindow(every_minute * APP_FILES_FACTOR)
        self.login = MinuteWindow(login_minute)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Brake first, then pass the request on with the headers added to its answer."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope["headers"])
        address, now = sender(scope, headers), time.time()
        general = self.app_files if scope["path"].startswith(APP_FILES) else self.every
        if not general.allow(address, now) or (scope["path"] in LOGIN_PATHS and not self.login.allow(address, now)):
            await too_many(send, headers, now)
            return
        https = scope.get("scheme") == "https" or headers.get(b"x-forwarded-proto") == b"https"
        extra = HEADERS + [HSTS] if https else HEADERS

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                present = {name.lower() for name, _ in message.get("headers", [])}
                message["headers"] = [*message.get("headers", []), *(h for h in extra if h[0] not in present)]
            await send(message)

        await self.app(scope, receive, send_with_headers)


async def too_many(send: Send, headers: dict[bytes, bytes], now: float) -> None:
    """The 429 answer in the sender's language, with the seconds until the next minute; `message` for shortcuts."""
    locale = accept_language_locale(headers.get(b"accept-language", b"").decode("latin-1")) or DEFAULT_LOCALE
    text = say("too_many_requests", locale)
    body = json.dumps({"detail": text, "message": text}).encode()
    retry = str(60 - int(now % 60)).encode()
    response_headers = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(body)).encode()),
        (b"retry-after", retry),
        *HEADERS,
    ]
    await send({"type": "http.response.start", "status": 429, "headers": response_headers})
    await send({"type": "http.response.body", "body": body})
