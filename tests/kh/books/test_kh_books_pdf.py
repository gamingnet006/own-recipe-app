"""KH: the PDF from the server (D100): the chosen page size on every device, the book's own pictures and recipe photos
read from the data folder, and nothing else fetched, not even a picture of a cookbook the user may not see."""

import io
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from mealie.core.config import get_app_settings
from mealie.kh.books.pdf import _LocalImages, local_image, render_pdf
from mealie.kh.books.schemas import PDF_HTML_MAX
from mealie.kh.books.service import image_path, local_font
from mealie.kh.drafts.files import prepare_original
from mealie.schema.recipe.recipe import RecipeOut
from tests.kh.books.test_kh_books_design import image_url, put_image
from tests.kh.books.test_kh_books_routes import KH, new_cookbook
from tests.kh.drafts.helpers import png
from tests.utils.fixture_schemas import TestUser

PDF_URL = f"{KH}/print/pdf"
MM_TO_PT = 72 / 25.4


def document(body: str, width_mm: int = 148, height_mm: int = 210) -> str:
    page = f"@page {{ size: {width_mm}mm {height_mm}mm; margin: 12mm }}"
    return f"<!doctype html><html><head><style>{page}</style></head><body>{body}</body></html>"


def test_a_cut_off_photo_is_still_refused_after_the_first_pdf():
    """WeasyPrint's import makes Pillow take cut-off pictures in the whole app; the intake wants them refused."""
    with pytest.raises(ValueError, match="not_an_image"):
        prepare_original(png(400, 300)[:200], max_mb=10)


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


def test_the_pictures_of_the_steps():
    """A step's own photo lies with the recipe's files, a drawing (D120) in the app's folder; no other file is read."""
    assets = f"/api/media/recipes/{(recipe_id := uuid4())}/assets"
    folder = RecipeOut.directory_from_id(recipe_id) / "assets"
    photo = "teig-gehen_1a2b.jpg"
    assert local_image(f"http://kochheft.invalid{assets}/{photo}", lambda _: False) == folder / photo
    for other in ("rechnung.pdf", "seite.html", "bild.svg", "../images/original.webp", "..%2F..%2Fx.jpg", ".jpg"):
        assert local_image(f"{assets}/{other}", lambda _: True) is None, other
    static = Path(get_app_settings().STATIC_FILES)
    assert local_image("/kh-steps/fold-in.svg", lambda _: False) == static / "kh-steps" / "fold-in.svg"
    for other in ("/kh-steps/../index.html", "/kh-steps/x/../../y.svg", "/index.html", "/kh-steps/fold-in.png"):
        assert local_image(other, lambda _: True) is None, other


def test_the_pdf_draws_every_drawing_and_a_step_photo(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    public = Path(__file__).parents[3] / "frontend" / "kh" / "public"
    drawings = sorted((public / "kh-steps").glob("*.svg"))
    assert len(drawings) == 24
    monkeypatch.setattr(get_app_settings(), "STATIC_FILES", str(public))
    photo = RecipeOut.directory_from_id(recipe_id := uuid4()) / "assets" / "foto.png"
    photo.parent.mkdir(parents=True)
    photo.write_bytes(png(40, 30))
    sources = [f"/kh-steps/{drawing.name}" for drawing in drawings]
    sources.append(f"/api/media/recipes/{recipe_id}/assets/foto.png")
    images = "".join(f'<img src="{source}" style="width: 30mm">' for source in sources)
    pdf = render_pdf(document(images), lambda _: False)
    assert "Failed to load image" not in caplog.text
    assert len(PdfReader(io.BytesIO(pdf)).pages[0].images) == 1  # the photo; the drawings stay lines


def test_only_kochhefts_fonts():
    assert local_font("http://kochheft.invalid/api/kh/print/fonts/lora-700.woff2").name == "lora-700.woff2"
    assert local_font("/api/kh/print/fonts/lora-700.woff2").is_file()
    assert local_font("/api/kh/print/fonts/lora-500.woff2") is None
    assert local_font("/api/kh/print/fonts/../pdf.py") is None
    assert local_font("/api/kh/print/fonts/OFL-lora.txt") is None


def test_the_symbols_of_the_steps_are_drawn_and_no_other_data_is_read():
    """The symbols of the Thermomix settings (D119) come as drawings inside the print CSS."""
    images = _LocalImages(lambda _: True)
    symbol = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'/%3E"
    with closing(images.fetch(symbol)) as drawing:
        assert drawing.read().startswith(b"<svg")
    for other in ("data:image/png;base64,iVBORw0KGgo=", "data:text/html,<p>x</p>"):
        with pytest.raises(PermissionError):
            images.fetch(other)


def test_the_font_files_are_served(api_client: TestClient, unique_user: TestUser):
    response = api_client.get(f"{KH}/print/fonts/kalam-400.woff2", headers=unique_user.token)
    assert response.status_code == 200
    assert response.headers["content-type"] == "font/woff2"
    assert response.content[:4] == b"wOF2"
    assert api_client.get(f"{KH}/print/fonts/kalam-500.woff2", headers=unique_user.token).status_code == 404


def test_the_pdf_embeds_the_chosen_font(api_client: TestClient, unique_user: TestUser):
    face = '@font-face {{ font-family: "KH Lora"; font-weight: {0}; src: url("/api/kh/print/fonts/lora-{0}.woff2") }}'
    faces = face.format(400) + face.format(700)
    html = document(
        "<h1 style=\"font-family: 'KH Lora'\">Omas Kuchen</h1><p style=\"font-family: 'KH Lora'\">Grüße</p>"
    )
    html = html.replace("<style>", f"<style>{faces}")
    response = api_client.post(PDF_URL, json={"html": html}, headers=unique_user.token)
    assert response.status_code == 200, response.text
    fonts = PdfReader(io.BytesIO(response.content)).pages[0]["/Resources"]["/Font"]
    names = {str(font.get_object()["/BaseFont"]) for font in fonts.values()}
    # WeasyPrint names an embedded font after its @font-face family: only the shipped files can be "KH Lora"
    assert {name.split("+")[-1] for name in names} == {"KH-Lora", "KH-Lora-Bold"}, names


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
