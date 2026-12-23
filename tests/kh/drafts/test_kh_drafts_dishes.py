"""KH: tests for several recipes from one source (D110): the split by rule at repeated "title, ingredients, steps"
blocks, the AI's answer (recorded, D23), one draft per dish with the hint, the copied cover, the hint kept on
"read again", and no link duplicate between the dishes of one source."""

import asyncio
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from mealie.kh.drafts import recognize
from mealie.kh.drafts.dishes import DishList, DishPart, ask_dishes, capped, split_by_rules, split_draft
from mealie.kh.drafts.files import draft_dir
from mealie.kh.drafts.repository import drafts_repo
from mealie.kh.drafts.schemas import DraftSource, DraftStatus
from tests.kh.drafts.helpers import get_draft, open_ids, post_draft
from tests.utils.fixture_schemas import TestUser

OATS = """Overnight Oats
Für 1 Portion
Zutaten:
- 50 g Haferflocken
- 150 ml Milch
Zubereitung:
1. Alles in einem Glas mischen.
2. Über Nacht kalt stellen."""
EGGS = """Rührei
Zutaten:
- 3 Eier
- 1 Prise Salz
Zubereitung:
1. Eier mit Salz verquirlen.
2. In der Pfanne stocken lassen."""
TWO_DISHES = f"Zwei schnelle Frühstücksideen 🍳\n\n{OATS}\n\n{EGGS}\n\n#frühstück"
ONE_CAKE = """Apfelkuchen
Für den Teig:
- 200 g Mehl
- 100 g Butter
Zutaten für die Füllung:
- 3 Äpfel
Zubereitung:
1. Teig kneten und in die Form drücken.
2. Äpfel darauf verteilen und 40 Minuten backen."""
REEL = "https://www.instagram.com/reel/dishes-test/"


def test_the_rule_splits_at_repeated_title_ingredient_and_step_blocks():
    parts = split_by_rules(TWO_DISHES)
    assert parts == [OATS, f"{EGGS}\n\n#frühstück"]  # the intro before the first title stays out


def test_sections_of_one_recipe_are_no_dishes():
    assert split_by_rules(ONE_CAKE) == []
    assert split_by_rules(OATS) == []


def test_without_a_title_before_the_second_block_nothing_is_split():
    untitled = EGGS.replace("Rührei\n", "")
    assert split_by_rules(f"{OATS}\n{untitled}") == []


def test_more_dishes_than_the_limit_go_into_the_last():
    assert capped(["a", "b", "c", "d"], 3) == ["a", "b", "c\n\nd"]
    assert capped(["a", "b"], 3) == ["a", "b"]


class FakeAi:
    """Stands in for Mealie's AI service: a group with or without providers and one recorded answer or error."""

    def __init__(self, answer: DishList | Exception | None, providers: bool = True):
        self.repos = SimpleNamespace(
            group_ai_providers=SimpleNamespace(get_all=lambda: [object()] if providers else [])
        )
        self.answer = answer
        self.asked: list[str] = []

    async def get_response(self, prompt: str, message: str, *, response_schema: type) -> Any:
        self.asked.append(message)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def answer(*texts: str) -> DishList:
    return DishList(dishes=[DishPart(name=text.split("\n")[0], text=text) for text in texts])


def test_the_ai_names_the_text_of_each_dish():
    assert asyncio.run(ask_dishes("Text", FakeAi(answer(OATS, EGGS)))) == [OATS, EGGS]  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "ai",
    [
        pytest.param(FakeAi(answer(OATS)), id="one dish"),
        pytest.param(FakeAi(answer(OATS, "  ")), id="one with text"),
        pytest.param(FakeAi(None), id="no answer"),
        pytest.param(FakeAi(RuntimeError("down")), id="error"),
    ],
)
def test_one_dish_or_no_answer_splits_nothing(ai: FakeAi):
    assert asyncio.run(ask_dishes("Text", ai)) == []  # type: ignore[arg-type]


def test_without_providers_the_ai_is_not_asked():
    ai = FakeAi(answer(OATS, EGGS), providers=False)
    assert asyncio.run(ask_dishes("Text", ai)) == []  # type: ignore[arg-type]
    assert ai.asked == []


def ready(api_client: TestClient, user: TestUser) -> list[dict[str, Any]]:
    drafts = [get_draft(api_client, user, draft_id).json() for draft_id in open_ids(api_client, user)]
    assert all(draft["status"] == DraftStatus.ready for draft in drafts), [d["error"] for d in drafts]
    return drafts


