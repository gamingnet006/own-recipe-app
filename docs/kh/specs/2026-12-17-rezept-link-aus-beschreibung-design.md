# Rezept-Link aus der Videobeschreibung (D112) · Design

Stand 17.12.2026, im Chat freigegeben („Ja, so bauen“).

## Ziel

Viele Videos (YouTube, Instagram, TikTok) verlinken in der Beschreibung auf das Rezept („Hier geht's zum Rezept: 👉 …“).
Kochheft liest bisher nur die Beschreibung und hört sonst den Ton ab (auf dem Mini etwa 10 Minuten). Hat die verlinkte
Seite ein Rezept mit strukturierten Daten, soll der Entwurf von dort kommen: genaue Mengen, Sekunden statt Minuten,
ohne KI.

## Ablauf

1. Link wählen (`recipe_link`, reine Funktion):
   - zuerst ein Link, vor dem (seit dem vorigen Link, höchstens 80 Zeichen) das Wort „Rezept“ oder „Recipe“ in der
     Einzahl steht; „Rezepte“/„recipes“ zählen nicht (Werbelinks wie „Schnelle Rezepte hier“);
   - sonst der einzige Link, der nicht zu einer Helfer-Plattform führt (Instagram, TikTok, YouTube, Facebook,
     Pinterest), wenn es genau einen gibt;
   - nie ein Link zu einer Helfer-Plattform (keine Schleife durch den Helfer).
2. Die Seite mit Mealies Leser für strukturierte Daten öffnen (`read_page_recipe`, dieselben Schutzregeln wie jeder
   eingefügte Link: keine privaten Adressen, Zeit- und Größengrenzen). Nur strukturierte Rezeptdaten zählen, keine KI.
3. Rezept gefunden: Der Entwurf wird ein Link-Entwurf zu dieser Seite, die Seite ist die Quelle, das Video eine Notiz
   „Video“ mit Link (wie die Pinterest-Notiz). Hat die Seite ein Bild, ersetzt es das Vorschaubild des Videos.
4. Nichts gefunden oder Fehler beim Abruf: weiter wie bisher (Beschreibung, dann Ton); der Fehler steht im Log.

Gilt für den Weg über den Video-Helfer (D103) und über den eigenen YouTube-Schlüssel (D111). Auf dem Helfer-Weg kommt der
Schritt vor dem Ton, damit nichts abgehört wird, wenn die Seite das Rezept hat.

## Bewusst nicht

- Keine KI liest unbekannte Seiten (dauert, kann ein falsches Rezept liefern).
- Nicht mehrere Links durchprobieren (Werbelinks).
- Kein „Link in Bio“: der steht nicht in der Beschreibung.

## Ansätze

- **A (gewählt):** Schritt in `recognize.py` vor Beschreibung und Ton, Seite über Mealies vorhandenen Leser.
- B: Der Helfer folgt dem Link. Verworfen: Der Helfer soll nur Plattformen lesen, Rezeptseiten liest Kochheft selbst.
- C: Die KI wählt den Link. Verworfen: kostet einen KI-Aufruf je Video, Regeln reichen für die üblichen Beschreibungen.
