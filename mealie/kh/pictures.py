"""KH: the pictures inside the text of a step (D120): photos, the way Mealie stores them, and Kochheft's own drawings,
which lie with the app's files (frontend/kh/public/kh-steps)."""

import re

_PICTURE = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])|<img\b[^>]*>", re.IGNORECASE)
_DRAWING = re.compile(r'<img src="/kh-steps/[a-z-]+\.svg"[^>]*>')


def without_pictures(text: str) -> str:
    """TEXT in the same length with its pictures blanked out, for whatever looks for words in a step: the name and the
    tip of a drawing and the file name of a photo are none of them."""
    return _PICTURE.sub(lambda picture: " " * len(picture.group()), text)


def without_photos(text: str) -> str:
    """TEXT with its photos cut out; Kochheft's own drawings stay, as they show nobody."""
    return _PICTURE.sub(lambda picture: picture.group() if _DRAWING.fullmatch(picture.group()) else "", text)
