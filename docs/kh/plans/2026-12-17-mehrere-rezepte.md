# Mehrere Rezepte aus einem Link (D110, v1.14)

Wunsch des Nutzers (17.12.2026): „Mehrere Rezepte aus einem Link ist eine gute Sache“. Grundlage ist der Vorschlag in
PLAN.md („Später: mehrere Rezepte aus einem Link“, 06.12.2026).

## Was es tut

- Ein Video, ein Post oder ein eingefügter Text mit mehreren Gerichten wird zu mehreren Entwürfen, einem je Gericht.
- Ein eigenes Gericht hat einen eigenen Namen, eigene Zutaten UND eigene Schritte. Teig und Füllung sind EIN Gericht.
- Jeder Entwurf hat denselben Link als Quelle und dasselbe Titelbild. Er zeigt den Hinweis „Aus dieser Quelle kamen
  2 Rezepte. Prüfe und übernimm jedes einzeln.“
- Jeder Entwurf wird einzeln geprüft und übernommen.

## Wie

- Gilt für Text-Entwürfe: eingefügter oder geteilter Text, Sprachaufnahmen und Videos über den Video-Helfer (die werden
  vorher zu Text). Webseiten ohne Video und Fotos bleiben ein Rezept.
- **Regel zuerst (ohne KI, D106):** Stehen mindestens zwei Blöcke „Titel → Zutaten: … → Zubereitung: …“ im Text, wird
  an den Titeln geteilt. Eine Überschrift „Zutaten für den Teig“ zählt als Abschnitt, nie als eigenes Gericht.
- **Sonst die KI, nur wenn der Text ohnehin zur KI ginge:** Eine kurze Frage mit festem Antwort-Schema: Liste der
  Gerichte mit Name und dem Teil des Textes, der dazu gehört. Antwortet sie mit weniger als zwei Gerichten, keinem oder
  einem Fehler, läuft alles wie bisher; der Fehler zeigt sich dann beim Lesen des Rezepts.
- Höchstens `KH_DRAFT_MAX_DISHES` Gerichte (Standard 6); was darüber hinausgeht, bleibt beim letzten.
- Der erste Entwurf behält seinen Platz und bekommt den Text des ersten Gerichts; für die anderen entstehen neue
  Entwürfe mit Kopie des Titelbilds. Sie werden nacheinander gelesen, wie beim Datei-Import (D62).
- Der Hinweis ist eine Warnung `several_dishes` (Name = Anzahl). „Neu lesen“ behält ihn.
- Entwürfe aus einer Teilung vergleichen beim Doppelt-Check nicht den Link (sie teilen ihn ja), nur Titel und Zutaten.

## Bewusst nicht dabei

- Webseiten mit mehreren Rezepten und Fotos mit zwei Rezepten auf einer Seite.
- Gemeinsame Einleitung vor dem ersten Gericht geht bei der Regel-Teilung nicht in die Entwürfe; der Link bleibt.

## Prüfen

- Tests: Regel-Teilung (zwei Gerichte, Teig und Füllung, Titel fehlt), KI-Teilung mit aufgezeichneter Antwort,
  KI-Fehler läuft weiter wie bisher, Titelbild kopiert, Hinweis bleibt bei „Neu lesen“, kein Link-Doppelt-Hinweis
  zwischen den Geschwistern.
- Im Browser: ein eingefügter Text mit zwei Gerichten ergibt zwei Entwürfe mit Hinweis.
