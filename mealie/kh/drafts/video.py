"""KH: video links (P7.2, D5): sites whose links are never fetched, because Kochheft does not download videos or
collect from social media (RECHT.md point 2). The frontend keeps the same list in
kh/app/composables/use-kh-drafts.ts."""

import re
from urllib.parse import urlparse, urlsplit, urlunsplit

from mealie.kh.drafts.share import WEB_ADDRESS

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


# "Rezept"/"recipe" in the singular right before a link labels the recipe page (D112); the plural ("Schnelle Rezepte
# hier") mostly labels shops and channels
RECIPE_LABEL = re.compile(r"\b(rezept|recipe)\b", re.IGNORECASE)
LABEL_CHARS = 80  # how far before a link its label may start


def recipe_link(text: str) -> str | None:
    """The link in a post's TEXT that most likely leads to its recipe (D112): the first one labelled "Rezept" or
    "recipe", else the only one off the helper's platforms. Never a platform link: nothing loops through the helper."""
    labelled: list[str] = []
    others: list[str] = []
    start = 0
    for found in WEB_ADDRESS.finditer(text):
        link, label = found.group(), text[start : found.start()][-LABEL_CHARS:]
        start = found.end()
        if is_helper_link(link):
            continue
        (labelled if RECIPE_LABEL.search(label) else others).append(link)
    if labelled:
        return labelled[0]
    unique = list(dict.fromkeys(others))
    return unique[0] if len(unique) == 1 else None


# Query parameters that only say where a link was shared from; every other site keeps the rest of its query
TRACKING_PARAMS = re.compile(
    r"utm_.*|fbclid|gclid|igsh|igshid|si|share_id|is_from_webapp|sender_device|web_id|_r|_t|mc_cid|mc_eid"
)
# On helper hosts the query is dropped but for the parameters that name the post: YouTube's watch links and Facebook's
# watch, story, permalink and photo links would otherwise lose it
POST_PARAMS = {"youtube.com": ("v",), "facebook.com": ("v", "story_fbid", "fbid", "id")}


def clean_link(url: str) -> str:
    """URL without what only tracks the share, so the recipe's source stays short and the same post is the same
    link. Video and Pinterest links keep only the parameters that name the post; other links lose just the known
    tracking parameters. A link pasted with words around it is cut to the link; anything else is returned as is."""
    found = re.search(r"https?://\S+", url)
    if not found:
        return url
    link = found.group()
    try:
        parts = urlsplit(link)
    except ValueError:  # e.g. a broken IPv6 address
        return link
    pairs = [pair for pair in parts.query.split("&") if pair]
    if is_helper_link(link):
        keep = next((names for host, names in POST_PARAMS.items() if _host_in(link, (host,))), ())
        return urlunsplit(parts._replace(query="&".join(p for p in pairs if p.split("=")[0] in keep), fragment=""))
    return urlunsplit(
        parts._replace(query="&".join(p for p in pairs if not TRACKING_PARAMS.fullmatch(p.split("=")[0])))
    )
