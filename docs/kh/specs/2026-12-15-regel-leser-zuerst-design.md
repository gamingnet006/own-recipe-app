# Regel-Leser zuerst (D106)

Kurzkonzept, vom Nutzer am 15.12.2026 freigegeben („Ja, so bauen“). Löst den Widerspruch zwischen D104 („KI zuerst“) und dem offenen Punkt „Regelbasierter Rezept-Leser für Beschreibungen“ (beide 06.12.2026) zugunsten des zweiten auf, aber nur für sauber gegliederte Texte.

## Warum

Gut gegliederte Rezepte (Überschriften, Mengenzeilen, kurze Schritte) sollen sofort fertig sein. Das Gemini-Kontingent bleibt für die Fälle, die die KI wirklich braucht.

## Ziele

- Ein Text-Entwurf, den der vorhandene Leser (`mealie/kh/drafts/caption.py`) **sauber** liest, wird ohne KI fertig.
- Auf der Prüfseite steht dann „Ohne KI gelesen“ mit dem Knopf „Mit KI neu lesen“, aber nur, wenn eine KI eingerichtet ist.
- Ohne KI oder bei leerem Kontingent bleibt alles wie bisher: Der Leser nimmt dann auch weniger saubere Ergebnisse.

## Nicht-Ziele

- Fließtext in Schritte teilen, Übersetzen, gesprochener Text aus Videos, Fotos und mehrere Gerichte in einem Text bleiben bei der KI.
- Webseiten und Kochhefts eigenes Textformat ändern sich nicht; beide werden schon ohne KI gelesen.

## Wann ist ein Ergebnis „sauber“

Alle Bedingungen müssen gelten, sonst liest die KI:

1. Der bisherige Leser findet ein Rezept: Titel, mindestens 2 Zutaten, mindestens 1 Schritt.
2. Es gibt eine Zutaten-Überschrift („Zutaten:“, „Für den Teig:“ …). Zutaten ohne Überschrift sind geraten.
3. Vor der Überschrift stehen nur der Titel und Einleitungssätze, keine Zeile mit Menge. Die Einleitung wird die Beschreibung des Rezepts, damit keine Zeile verloren geht.
4. Jede Zutatenzeile hat eine Menge, ist ein Abschnittstitel oder hat höchstens 6 Wörter („Meersalz fein“, „Salz und Pfeffer nach Geschmack“).
5. Kein Schritt hat mehr als 60 Wörter; ein längerer ist Fließtext.
6. Der Text ist in der Rezeptsprache (wie bisher über die Überschriften erkannt) und enthält keinen gesprochenen Text aus einem Video.

Eine Stichprobe auf dem Mac mini (15.12.2026, nur lesend): Von 4 Text-Entwürfen lasen 2 sauber, beide mit denselben Zutaten wie die KI; einmal teilte die KI einen kurzen Schritt in zwei.

## Ansätze

- **A: KI zuerst lassen (D104).** Bestes Ergebnis bei Fließtext, kostet aber bei jedem Rezept Kontingent und Wartezeit.
- **B: Regel-Leser zuerst, wie er heute ist.** Billig, aber er nimmt auch halbe Treffer, etwa einen Absatz als einen Schritt.
- **C: Regel-Leser zuerst, nur wenn sauber, sonst KI; „Mit KI neu lesen“ als Ausweg.** Gewählt: spart Kontingent bei gut gegliederten Texten, Fließtext bleibt bei der KI, und der Nutzer kann jederzeit nachfassen.

## Umsetzung (Festlegungen)

- `caption.py`: `read_clean_caption(text)` neben `parse_caption(text)`; gleiche Lesart, strengere Prüfung, Einleitung als Beschreibung. Grenzen als Konstanten.
- `recognize.py`: In `build()` kommt nach Kochhefts eigenem Format der saubere Leser, dann die KI, dann wie bisher der lose Leser als Ersatz. Hat die Erkennung ohne KI aus einem Text gelesen (nicht im Kochheft-Format) und ist eine KI eingerichtet, bekommt der Entwurf den Hinweis `read_without_ai`.
- „Mit KI neu lesen“: `POST /api/kh/drafts/{id}/retry?with_ai=true` setzt einen fertigen Entwurf mit diesem Hinweis zurück auf „in Arbeit“ und erkennt ihn mit KI zuerst. Antwortet die KI nicht, liest wie bisher der Leser.
- Prüfseite: ein Hinweis-Banner wie bei „Keine Anleitung gefunden“, Texte auf Deutsch und Englisch.

## Dem Bauenden überlassen

Wortlaut der Texte, genaue Testbeispiele (selbst geschrieben, nie echte Rezepte).
