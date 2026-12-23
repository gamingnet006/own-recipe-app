"""KH: shared links are cleaned of tracking before they are stored as a draft's source (and so as the recipe's)."""

import pytest
from fastapi.testclient import TestClient

from mealie.kh.drafts.video import clean_link
from tests.kh.drafts.helpers import get_draft, post_draft
from tests.utils.fixture_schemas import TestUser


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        # YouTube keeps only the video
        ("https://www.youtube.com/watch?v=abc&t=42s&si=xyz", "https://www.youtube.com/watch?v=abc"),
        ("https://youtu.be/abc?si=xyz&t=3", "https://youtu.be/abc"),
        ("https://www.youtube.com/shorts/abc?feature=share", "https://www.youtube.com/shorts/abc"),
        # the other video sites and Pinterest lose the whole query and fragment
        ("https://www.tiktok.com/@oma/video/1?is_from_webapp=1&sender_device=pc#x", "https://www.tiktok.com/@oma/video/1"),
        ("https://vm.tiktok.com/ZM123/?_r=1&_t=abc", "https://vm.tiktok.com/ZM123/"),
        ("https://www.instagram.com/reel/abc/?igsh=MTIz&utm_source=ig_web", "https://www.instagram.com/reel/abc/"),
        ("https://www.facebook.com/reel/1?mibextid=a&fbclid=b", "https://www.facebook.com/reel/1"),
        ("https://www.facebook.com/watch/?v=123&fbclid=b", "https://www.facebook.com/watch/?v=123"),
        ("https://fb.watch/abc/?mibextid=a", "https://fb.watch/abc/"),
        ("https://m.facebook.com/story.php?story_fbid=pfbid0a&id=100&mibextid=a", "https://m.facebook.com/story.php?story_fbid=pfbid0a&id=100"),
        ("https://www.facebook.com/permalink.php?story_fbid=1&id=2&rdid=x", "https://www.facebook.com/permalink.php?story_fbid=1&id=2"),
        ("https://www.facebook.com/photo/?fbid=5&set=a.1", "https://www.facebook.com/photo/?fbid=5"),
        ("https://www.youtube.com/watch?v=abc&id=9", "https://www.youtube.com/watch?v=abc"),  # each site its own names
        ("https://de.pinterest.com/pin/1/?utm_campaign=x&sender=2", "https://de.pinterest.com/pin/1/"),
        ("https://pin.it/abc?share_id=1", "https://pin.it/abc"),
        # other sites lose only known tracking parameters
        ("https://www.chefkoch.de/rezepte/1/kuchen.html?utm_source=wa&utm_medium=s", "https://www.chefkoch.de/rezepte/1/kuchen.html"),
        ("https://example.org/r?id=7&fbclid=a&gclid=b&mc_cid=c&mc_eid=d&page=2", "https://example.org/r?id=7&page=2"),
        ("https://example.org/r?si=1&igshid=2&web_id=3&print=1#zutaten", "https://example.org/r?print=1#zutaten"),
        ("https://example.org/r?silent=1&utm=2", "https://example.org/r?silent=1&utm=2"),  # only whole names count
        # words around a link, and things that are no link
        ("Schau mal https://vm.tiktok.com/ZM123/?_r=1 #lecker", "https://vm.tiktok.com/ZM123/"),
        ("kein link", "kein link"),
    ],
)  # fmt: skip
def test_clean_link_keeps_what_identifies_the_post(url: str, expected: str):
    assert clean_link(url) == expected


def test_a_draft_stores_the_clean_link_as_its_source(api_client: TestClient, unique_user: TestUser, fake_ai, fake_page):
    fake_ai("recipe.json")
    fake_page(None)
    response = post_draft(
        api_client, unique_user, data={"url": "https://example.org/kuchen?id=3&utm_source=wa&fbclid=x"}
    )
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()
    assert draft["sourceUrl"] == "https://example.org/kuchen?id=3"
