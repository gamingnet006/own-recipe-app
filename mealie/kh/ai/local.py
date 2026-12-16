"""KH: a local AI (D107): whether a provider's address stays in the home network, for the review page's "who read it",
and the models a local AI offers, for setting one up without guessing the model's name."""

import asyncio
import ipaddress
from urllib.parse import urlsplit

from openai import AsyncOpenAI

from mealie.core.root_logger import get_logger
from mealie.pkgs.safehttp.transport import is_blocked_ip

logger = get_logger()

MAX_MODELS = 200  # more than any local AI holds; caps what a wrong address could send back
MAX_MODEL_NAME = 200
MODELS_TIMEOUT = 10  # seconds; a local AI answers its model list at once even while it is busy
LOCAL_KEY = "local"  # Mealie needs a key, Ollama and LM Studio do not check it; not a secret


class LocalAiUnreachable(Exception):
    """No model list came back from the address: nothing answers there, or it is not an OpenAI-like AI."""


async def resolve(host: str) -> list[str]:
    """The addresses HOST stands for, looked up without blocking the event loop."""
    found = await asyncio.get_running_loop().getaddrinfo(host, None)
    return [str(entry[4][0]) for entry in found]


async def stays_home(base_urls: list[str | None]) -> bool | None:
    """Whether every one of the addresses is in the home network (private, loopback, link-local, CGNAT such as
    Tailscale), the same check Mealie uses to keep its page fetcher off them. No address means OpenAI itself.
    None when there is nothing to judge or a name cannot be looked up now."""
    if not base_urls:
        return None
    for base_url in base_urls:
        host = urlsplit(base_url).hostname if base_url else None
        if not host:
            return False
        try:
            addresses = await resolve(host)
        except OSError:
            return None
        if not addresses or not all(is_blocked_ip(ipaddress.ip_address(a.split("%")[0])) for a in addresses):
            return False
    return True


def client(base_url: str) -> AsyncOpenAI:
    """An OpenAI client for the address, without the package's own retries."""
    return AsyncOpenAI(base_url=base_url, api_key=LOCAL_KEY, timeout=MODELS_TIMEOUT, max_retries=0)


async def list_models(base_url: str) -> list[str]:
    """The names of the models the AI at BASE_URL offers, sorted, at most MAX_MODELS. Any failure becomes
    LocalAiUnreachable; only its class is logged, never what the other side wrote."""
    try:
        page = await client(base_url).models.list()
        names = {model.id[:MAX_MODEL_NAME] for model in page.data if model.id}
    except Exception as error:
        logger.info(f"KH: local AI model list failed: {type(error).__name__}")
        raise LocalAiUnreachable() from None
    return sorted(names)[:MAX_MODELS]
