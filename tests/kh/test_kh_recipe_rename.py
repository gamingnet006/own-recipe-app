"""KH: a renamed recipe keeps its files and leaves no false alarm in the log: its folder is named by its id."""

import pytest
from fastapi.testclient import TestClient

from tests.utils import api_routes, random_string
from tests.utils.fixture_schemas import TestUser


def test_a_renamed_recipe_keeps_its_files_without_an_error(
    api_client: TestClient, unique_user: TestUser, caplog: pytest.LogCaptureFixture
):
    slug = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=unique_user.token).json()
    file = {"name": "zettel", "icon": "mdi-file", "extension": "txt"}
    url = api_routes.recipes_slug_assets(slug)
    asset = api_client.post(url, data=file, files={"file": b"Omas Zettel"}, headers=unique_user.token).json()
    recipe = api_client.get(api_routes.recipes_slug(slug), headers=unique_user.token).json()

    renamed = recipe | {"name": random_string()}
    response = api_client.put(api_routes.recipes_slug(slug), json=renamed, headers=unique_user.token)

    assert response.json()["slug"] != slug
    kept = api_client.get(api_routes.media_recipes_recipe_id_assets_file_name(recipe["id"], asset["fileName"]))
    assert kept.content == b"Omas Zettel"
    assert [record.message for record in caplog.records if record.levelname == "ERROR"] == []
