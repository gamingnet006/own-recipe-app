"""KH: the book designer's settings and pictures (D99): format, chapters, per-recipe layout, cover and back, the own
pictures for cover, back and chapters (only the cookbook's household changes them), and what deleting removes."""

from fastapi.testclient import TestClient

from mealie.kh.books.service import book_dir
from tests.kh.books.test_kh_books_routes import new_cookbook, new_recipe, print_url, set_flag
from tests.kh.drafts.helpers import png
from tests.utils import api_routes
from tests.utils.fixture_schemas import TestUser


def image_url(cookbook_id: str, name: str) -> str:
    return f"{print_url(cookbook_id)}/images/{name}"


def put_image(api_client: TestClient, user: TestUser, cookbook_id: str, name: str, data: bytes | None = None):
    files = {"file": ("bild.png", data if data is not None else png(60, 40), "image/png")}
    return api_client.put(image_url(cookbook_id, name), files=files, headers=user.token)


def test_the_design_round_trips(api_client: TestClient, unique_user: TestUser):
    cookbook = new_cookbook(api_client, unique_user)
    slug = new_recipe(api_client, unique_user)
    design = {
        "format": "custom",
        "widthMm": 150,
        "heightMm": 200,
        "landscape": True,
        "layout": "spread",
        "foreword": "Liebe Familie,\nviel Spaß beim Kochen.",
        "cover": "own",
        "backText": "Aus unserer Küche.",
        "backImage": True,
        "chapters": [{"id": "suppen", "name": "Suppen", "image": True, "recipes": [slug]}],
        "recipes": {slug: {"include": True, "photo": False, "servings": None, "layout": "text"}},
    }
    put = api_client.put(print_url(cookbook), json=design, headers=unique_user.token)
    assert put.status_code == 200, put.text
    body = api_client.get(print_url(cookbook), headers=unique_user.token).json()
    assert {key: body[key] for key in design} == {**design, "widthMm": 150.0, "heightMm": 200.0}


def test_invalid_designs_are_refused(api_client: TestClient, unique_user: TestUser):
    cookbook = new_cookbook(api_client, unique_user)
    chapter = {"id": "a", "name": "A", "image": False, "recipes": []}
    for body in (
        {"format": "a3"},
        {"widthMm": 50},
        {"heightMm": 500},
        {"layout": "collage"},
        {"foreword": "x" * 2001},
        {"backText": "x" * 601},
        {"chapters": [{**chapter, "id": "Mit Leerzeichen"}]},
        {"chapters": [{**chapter, "name": "x" * 81}]},
        {"chapters": [chapter, chapter]},  # one id twice
        {"recipes": {"a": {"layout": "collage"}}},
    ):
        assert api_client.put(print_url(cookbook), json=body, headers=unique_user.token).status_code == 422, body


def test_a_recipe_photo_as_cover_needs_the_own_photo_flag(api_client: TestClient, unique_user: TestUser):
    cookbook = new_cookbook(api_client, unique_user)
    slug = new_recipe(api_client, unique_user)
    stored = api_client.put(print_url(cookbook), json={"cover": slug}, headers=unique_user.token).json()
    assert stored["cover"] is None
    set_flag(api_client, unique_user, slug)
    stored = api_client.put(print_url(cookbook), json={"cover": slug}, headers=unique_user.token).json()
    assert stored["cover"] == slug


def test_own_pictures_are_stored_read_and_deleted(api_client: TestClient, unique_user: TestUser):
    cookbook = new_cookbook(api_client, unique_user)
    for name in ("cover", "back", "chapter-suppen"):
        assert put_image(api_client, unique_user, cookbook, name).status_code == 204
        got = api_client.get(image_url(cookbook, name), headers=unique_user.token)
        assert (got.status_code, got.headers["content-type"]) == (200, "image/webp")
    assert api_client.delete(image_url(cookbook, "back"), headers=unique_user.token).status_code == 204
    assert api_client.get(image_url(cookbook, "back"), headers=unique_user.token).status_code == 404


def test_odd_names_and_broken_pictures_are_refused(api_client: TestClient, unique_user: TestUser):
    cookbook = new_cookbook(api_client, unique_user)
    assert put_image(api_client, unique_user, cookbook, "..%2Fsecret").status_code in (404, 422)
    assert put_image(api_client, unique_user, cookbook, "foreword").status_code == 422
    assert put_image(api_client, unique_user, cookbook, "cover", b"no picture").status_code == 422


def test_only_the_own_household_changes_pictures(api_client: TestClient, unique_user: TestUser, h2_user: TestUser):
    cookbook = new_cookbook(api_client, unique_user)
    assert put_image(api_client, unique_user, cookbook, "cover").status_code == 204
    assert put_image(api_client, h2_user, cookbook, "cover").status_code == 403
    assert api_client.delete(image_url(cookbook, "cover"), headers=h2_user.token).status_code == 403
    assert api_client.get(image_url(cookbook, "cover"), headers=h2_user.token).status_code == 200


def test_deleting_the_cookbook_removes_its_pictures(api_client: TestClient, unique_user: TestUser):
    cookbook = new_cookbook(api_client, unique_user)
    put_image(api_client, unique_user, cookbook, "cover")
    assert book_dir(cookbook).exists()
    api_client.delete(f"{api_routes.households_cookbooks}/{cookbook}", headers=unique_user.token)
    assert not book_dir(cookbook).exists()
