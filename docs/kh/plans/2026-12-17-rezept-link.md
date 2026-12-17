# Rezept-Link aus der Videobeschreibung (D112) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** A video draft whose description links to a recipe page with structured data becomes a link draft to that page.

**Architecture:** A pure `recipe_link(text)` in `mealie/kh/drafts/video.py` picks the link; `recognize.py` asks
`read_page_recipe` for it before the description and the sound are used, in the helper path and the YouTube API path.

**Tech Stack:** Python 3.14, FastAPI, Mealie's `RecipeScraper`, pytest (no network: `fake_page`, `helper`, `api` fixtures).

**Spec:** `docs/kh/specs/2026-12-17-rezept-link-aus-beschreibung-design.md`

## Global Constraints

- Code and comments in English, `KH:` only on Mealie files (none touched here). Server texts in de-DE and en-US.
- Tests never use a real network or AI (D23); test texts self-written.
- No AI on the linked page: only structured recipe data counts.

## Review Focus

- A labelled link to a helper platform (YouTube, Instagram) is never followed (no loop through the helper).
- "Rezepte" in the plural near shop links must not pick a link.
- A page that cannot be fetched falls back to description and sound, with a log line.
- The sound is not fetched when the page has the recipe.
- The video stays reachable as a note "Video", the page is the source.

### Task 1: `recipe_link`

**Files:** Modify `mealie/kh/drafts/video.py`; Test `tests/kh/drafts/test_kh_recipe_link.py`

**Produces:** `recipe_link(text: str) -> str | None`

- [ ] Write parametrized tests: labelled link among shop/social links → that link; "Full recipe:" → link; only plural
  "Rezepte" with two links → None; one unlabelled non-platform link plus an Instagram link → that link; labelled YouTube
  link only → None; "Rezept (https://r.example/a)." → "https://r.example/a".
- [ ] Run, expect ImportError. Implement with `share.WEB_ADDRESS` and `is_helper_link`. Run, expect PASS.

### Task 2: follow the link in recognition

**Files:** Modify `mealie/kh/drafts/recognize.py`, `mealie/kh/i18n/messages.py`; Test `tests/kh/drafts/test_kh_recipe_link.py`

**Consumes:** `recipe_link`. **Produces:** `described_recipe_page(text, repos, translator) -> str | None`

- [ ] Tests: helper post whose description has a labelled link, `fake_page("page.html")` → draft `("link", page)`,
  helper asked only `/api/fetch` (no sound), no AI call, a note titled "Video"/"Video" with the video link; page without
  recipe data → text draft as before; YouTube API path with labelled link → link draft to the page.
- [ ] Run, expect FAIL. Implement: `video_to_text` and `youtube_to_text` take `repos, translator`; `_recognize` keeps
  the post link as a note titled `video_note_title` for video links, `pin_note_title` for pins. Run, expect PASS.

### Task 3: docs and checks

- [ ] PLAN.md D112 and a ticked item, README "Was geht wohin" rows (DE/EN), CHANGELOG [Unreleased] with Kurz gesagt.
- [ ] `tests/kh` green, ruff and mypy clean, kh-fork-checker, commit, push, CI green.
