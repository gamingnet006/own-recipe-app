"""KH: the guard at the web entrance (D101): security headers on every answer, HSTS only on HTTPS, and the brake per
sender address (general, for the app's files and at login), counted per Cloudflare address and reset every minute."""

from fastapi.testclient import TestClient
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route

from mealie.kh.guard import HEADERS, KhGuardMiddleware, MinuteWindow


def guarded(every: int, login: int) -> TestClient:
    """A tiny app behind the guard with the given limits."""
    app = Starlette(
        routes=[
            Route("/", lambda _: PlainTextResponse("ok")),
            Route("/api/auth/token", lambda _: PlainTextResponse("token"), methods=["POST"]),
            Route("/_nuxt/app.js", lambda _: PlainTextResponse("script")),
            Route("/own", lambda _: PlainTextResponse("own", headers={"Referrer-Policy": "no-referrer"})),
        ]
    )
    app.add_middleware(KhGuardMiddleware, every_minute=every, login_minute=login)
    return TestClient(app)


def test_every_answer_gets_the_headers_and_hsts_only_on_https():
    client = guarded(0, 0)
    plain = client.get("/")
    for name, value in HEADERS:
        assert plain.headers[name.decode()] == value.decode()
    assert "strict-transport-security" not in plain.headers
    via_tunnel = client.get("/", headers={"X-Forwarded-Proto": "https"})
    assert via_tunnel.headers["strict-transport-security"] == "max-age=31536000"
    own = client.get("/own")
    assert own.headers.get_list("referrer-policy") == ["no-referrer"]  # a route's own header wins


def test_login_brake_per_cloudflare_address_in_both_languages():
    client = guarded(0, 2)
    anna = {"CF-Connecting-IP": "203.0.113.7", "Accept-Language": "en-US"}
    assert [client.post("/api/auth/token", headers=anna).status_code for _ in range(2)] == [200, 200]
    blocked = client.post("/api/auth/token", headers=anna)
    assert blocked.status_code == 429
    assert blocked.json()["message"].startswith("Too many requests")
    assert 1 <= int(blocked.headers["retry-after"]) <= 60
    assert blocked.headers["x-content-type-options"] == "nosniff"
    german = client.post("/api/auth/token", headers={"CF-Connecting-IP": "203.0.113.7"})
    assert german.json()["detail"].startswith("Zu viele Anfragen")
    assert client.post("/api/auth/token", headers={"CF-Connecting-IP": "198.51.100.1"}).status_code == 200
    assert client.get("/", headers=anna).status_code == 200  # other pages only count towards the general brake


def test_general_brake_and_off_switch():
    client = guarded(3, 0)
    assert [client.get("/").status_code for _ in range(4)] == [200, 200, 200, 429]
    assert all(guarded(0, 0).get("/").status_code == 200 for _ in range(50))


def test_the_apps_own_files_have_a_share_of_their_own():
    client = guarded(2, 0)
    assert [client.get("/_nuxt/app.js").status_code for _ in range(7)] == [200] * 6 + [429]
    assert [client.get("/").status_code for _ in range(3)] == [200, 200, 429]  # a device loading them locks nobody out


def test_the_window_starts_fresh_every_minute():
    window = MinuteWindow(1)
    assert window.allow("a", 60.0) and not window.allow("a", 119.9)
    assert window.allow("a", 120.0)
    assert window.counts == {"a": 1}  # old minutes are forgotten, memory stays small
