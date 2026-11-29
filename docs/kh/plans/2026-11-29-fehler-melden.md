# Fehler melden – Plan

**Ziel:** Familienmitglieder melden Fehler in Kochheft, Admins bekommen Push, Glocke und eine Liste (D97).
**Entwurf:** `docs/kh/specs/2026-11-29-fehler-melden-design.md`
**Aufbau:** neuer Ordner `mealie/kh/reports/` (Modell, Schemas, Service, Routen) nach dem Muster von `wishes` und
`notices`; Frontend in `frontend/kh/app/` plus ein Knopf mit KH-Markierung in Mealies `TheSnackbar.vue`.

## Leitplanken

- Migration `kh0019` nur additiv (neue Tabelle `kh_bug_reports`).
- Texte nur in `frontend/kh/lang/{de-DE,en-US}.json` und `mealie/kh/i18n/messages.py`, immer Deutsch und Englisch.
- Fotos nur über `prepare_original` (Größe `KH_DRAFT_MAX_IMAGE_MB`, nur JPEG/PNG/WebP/HEIF).
- Keine Meldung verlässt den Server außer als Push an die eigenen Admins.

## Worauf achten

1. Ein Konto einer anderen Gruppe sieht keine fremden Meldungen (Admin-Liste filtert auf die eigene Gruppe).
2. Text leer oder über 2000 Zeichen → 422; Seite und Gerät werden gekürzt statt abgelehnt.
3. Kaputtes oder zu großes Foto → 422, keine halbe Meldung bleibt liegen.
4. Löschen entfernt auch das Foto; eine gelöschte Person lässt ihre Meldung stehen.
5. Der Admin, der selbst meldet, bekommt keinen Push an sich selbst.

## Aufgaben

### 1. Backend
- Dateien: `mealie/kh/reports/{__init__,models,schemas,service,routes}.py`, Migration
  `mealie/kh/alembic/versions/2026-11-29-13.00.00_kh0019_add_bug_reports.py`, Eintrag in `mealie/db/models/_all_models.py`
  und `mealie/kh/routes.py`, Art `bug_report` in `mealie/kh/notices/service.py`, Push-Texte in `messages.py`.
- Test `tests/kh/reports/test_kh_reports.py`: melden (201, Felder gespeichert, Glocke, Push an Admins ohne die meldende
  Person), 422-Fälle, Liste nur Admin (403 sonst) und nur eigene Gruppe, erledigt, löschen samt Foto, Foto-Abruf.

### 2. Frontend
- `lib/api/reports.ts`, `lib/reports.ts` (`reportAsText`, `reportPrefill`), Seiten `fehler-melden.vue` und
  `fehler.vue`, Ziele `report` (Hilfe, alle) und `reports` (Familie & Verwaltung, Admins) in `use-kh-navigation.ts`,
  Knopf „Melden“ bei roten Hinweisen in `TheSnackbar.vue` (KH-Markierung), Glockentext `kh.notices.bug_report`.
- Test `__tests__/kh-reports.test.ts` und Navigationstests.

### 3. Doku und Ausgabe
- README (de/en), CHANGELOG `[Unreleased]` mit „Kurz gesagt“, PLAN D97, Karte „Neu in Kochheft“ 1.8, `NEWS_VERSION`.
- Prüfen: Backend-Tests `tests/kh`, Vitest, Lint, Ruff, `kh-fork-checker`, Blick im lokalen Browser.
