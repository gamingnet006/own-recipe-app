# Plan: Einführung neu, Kurzanleitung, alte Karten weg (D109)

Vom Nutzer am 17.12.2026 so freigegeben („Ja“). Paket 1 von v1.14. Jede Aufgabe: erst der Test (rot), dann der Code (grün).

## Entwurf

- **Einführung** (D59, `frontend/kh/app/lib/tour.ts`): acht Karten zum heutigen Stand: `welcome`, `intake`, `recipes`,
  `cook`, `shopping` (nur mit Einkaufsliste), `cookbooks`, `phone` (Knopf „Jetzt einrichten“), `guide` (Knopf
  „Kurzanleitung öffnen“). `share` und `more` entfallen; was sie sagten, steht in der Kurzanleitung und auf `guide`.
- **Wer sie sieht:** neue Personen wie bisher (Admin-Schalter „Mit Einführung“). Dazu kann eine Version die Einführung
  als Neuigkeit bringen: `tour: true` am Eintrag in `whats-new.ts`. Wer diese Version noch nicht gesehen hat, bekommt
  einmal die Einführung statt der Karten; danach gilt die Version als gesehen. v1.14 ist so eine Version.
- **Kurzanleitung:** neue Seite `/g/<gruppe>/anleitung`, unter Mehr → Hilfe als erster Eintrag. Abschnitte:
  Rezept hinzufügen, Rezept finden, Kochen, Einkaufen (nur mit Einkaufsliste), Woche planen (nur mit Essensplan),
  Kochbücher und Drucken, Teilen, Wenn etwas nicht klappt. Je Abschnitt 2 bis 4 kurze Sätze, ohne Technik. Oben ein
  Knopf „Drucken“; im Druck nur der Text. Texte unter `kh.guide.*` (de-DE, en-US).
- **Alte Karten weg:** Einträge 1.3 bis 1.12 aus `WHATS_NEW` und ihre Texte `kh.news.v1-3` bis `v1-12` (beide
  Sprachen). Damit nutzt keine Karte mehr einen Knopf: `action` an den Karten, die Knöpfe in `KhNews.vue` und der Text
  `kh.wizard.open` (nur dort benutzt) fallen weg.
- **Version:** Eintrag 1.14 mit `tour: true` und einer Karte `tour` (für die Liste unter Mehr), `NEWS_VERSION = "1.14"`.

## 1. Logik (Vitest)

- `lib/whats-new.ts`: `tour?: true` an `KhNewsVersion`; `bringsTour(news: KhNewsVersion[]): boolean`.
- `lib/start-dialog.ts`: neuer Fakt `newTour: boolean`; „tour“ kommt, wenn `newTour` oder `shouldShowTour(...)`.
- `KhStartDialogs.vue`: `hasNews` nur ohne `newTour`; beim Schließen der Einführung bei `newTour` auch `finishNews`.
- Tests in `kh-whats-new.test.ts`: `bringsTour`; die Einführung kommt bei `newTour` auch ohne Admin-Schalter, und
  danach keine Karten; die Liste beginnt mit 1.14 und enthält keine Version unter 1.13.
- `kh-tour.test.ts`: die neuen Schritte, Einkaufsliste fällt ohne Zusatz weg, jeder Schritt hat Texte in beiden
  Sprachen, `guide` hat den Knopf.

## 2. Kurzanleitung

- `lib/guide.ts`: `GUIDE_SECTIONS: { key, icon, lines, addon? }[]` und `guideSections(on)`; Test: jeder Abschnitt hat
  Titel und genau `lines` Sätze in beiden Sprachen, Zusätze blenden aus.
- `pages/g/[groupSlug]/anleitung.vue`, Eintrag `guide` in `use-kh-navigation.ts` (Hilfe zuerst).

## 3. Doku und Prüfung

- README (de, en): „Kurzanleitung“, Einführung und „Neu in Kochheft“ angepasst; CHANGELOG [Unreleased].
- Backend: `NEWS_VERSION = "1.14"`; `tests/kh/onboarding` und `tests/kh/notifications` grün.
- Frontend: Lint und alle Tests; Browser (Wegwerf-Image): Bestandsperson sieht die Einführung einmal, danach nichts;
  Kurzanleitung am Handy (375 px) und Computer, Drucken-Vorschau ohne Leisten.
