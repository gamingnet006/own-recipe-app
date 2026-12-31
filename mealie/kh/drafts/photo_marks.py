"""KH: the mark Apple's Notes leaves in a shared text where a photo was. When the photo itself does not come along, the
text would show an empty box there; so the mark goes, and the draft says that a photo is missing."""

PHOTO_MARK = "\ufffc"  # Unicode's "object replacement character"


def without_photo_marks(text: str) -> tuple[str, bool]:
    """TEXT without the marks, and whether it had any. A line that held nothing else goes with them."""
    kept = [line for line in text.split("\n") if PHOTO_MARK not in line or line.replace(PHOTO_MARK, "").strip()]
    return "\n".join(kept).replace(PHOTO_MARK, ""), PHOTO_MARK in text
