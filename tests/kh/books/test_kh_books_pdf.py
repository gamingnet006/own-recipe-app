"""KH: the PDF from the server (D100): the chosen page size on every device, the book's own pictures and recipe photos
read from the data folder, and nothing else fetched, not even a picture of a cookbook the user may not see."""

import io
from uuid import uuid4

from fastapi.testclient import TestClient
from pypdf import PdfReader

from mealie.kh.books.pdf import local_image
from mealie.kh.books.schemas import PDF_HTML_MAX
from mealie.kh.books.service import image_path
from mealie.schema.recipe.recipe import RecipeOut
from tests.kh.books.test_kh_books_design import image_url, put_image
from tests.kh.books.test_kh_books_routes import KH, new_cookbook
from tests.utils.fixture_schemas import TestUser

PDF_URL = f"{KH}/print/pdf"
MM_TO_PT = 72 / 25.4


def document(body: str, width_mm: int = 148, height_mm: int = 210) -> str:
    page = f"@page {{ size: {width_mm}mm {height_mm}mm; margin: 12mm }}"
    return f"<!doctype html><html><head><style>{page}</style></head><body>{body}</body></html>"


def test_recipe_photos_and_visible_book_pictures_only():
    recipe_id, cookbook_id = uuid4(), uuid4()
    photo = f"https://anywhere.example/api/media/recipes/{recipe_id}/images/original.webp?rnd=1"
    assert local_image(photo, lambda _: False) == RecipeOut.directory_from_id(recipe_id) / "images" / "original.webp"
    assert local_image(f"/api/media/recipes/{recipe_id}/images/secret.webp", lambda _: True) is None
    assert local_image(f"/api/media/recipes/{recipe_id}/images/../../x.webp", lambda _: True) is None
    book = f"/api/kh/cookbooks/{cookbook_id}/print/images/cover?v=3"
    assert local_image(book, lambda _: True) == image_path(cookbook_id, "cover")
    assert local_image(book, lambda _: False) is None
    assert local_image(f"/api/kh/cookbooks/{cookbook_id}/print/images/other", lambda _: True) is None
    assert local_image("file:///etc/passwd", lambda _: True) is None
    assert local_image("http://169.254.169.254/latest/meta-data", lambda _: True) is None


def test_the_pdf_has_the_chosen_page_size_and_the_book_picture(api_client: TestClient, unique_user: TestUser):
    cookbook = new_cookbook(api_client, unique_user)
    assert put_image(api_client, unique_user, cookbook, "cover").status_code == 204
    pages = (
        f'<section><h1>Unser Kochbuch</h1><img src="{image_url(cookbook, "cover")}?v=1" style="width: 40mm"></section>'
        '<section style="break-before: page"><p>Zweite Seite</p><img src="http://169.254.169.254/x.png"></section>'
    )
    response = api_client.post(PDF_URL, json={"html": document(pages)}, headers=unique_user.token)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    reader = PdfReader(io.BytesIO(response.content))
    assert len(reader.pages) == 2
    box = reader.pages[0].mediabox
    assert (round(float(box.width) / MM_TO_PT), round(float(box.height) / MM_TO_PT)) == (148, 210)
    assert "Unser Kochbuch" in reader.pages[0].extract_text()
    # WeasyPrint shares one resource list between the pages: one picture in it, so the foreign address was not fetched
    assert len(reader.pages[0].images) == 1


def test_a_picture_of_another_groups_cookbook_is_left_out(
    api_client: TestClient, unique_user: TestUser, g2_user: TestUser
):
    cookbook = new_cookbook(api_client, g2_user)
    assert put_image(api_client, g2_user, cookbook, "cover").status_code == 204
    pages = f'<p>Fremd</p><img src="{image_url(cookbook, "cover")}">'
    response = api_client.post(PDF_URL, json={"html": document(pages)}, headers=unique_user.token)
    assert response.status_code == 200, response.text
    assert len(PdfReader(io.BytesIO(response.content)).pages[0].images) == 0


def test_only_signed_in_and_not_too_large(api_client: TestClient, unique_user: TestUser):
    assert api_client.post(PDF_URL, json={"html": document("<p>x</p>")}).status_code == 401
    too_large = {"html": "x" * (PDF_HTML_MAX + 1)}
    assert api_client.post(PDF_URL, json=too_large, headers=unique_user.token).status_code == 422