def hint(draft: dict[str, Any]) -> list[str]:
    return [warning["name"] for warning in draft["warnings"] if warning["kind"] == "several_dishes"]


def test_a_text_with_two_dishes_becomes_two_drafts(api_client: TestClient, unique_user: TestUser, fake_ai):
    calls = fake_ai("recipe.json")
    before = set(open_ids(api_client, unique_user))
    post_draft(api_client, unique_user, data={"text": TWO_DISHES})
    drafts = [d for d in ready(api_client, unique_user) if d["id"] not in before]
    assert sorted(d["recipe"]["name"] for d in drafts) == ["Overnight Oats", "Rührei"]
    assert [hint(d) for d in drafts] == [["2"], ["2"]]
    assert calls == []  # clean blocks need no AI (D106)


def test_the_ais_dishes_become_drafts(
    api_client: TestClient, unique_user: TestUser, fake_ai, monkeypatch: pytest.MonkeyPatch
):
    calls = fake_ai("recipe.json")

    async def two(text: str, service: Any) -> list[str]:
        return ["Erstes Gericht, frei erzählt", "Zweites Gericht, frei erzählt"]

    monkeypatch.setattr(recognize, "ask_dishes", two)
    before = set(open_ids(api_client, unique_user))
    post_draft(api_client, unique_user, data={"text": "Heute zeige ich euch zwei Gerichte, erzählt statt aufgelistet."})
    drafts = [d for d in ready(api_client, unique_user) if d["id"] not in before]
    assert sorted(d["sourceText"] for d in drafts) == ["Erstes Gericht, frei erzählt", "Zweites Gericht, frei erzählt"]
    assert sorted(call["content"] for call in calls) == sorted(d["sourceText"] for d in drafts)
    assert [hint(d) for d in drafts] == [["2"], ["2"]]


def test_the_dishes_of_one_link_are_no_link_duplicates(api_client: TestClient, unique_user: TestUser, fake_ai):
    fake_ai("recipe.json")
    before = set(open_ids(api_client, unique_user))
    post_draft(api_client, unique_user, data={"url": REEL, "text": TWO_DISHES})
    drafts = [d for d in ready(api_client, unique_user) if d["id"] not in before]
    assert len(drafts) == 2 and all(d["sourceUrl"] == REEL for d in drafts)
    assert [d["recipe"]["orgURL"] for d in drafts] == [REEL, REEL]  # each dish names where it came from
    assert [hint(d) for d in drafts] == [["2"], ["2"]]
    assert not [w for d in drafts for w in d["warnings"] if w["kind"] == "duplicate_link"]
    first, second = drafts
    approved = api_client.post(f"/api/kh/drafts/{first['id']}/approve", json={}, headers=unique_user.token)
    assert approved.status_code == 200
    # the recipe saved from the first dish has the same link: no reason to stop the second
    approved = api_client.post(f"/api/kh/drafts/{second['id']}/approve", json={}, headers=unique_user.token)
    assert approved.status_code == 200, approved.json()


def test_the_cover_is_copied_and_the_hint_stays_on_read_again(
    api_client: TestClient, unique_user: TestUser, session, fake_ai
):
    fake_ai("recipe.json")
    repo = drafts_repo(session, unique_user.group_id, unique_user.household_id)
    draft = repo.create(
        {
            "group_id": unique_user.group_id,
            "household_id": unique_user.household_id,
            "user_id": unique_user.user_id,
            "status": DraftStatus.working,
            "source_type": DraftSource.text,
            "source_url": REEL,
            "source_text": TWO_DISHES,
            "original_files": ["original-1.webp"],
        }
    )
    draft_dir(draft.id).mkdir(parents=True, exist_ok=True)
    (draft_dir(draft.id) / "original-1.webp").write_bytes(b"cover")
    draft, others = split_draft(session, draft, [OATS, EGGS])
    assert draft.source_text == OATS and len(others) == 1
    other = repo.get_one(others[0])
    assert other is not None and other.source_text == EGGS and other.source_url == REEL
    assert other.original_files == ["original-1.webp"]
    assert Path(draft_dir(other.id) / "original-1.webp").read_bytes() == b"cover"
    session.commit()
    # failed and read again: the hint is kept, the recognition runs on the dish's own text
    repo.update(other.id, {"status": DraftStatus.failed})
    session.commit()
    again = api_client.post(f"/api/kh/drafts/{other.id}/retry", headers=unique_user.token)
    assert again.status_code == 200
    done = get_draft(api_client, unique_user, str(other.id)).json()
    assert done["status"] == DraftStatus.ready and hint(done) == ["2"]
    assert done["recipe"]["name"] == "Rührei"
