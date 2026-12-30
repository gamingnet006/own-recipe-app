"""KH: keeps the orjson release with known security holes out, for example when the next Mealie merge lists it again."""

from importlib import metadata

import orjson
import pytest


def test_only_the_patched_orjson_is_installed():
    """`import orjson` gives the patched fork and the original is gone; drop this once orjson itself ships the fixes."""
    assert orjson.__name__ == "meteorjson"
    with pytest.raises(metadata.PackageNotFoundError):
        metadata.version("orjson")
