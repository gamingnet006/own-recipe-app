"""KH: tests for a local AI (D107): whether a provider's address stays in the home network, and the model list a local
AI offers, read without ever passing on what the other side wrote."""

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import AsyncOpenAI

from mealie.kh.ai import local
from mealie.kh.ai.local import LocalAiUnreachable, list_models, stays_home
from tests.utils.fixture_schemas import TestUser

LOCAL_MODELS = "/api/kh/ai/local-models"
OLLAMA = "http://127.0.0.1:11434/v1"


@pytest.mark.asyncio
async def test_home_addresses_stay_home():
    assert await stays_home([OLLAMA]) is True
    assert await stays_home(["http://192.168.178.20:11434/v1", "http://100.101.102.103:11434/v1"]) is True
    assert await stays_home(["http://[::1]:11434/v1"]) is True


@pytest.mark.asyncio
async def test_internet_addresses_leave_the_house():
    assert await stays_home([None]) is False  # no address is OpenAI itself
    assert await stays_home(["https://8.8.8.8/v1"]) is False
    assert await stays_home([OLLAMA, None]) is False  # one reader in the internet is enough


@pytest.mark.asyncio
async def test_unknown_place_stays_open(monkeypatch: pytest.MonkeyPatch):
    assert await stays_home([]) is None

    async def no_name(*_args, **_kwargs):
        raise OSError("name not known")

    monkeypatch.setattr(local, "resolve", no_name)
    assert await stays_home(["http://ollama.fritz.box:11434/v1"]) is None


def fake_server(monkeypatch: pytest.MonkeyPatch, handler) -> list[str]:
    """Answers the client's requests with HANDLER; returns the paths asked for."""
    asked: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.path)
        return handler(request)

    def client(base_url: str) -> AsyncOpenAI:
        transport = httpx.MockTransport(answer)
        return AsyncOpenAI(
            base_url=base_url, api_key="local", max_retries=0, http_client=httpx.AsyncClient(transport=transport)
        )

    monkeypatch.setattr(local, "client", client)
    return asked


@pytest.mark.asyncio
async def test_models_are_listed_sorted_and_capped(monkeypatch: pytest.MonkeyPatch):
    names = ["qwen3:8b", "llama3.2:latest", "qwen3:8b"] + [f"m{i:03}" for i in range(300)]
    data = [{"id": name, "object": "model", "created": 0, "owned_by": "library"} for name in names]
    asked = fake_server(monkeypatch, lambda _r: httpx.Response(200, json={"object": "list", "data": data}))
    models = await list_models(OLLAMA)
    assert asked == ["/v1/models"]
    assert models[:2] == ["llama3.2:latest", "m000"]
    assert len(models) == local.MAX_MODELS and len(set(models)) == len(models)


@pytest.mark.asyncio
async def test_an_error_says_only_unreachable(monkeypatch: pytest.MonkeyPatch):
    fake_server(monkeypatch, lambda _r: httpx.Response(404, text="secret internal page"))
    with pytest.raises(LocalAiUnreachable) as caught:
        await list_models(OLLAMA)
    assert "secret" not in str(caught.value)


def test_route_lists_the_models(api_client: TestClient, unique_user: TestUser, monkeypatch: pytest.MonkeyPatch):
    async def models(base_url: str) -> list[str]:
        assert base_url == OLLAMA
        return ["llama3.2:latest"]

    monkeypatch.setattr("mealie.kh.ai.routes.list_models", models)
    response = api_client.post(LOCAL_MODELS, json={"baseUrl": OLLAMA}, headers=unique_user.token)
    assert (response.status_code, response.json()) == (200, {"models": ["llama3.2:latest"]})


def test_route_says_unreachable(api_client: TestClient, unique_user: TestUser, monkeypatch: pytest.MonkeyPatch):
    async def down(_base_url: str) -> list[str]:
        raise LocalAiUnreachable()

    monkeypatch.setattr("mealie.kh.ai.routes.list_models", down)
    response = api_client.post(LOCAL_MODELS, json={"baseUrl": OLLAMA}, headers=unique_user.token)
    # A code without a message: the frontend would show a message as a second, raw toast
    assert (response.status_code, response.json()["detail"]) == (502, {"code": "unreachable"})


def test_route_takes_only_web_addresses(api_client: TestClient, unique_user: TestUser):
    for address in ["file:///etc/passwd", "ollama:11434", "http://" + "a" * 500]:
        response = api_client.post(LOCAL_MODELS, json={"baseUrl": address}, headers=unique_user.token)
        assert response.status_code == 422, address


def test_member_cannot_list_models(api_client: TestClient, household_member: TestUser):
    response = api_client.post(LOCAL_MODELS, json={"baseUrl": OLLAMA}, headers=household_member.token)
    assert response.status_code == 403
