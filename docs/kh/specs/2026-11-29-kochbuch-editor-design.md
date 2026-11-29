# Kochbuch-Editor v1.9 (D99) – Entwurf

Stand 29.11.2026. Vom Nutzer freigegeben als Mock-up v2.3 (https://claude.ai/artifact/3NqTbqSxHuYTWqtpWaYDJi,
„sieht gut aus … so übernehmen“, passend für iPad hoch und quer und Mac). Baut auf dem Familienkochbuch D43 auf.

## Wozu

Aus einem Kochbuch (Mealies Kochbuch = Filter auf eine Kategorie) wird ein eigenes, gestaltetes Buch: Format,
Kapitel, Aufbau pro Rezept, Deckblatt, Vorwort, Rückseite, eigene Bilder.

- **Ziel:** das Mock-up in der App, mit Speichern pro Kochbuch und Druck/PDF.
- **Nicht-Ziel:** Fotobuch-Bestellung, eigene Schriften, freies Verschieben von Elementen auf der Seite.
- **Darf nicht:** fremde Fotos drucken (nur „Foto ist von uns“, D43 F4), bestehende gespeicherte Bücher kaputt machen.

## Wege für das PDF

| Weg | Für | Gegen |
|---|---|---|
| **Druckdialog mit `@page size` (gewählt)** | wie bisher (D43), keine neue Abhängigkeit, Text bleibt Text | genaue eigene Maße nur in Chrome/Edge; Safari und iPad drucken auf ihr Papierformat |
| PDF auf dem Server (WeasyPrint) | überall millimetergenau, gut für Fotobuch-Dienste | neue Abhängigkeit mit Systembibliotheken, zweites Layout neben der Vorschau |
| PDF im Browser aus Bildern | überall gleich | Text wird Bild, große Dateien, schlechter Druck |

Entscheidung (eigene, weil die Frage nach dem Zweck offen ist): Druckdialog. Braucht der Nutzer millimetergenaue
PDFs für einen Druckdienst, kommt der Server-Weg später dazu; Einstellungen und Seitenmodell bleiben dieselben.

## So läuft es

- **Einstellungen** (JSON in `kh_cookbook_print`, alte Bücher laden mit Standardwerten):
  `format` a4/a5/square/custom mit `widthMm`/`heightMm` (80–420), `landscape`; `layout` spread/top/text (Standard
  `top` = wie bisher); `foreword` (≤ 2000); `cover` (null, `"own"` oder ein Rezept-Slug); `backText` (≤ 600),
  `backImage`; `chapters` (null = nach erster Kategorie, sonst Liste mit `id`, `name` ≤ 80, `image`, `recipes`
  als Slugs); pro Rezept zusätzlich `layout` (default/spread/top/text). `order` „alpha“ zeigt alle Rezepte A–Z ohne
  Kapitel wie bisher.
- **Eigene Bilder:** `PUT/GET/DELETE /api/kh/cookbooks/{id}/print/images/{name}` mit name `cover`, `back` oder
  `chapter-<id>`; geprüft wie Entwurfsfotos, gespeichert als WebP unter `<Daten>/kh/books/<id>/`, also im Backup.
  Ändern nur der eigene Haushalt (wie die Einstellungen).
- **Rezept hinzufügen:** Suche nach dem Titel über alle Rezepte der Gruppe; das Rezept bekommt die Kategorie des
  Kochbuchs (nur bei Kochbüchern mit genau einer Kategorie) und steht im gewählten Kapitel.
- **Seiten:** reine Funktion baut Doppelseiten (Deckblatt rechts, Vorwort | Inhalt, je Kapitel Kapitelbild |
  Kapitelseite, Rezepte nach Aufbau, Rückseite). Die Vorschau zeigt die Doppelseiten, der Druck dieselben Seiten
  nacheinander. Lange Rezepte laufen im Druck auf die nächste Seite weiter.
- **Größen:** Einstellungen links, Vorschau rechts und mitlaufend (ab 741 px), Handy: Vorschau oben.

## Dem Bauenden überlassen

Feldnamen im Detail, Aufteilung der Komponenten, Texte in Deutsch und Englisch.
