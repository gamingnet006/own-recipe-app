# Plan: Wer hat gelesen? und „Lokale KI hinzufügen“ (D107)

Spezifikation: `docs/kh/specs/2026-12-16-ki-herkunft-lokale-ki-design.md`. Jede Aufgabe: erst der Test (rot), dann der
Code (grün).

## 1. Backend: im Heimnetz gelesen?

- `mealie/kh/ai/local.py` (neu):
  - `async def stays_home(base_urls: list[str | None]) -> bool | None` löst jeden Host auf und prüft ihn mit
    `is_blocked_ip`. Bei leerer Liste oder einem Namen, der sich nicht auflösen lässt, gibt es None zurück; ohne
    Adresse False.
  - `async def list_models(base_url: str) -> list[str]` fragt die Modell-Liste ab: höchstens 200 Namen, sortiert, ohne
    Wiederholungen. Bei jedem Fehler wirft es `LocalAiUnreachable`.
- `mealie/kh/ai/chain.py`: `used_providers` sammelt die antwortenden Anbieter (AIProviderOut) statt Texte.
- `mealie/kh/drafts/recognize.py`: `ai_providers_used()` liefert die antwortenden Anbieter, sonst Mealies gewählten.
  `ai_model_used()` baut daraus den Text. `finish(..., ai_local=...)` hält fest, ob der Text im Heimnetz blieb.
- Migration `kh0022`: Spalte `kh_drafts.ai_local` (Boolean, leer erlaubt). Dazu Modell, `DraftOut.ai_local`, und
  `retry` setzt sie zurück.
- Tests:
  - `tests/kh/ai/test_kh_ai_local.py`: Loopback und private Adresse gelten als Heimnetz; öffentliche Adresse und keine
    Adresse nicht; ein unbekannter Name ergibt None. `list_models` über httpx MockTransport: Namen, Obergrenze,
    Fehler.
  - Intake-Test: `aiLocal` ist False für einen Anbieter ohne Adresse und True für `http://127.0.0.1:11434/v1`.
  - Den Chain-Test an die neue Liste anpassen.

## 2. Backend: Route für die Modell-Liste

- `POST /api/kh/ai/local-models` mit `{baseUrl}` antwortet `{models: [...]}`; nur wer die Gruppe verwaltet.
  - 422 bei einer Adresse ohne http(s) oder länger als 500 Zeichen.
  - 502 mit dem Code `unreachable` (ohne Text, sonst zeigt Mealie ihn zusätzlich als Meldung), wenn die KI nicht antwortet.
- Tests: Modelle kommen zurück (list_models ersetzt), 502, 422, 403 für ein Konto ohne Verwaltungsrecht.

## 3. Frontend

- `lib/api/drafts.ts`: `aiLocal: boolean | null`. Neu `components/KhDraftReadBy.vue` mit drei Texten
  (`kh.drafts.read-by.*`); die Prüfseite zeigt die Zeile, wenn `aiModel` gesetzt ist. Test: alle drei Texte, und
  ohne KI erscheint nichts.
- `lib/api/ai.ts`: `localModels(baseUrl)`. Neu `components/KhAiLocalSetup.vue`:
  - Adresse, „Verbindung prüfen“, Auswahl des Modells, „Hinzufügen“.
  - Meldungen für „nicht erreichbar“ und „kein Modell“.
  - `emit("add", {name, model, baseUrl})`.
- `KhAiSetupGuide.vue`: zweiter Abschnitt mit `KhAiLocalSetup`, gibt `add` weiter.
- Mealies Editor (KH-Markierung):
  - `add` legt über `create` an, mit Schlüssel `local`, Zeitlimit 600 und dem Namen auf der Warteliste zum Prüfen.
  - Erscheint die KI in der Liste, kommt sie an die erste Stelle: `firstOrder()` in `use-kh-ai.ts` mit Test.
- Texte in `kh.ai.local.*`, auf Deutsch und Englisch.

## 4. Doku

- `docs/kh/LOKALE-KI.md` auf Deutsch und Englisch: der neue Abschnitt als Weg Nummer 1, „Wer hat gelesen?“.
- README auf Deutsch und Englisch: ein Satz im KI-Teil.
- `PLAN.md`: D107 und ein Punkt.
- CHANGELOG: ein Eintrag unter [Unreleased].

## 5. Prüfen

- Alle Tests unter `tests/kh`, die Frontend-Tests und Lint, ruff und mypy, dazu der kh-fork-checker.
- Browser auf einer Wegwerf-Installation:
  - eine falsche KI mit `/v1/models` im selben Docker-Netz;
  - „Verbindung prüfen“, dann „Hinzufügen“: die KI steht oben;
  - ein Text-Entwurf zeigt die Zeile.
- Kein Release; das kommt mit dem nächsten größeren.
