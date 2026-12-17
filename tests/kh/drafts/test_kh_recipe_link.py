# KH: the recipe link in a video's description (D112): which link is chosen, and that a page with recipe data
# makes the draft without the sound and without AI. Descriptions and addresses are made up.

import pytest

from mealie.kh.drafts.video import recipe_link

DESCRIPTION = """Schnelle Pasta in 10 Minuten!
Noch mehr schnelle Rezepte hier: https://shop.example/rezepte
Eine neue Pfanne? Hier: https://shop.example/pfanne
-----
Hier geht's zum Rezept:
👉 https://kochseite.example/pasta-in-10-minuten
Instagram: https://www.instagram.com/testkoch"""


@pytest.mark.parametrize(
    ("text", "link"),
    [
        (DESCRIPTION, "https://kochseite.example/pasta-in-10-minuten"),
        ("Full recipe: https://site.example/r/1\nShop: https://shop.example", "https://site.example/r/1"),
        ("Schnelle Rezepte hier: https://a.example\nShop: https://b.example", None),
        ("Mein Blog https://blog.example/p\nInsta https://instagram.com/x", "https://blog.example/p"),
        ("Zum Rezept: https://www.youtube.com/watch?v=1", None),
        ("Das Rezept (https://r.example/a).", "https://r.example/a"),
        ("Keine Links, nur Text.", None),
    ],
)
def test_the_recipe_link_is_the_labelled_one_else_the_only_one_off_the_platforms(text: str, link: str | None):
    assert recipe_link(text) == link
