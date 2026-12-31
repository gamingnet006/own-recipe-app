"""KH: tests for Mealie's locale middleware as a plain ASGI class: a browser that leaves before its answer has started
is no error, and every request still carries its language."""

import asyncio

from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from mealie.lang.providers import get_all_translations, get_locale_context
from mealie.middleware.locale_context import LocaleContextMiddleware


def request(app: ASGIApp) -> list[Message]:
    """What APP answers behind the middleware to a German request whose browser is already gone."""
    sent: list[Message] = []

    async def receive() -> Message:
        return {"type": "http.disconnect"}

    async def send(message: Message) -> None:
        sent.append(message)

    scope = {"type": "http", "method": "GET", "path": "/", "headers": [(b"accept-language", b"de-DE")]}
    asyncio.run(LocaleContextMiddleware(app)(scope, receive, send))
    return sent


def test_a_browser_that_leaves_before_the_answer_starts_is_no_error():
    async def file(scope: Scope, receive: Receive, send: Send) -> None:
        """Stops without a word once the browser is gone, as Starlette's file answers do."""
        assert (await receive())["type"] == "http.disconnect"

    assert request(file) == []


def test_a_request_carries_its_language():
    found = []

    async def route(scope: Scope, receive: Receive, send: Send) -> None:
        found.append(get_locale_context())
        await PlainTextResponse("ok")(scope, receive, send)

    assert request(route)[0]["status"] == 200
    translator, config = found[0]
    assert config.key == "de-DE"
    assert translator.t("generic.server-error") == get_all_translations("generic.server-error")["de-DE"]
