# Regel-Leser zuerst (D106) – Plan

**Ziel:** Sauber gegliederte Text-Entwürfe ohne KI lesen, mit „Mit KI neu lesen“ als Ausweg.
**Spec:** `docs/kh/specs/2026-12-15-regel-leser-zuerst-design.md`
**Ausführung:** inline in der Sitzung, Tests zuerst (Nutzer: „Ja, so bauen“).

## Leitplanken

- Grenzen als Konstanten in `caption.py`: `MAX_PLAIN_INGREDIENT_WORDS = 6`, `MAX_STEP_WORDS = 60`.
- Testtexte selbst geschrieben; KI nur als aufgezeichnete Antwort (`fake_ai`, D23).
- Texte nur in `frontend/kh/lang/de-DE.json` und `en-US.json`.

## Worauf die Prüfung achten soll

1. Ein Video-Text mit gesprochenem Teil darf nie sauber gelten (sonst werden Liedzeilen Schritte).
2. Ein Text in anderer Sprache als der Rezeptsprache geht weiter an die KI.
3. Kochhefts eigenes Format bekommt keinen Hinweis „Ohne KI gelesen“.
4. „Mit KI neu lesen“ nur für fertige Entwürfe mit dem Hinweis; zwei Klicks starten nur eine Erkennung.
5. Ohne eingerichtete KI kein Hinweis und kein Knopf.

## Aufgabe 1: Saubere Lesart (`caption.py`, `tests/kh/drafts/test_kh_caption.py`)

- Tests: `read_clean_caption` liest `GERMAN`, `ENGLISH` und `SECTIONS` (Einleitung „Schnell, einfach, lecker!“ wird `description`); `None` für Zutaten ohne Überschrift, eine Mengenzeile vor der Überschrift, eine Satz-Zutat mit mehr als 6 Wörtern ohne Menge, einen Schritt mit mehr als 60 Wörtern; `parse_caption` liest diese Fälle weiter.
- Code: `read_clean_caption(text: str) -> RecipeDraft | None`, gemeinsame Lesart mit `parse_caption`.

## Aufgabe 2: Reihenfolge und Hinweis (`recognize.py`, `schemas.py`, `routes.py`, `service.py`)

- Tests: sauberer Text ohne KI-Aufruf, `aiModel` leer, Hinweis `read_without_ai` nur mit eingerichteter KI; nicht sauberer, aber lesbarer Text fragt zuerst die KI und fällt ohne KI auf den Leser zurück; Text mit Video-Ton-Überschrift fragt die KI; `retry?with_ai=true` liest mit KI und entfernt den Hinweis, auf einen Entwurf ohne Hinweis 409.
- Code: `build(..., rules_first: bool = True)`, `recognize(..., with_ai: bool = False)`, `DraftWarning.kind` um `read_without_ai`, `DraftService.retry(draft_id, *, with_ai=False)`.

## Aufgabe 3: Prüfseite (`KhDraftNoAi.vue`, Seite `drafts/[id].vue`, `drafts.ts`, Sprachdateien)

- Test `kh-draft-no-ai.test.ts`: Banner nur mit dem Hinweis, Knopf meldet `ai` an die Seite.
- Seite: Banner unter „Keine Anleitung gefunden“, Hinweis aus der Warnliste heraus, Knopf ruft `api.retry(id, true)`.

## Aufgabe 4: Doku und Abschluss

- `PLAN.md` (D106, offenen Punkt abhaken), `docs/kh/README.md` (de/en), `CHANGELOG.md` [Unreleased].
- Alle kh-Backend-Tests, ruff, mypy, Frontend-Lint und -Tests, `kh-fork-checker`, CI. Release nur nach Rückfrage.
