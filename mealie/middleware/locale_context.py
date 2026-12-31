from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from mealie.lang.providers import get_locale_config, get_locale_provider, set_locale_context


class LocaleContextMiddleware:
    """
    Inject translator and locale config into context var.
    This allows any part of the app to call get_locale_context, as long as it's within an HTTP request context.
    """

    # KH: a plain ASGI class; Starlette's BaseHTTPMiddleware raised "No response returned." for every request whose
    # browser had left before its answer started
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """KH: sets the language of an HTTP request and passes everything on."""
        if scope["type"] == "http":
            accept_language = Headers(scope=scope).get("accept-language")
            set_locale_context(get_locale_provider(accept_language), get_locale_config(accept_language))
        await self.app(scope, receive, send)
