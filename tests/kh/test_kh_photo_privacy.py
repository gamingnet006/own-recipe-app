"""KH: proves that stored photos carry no EXIF block, so no GPS position (home address) leaves with a recipe photo,
for draft photos and for Mealie's recipe image upload."""

import io
from pathlib import Path
from uuid import uuid4

from PIL import Image

from mealie.kh.drafts.files import prepare_original, store_original
from mealie.pkgs.img.minify import PillowMinifier
from mealie.schema.recipe.recipe_image_types import RecipeImageTypes
from mealie.services.recipe.recipe_data_service import RecipeDataService

GPS_IFD_TAG = 0x8825


def photo_with_gps() -> bytes:
    """A small JPEG whose EXIF holds a GPS block (latitude/longitude) and a camera model."""
    exif = Image.Exif()
    exif[0x0110] = "Test Camera"
    exif[GPS_IFD_TAG] = {1: "N", 2: (48.0, 8.0, 0.0), 3: "E", 4: (11.0, 34.0, 0.0)}
    out = io.BytesIO()
    Image.new("RGB", (400, 300), "green").save(out, format="JPEG", exif=exif)
    return out.getvalue()


def assert_no_exif(path: Path) -> None:
    """Fails if the stored image still has any EXIF data, in particular a GPS block."""
    with Image.open(path) as image:
        exif = image.getexif()
        assert GPS_IFD_TAG not in exif
        assert not exif.get_ifd(GPS_IFD_TAG)
        assert len(exif) == 0
        assert not image.info.get("exif")


def test_the_test_photo_really_has_gps():
    exif = Image.open(io.BytesIO(photo_with_gps())).getexif()
    assert exif.get_ifd(GPS_IFD_TAG)[2] == (48.0, 8.0, 0.0)


def test_draft_photo_loses_gps(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("mealie.kh.drafts.files.draft_dir", lambda _id: tmp_path)
    image = prepare_original(photo_with_gps(), max_mb=10)
    name = store_original(uuid4(), 1, image)
    assert_no_exif(tmp_path / name)


def test_recipe_image_upload_loses_gps(tmp_path: Path):
    service = RecipeDataService(uuid4())
    try:
        service.write_image(photo_with_gps(), ".jpg", tmp_path)
        for image_type in RecipeImageTypes:
            assert_no_exif(tmp_path / image_type.value)
    finally:
        service.delete_all_data()


def test_jpg_conversion_loses_gps(tmp_path: Path):
    source = tmp_path / "in.jpg"
    source.write_bytes(photo_with_gps())
    result = PillowMinifier.to_jpg(source, dest=tmp_path / "out.jpg")
    assert_no_exif(result)
