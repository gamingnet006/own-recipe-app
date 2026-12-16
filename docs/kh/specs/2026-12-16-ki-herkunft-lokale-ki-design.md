# Wer hat gelesen? und „Lokale KI hinzufügen“ (D107)

Stand 16.12.2026, vom Nutzer so bestätigt („Ja“).

## Warum

Seit D106 steht auf der Prüfseite „Ohne KI gelesen“. Hat eine KI gelesen, sieht man nicht, welche und ob der Text dafür
das Haus verlassen hat. Wer später eine lokale KI (z. B. Ollama) vor Gemini setzt, soll auf einen Blick sehen, ob das
Rezept im Heimnetz blieb oder doch an die Reserve im Internet ging. Und eine lokale KI soll sich ohne Mealies sperriges
Anbieter-Fenster einrichten lassen: Adresse, Modell aus einer Liste, fertig.

## Ziele

- Auf der Prüfseite steht bei jedem von einer KI gelesenen Entwurf eine Zeile:
  - „Gelesen von KI im Heimnetz: Ollama (llama3.2). Der Text ging nicht ins Internet.“
  - „Gelesen von KI aus dem Internet: Gemini (gemini-3.5-flash-lite).“
  - Ältere Entwürfe ohne diese Angabe: „Gelesen von KI: …“
- Ob im Heimnetz, wird beim Lesen festgehalten (neues Feld am Entwurf), damit die Zeile auch nach Änderungen an den
  KIs stimmt.
- In den KI-Einstellungen gibt es unter der Gemini-Anleitung einen zweiten Abschnitt „Lokale KI hinzufügen
  (z. B. Ollama)“. Er hat ein Adressfeld, vorausgefüllt mit `http://host.docker.internal:11434/v1`. „Verbindung
  prüfen“ zeigt die Modelle, die dort installiert sind; eins wählen und hinzufügen. Die neue KI kommt in der Liste an
  die erste Stelle, alle anderen bleiben als Reserve dahinter. Danach prüft Kochheft sie wie bei der Gemini-Vorlage
  selbst, auch ob sie Fotos liest.

## Nicht-Ziele

- Keine eigene lokale KI mitliefern, kein Ollama im Image (D34 bleibt).
- Die Herkunft im Rezept selbst (Abschnitt „Woher“) bleibt wie sie ist.
- Kein Schutz davor, dass eine Adresse im Heimnetz selbst ins Internet weiterleitet (z. B. ein Proxy). Darum heißt es
  „Der Text ging nicht ins Internet“ nur aus Kochhefts Sicht: Kochheft hat ihn an eine Adresse im Heimnetz geschickt.

## Regeln

- **Im Heimnetz** heißt: Die Adresse der KI löst nur auf Adressen auf, die nicht im Internet liegen (privat,
  Loopback, Link-Local, CGNAT/Tailscale), dieselbe Prüfung wie Mealies Schutz beim Abrufen fremder Seiten
  (`is_blocked_ip`). Der Name wird dafür aufgelöst, so zählen auch `ollama.fritz.box` oder `host.docker.internal`.
  Ohne Adresse (OpenAI) ist es Internet. Lässt sich der Name nicht auflösen, bleibt die Angabe leer.
- Haben mehrere KIs gelesen (Prioritätsliste), ist es nur dann „im Heimnetz“, wenn alle im Heimnetz sind.
- Die Modell-Liste fragt `<adresse>/models` (OpenAI-Schnittstelle, die Ollama, LM Studio und LocalAI anbieten).
  Nur wer die Gruppe verwaltet, darf das, wie Mealies Verbindungstest. Zurück kommen nur die Modellnamen
  (höchstens 200), nie Fehlertexte der Gegenseite; Zeitlimit 10 Sekunden.
- Mealie verlangt einen API-Schlüssel; Ollama prüft ihn nicht. Kochheft trägt `local` ein (kein Geheimnis).

## Ansätze

1. **Name-Liste** (localhost, .local, private IPs ohne Auflösen): einfach, aber `ollama.fritz.box` hieße „Internet“.
2. **Auflösen beim Lesen** (gewählt): ein paar Zeilen mehr, stimmt für jede Adresse im Heimnetz.
3. **Beim Anzeigen aus den heutigen KIs ableiten:** keine Migration, aber falsch, sobald jemand die KIs ändert.

Einrichten: eigener Abschnitt mit Modell-Liste (gewählt) statt nur einer Vorlage für Mealies Fenster, weil der
häufigste Fehler der falsche Modellname ist und Mealies Fenster einen Schlüssel verlangt, den Ollama nicht braucht.
Angelegt wird über denselben Weg wie die Gemini-Vorlage (die Seite legt an, die Liste prüft danach selbst).
