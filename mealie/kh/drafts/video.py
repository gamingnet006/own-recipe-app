"""KH: video links (P7.2, D5): sites whose links are never fetched, because Kochheft does not download videos or
collect from social media (RECHT.md point 2). The frontend keeps the same list in
kh/app/composables/use-kh-drafts.ts."""

import re
from urllib.parse import urlparse

VIDEO_HOSTS = ("instagram.com", "tiktok.com", "youtube.com", "youtu.be", "facebook.com", "fb.watch")


# Links the optional video helper (D103) reads too; they are fetched as normal pages when it is off.
PINTEREST_HOSTS = (
    "pinterest.com",
    "pin.it",
    "pinterest.de",
    "pinterest.at",
    "pinterest.ch",
    "pinterest.co.uk",
    "pinterest.fr",
    "pinterest.it",
    "pinterest.es",
    "pinterest.nl",
    "pinterest.ca",
    "pinterest.com.au",
)


def _host_in(url: str, hosts: tuple[str, ...]) -> bool:
    """Whether URL points at one of HOSTS or a subdomain of it (www.youtube.com, vm.tiktok.com). A link pasted with
    words around it counts by the link in it; a broken address is in no list."""
    if found := re.search(r"https?://\S+", url):
        url = found.group()
    try:
        host = (urlparse(url if "//" in url else f"//{url}").hostname or "").lower()
    except ValueError:  # e.g. a broken IPv6 address
        return False
    return any(host == name or host.endswith(f".{name}") for name in hosts)


def is_video_link(url: str) -> bool:
    """Whether URL points at a video site (VIDEO_HOSTS), which is never fetched."""
    return _host_in(url, VIDEO_HOSTS)


def is_helper_link(url: str) -> bool:
    """Whether the video helper can read URL: a video site or Pinterest."""
    return _host_in(url, VIDEO_HOSTS + PINTEREST_HOSTS)
