# Küchenhelfer – Plan (Fusion-Fassung)

Stand: 29.10.2026 · Arbeitsname „Küchenhelfer“ (Name vor der Veröffentlichung prüfen, T7)
Mockups: Planung https://claude.ai/artifact/3STTwHpXE6DXtPGUoKQoPr · Oberfläche (D38) https://claude.ai/artifact/TXV9AKbMmiZNM47u3cUjYV

Ein kostenloses, selbst gehostetes Rezept-System auf Basis eines Mealie-Forks: geprüfter Import (Link, Text, Foto, Video), Duplikat-Warnung, mitrechnende Mengen im Text, Nährwerte, Allergene, Kochmodus mit Timern und Sprachbefehlen, PDF-Familienkochbuch und automatische Backups. Alles liegt in einem Repo und ist so veröffentlichbar, dass andere es genauso nutzen können.

> **Für Claude Code:** Diese Datei ist die Arbeitsgrundlage. Arbeite die Phasen der Reihe nach ab, hake Erledigtes ab (`- [x]`), trage neue Entscheidungen in Abschnitt 2 ein und ändere Ziele oder Leitplanken nie stillschweigend.

---

## 1. Leitplanken

1. **Kostenlos:** keine Abos, keine bezahlten Bestandteile (Abschnitt 10).
2. **Rechtlich sauber:** Abschnitt 9.
3. **Ein Repo mit allem:** Code, Docker-Setup, Doku und Tests, reproduzierbar installierbar.
4. **Fusion:** Mealies Code ist die Basis. Wir behalten, was passt, entfernen, was wir nicht brauchen, und bauen neu, was wir anders wollen, ohne Abstriche.
5. **Nichts doppelt bauen:** zuerst prüfen, ob Mealie oder eine Bibliothek es schon kann.
6. **Prüfen vor Speichern:** Kein KI-Ergebnis landet ungeprüft in der Sammlung.
7. **Schwache Hardware und komplett lokal** müssen funktionieren (Profile, Abschnitt 8).
8. **Code-Regeln** in `.claude/CLAUDE.md` gelten für alles.
9. **Jede Phase eigenständig installierbar:** Das Ende jeder Phase ist ein Release, das man ohne spätere Phasen installieren und betreiben kann (D15).
10. **Späteres ändert Früheres nicht:** Neue Phasen fügen hinzu, statt fertigen Code umzubauen; die Tests aller früheren Phasen bleiben grün (D15).

**Nicht-Ziele:** öffentliche Rezeptdatenbank · Bezahl-Tarife · App-Store-Apps (die Web-App genügt) · mitgelieferter Video-Downloader · Desktop-App (zurückgestellt).

---

## 2. Entscheidungen

| Nr. | Entscheidung | Stand |
|---|---|---|
| D1 | Basis ist Mealie, als Fork mit fester Version | beschlossen |
| D2 | Das ganze Projekt steht unter AGPL-3.0; Mealies Lizenz- und Copyright-Hinweise bleiben | beschlossen |
| D3 | ersetzt durch D11 | – |
| D4 | Eigene Prüfansicht, direkt im Programm | beschlossen |
| D5 | Instagram/TikTok: Beschreibung und Screenshot sind der Standard; Video-Download nur als optionales Plug-in, standardmäßig aus, nicht im Repo mitgeliefert | Vorschlag, bitte bestätigen |
| D6 | KI: lokal zuerst (Ollama, Whisper), Gratis-Cloud nur als Reserve und nur mit eigenem Key. Ab Phase 2 über Mealies KI-Anbieter-Verwaltung (Ollama auf dem Mac oder eigener Key, D25), Profile folgen in Phase 7 | beschlossen |
| D7 | Code, Bezeichner und Kommentare auf Englisch (passt zu Mealie); Anleitungen auf Deutsch und Englisch | beschlossen |
| D8 | Technik = Mealies Stack: FastAPI, SQLAlchemy, Alembic, Nuxt 4, Vue 3, TypeScript | beschlossen |
| D9 | Projektname | offen (T7) |
| D10 | Desktop-App und iOS-App im Store | zurückgestellt |
| D11 | Fusion statt Zusatz-Container, mit Code-Rundgang in Phase 0 als Prüfpunkt | beschlossen |
| D12 | Entwicklung auf dem MacBook, Betrieb auf Raspberry Pi oder Server: alles in Docker, Images für arm64 und amd64 | beschlossen |
| D13 | Reihenfolge: Familie nutzt den Fork ab Phase 1; Abhängiges nacheinander; was nur für Fremde nötig ist (Name, Erststart, Profile) kommt zuletzt. Keine Funktion fällt weg | beschlossen |
| D14 | Erreichbarkeit von unterwegs (HTTPS, Tunnel) ist eine Aufgabe in Phase 1 | beschlossen |
| D15 | Jede Phase endet mit einem eigenständig installierbaren Release (Tag, Images, Kurzanleitung); neue Phasen sind additiv und ändern fertigen Code früherer Phasen nicht (Regeln in Abschnitt 5). Dafür kommen Images für amd64/arm64 und `update.sh` schon in Phase 1 | beschlossen |
| D16 | Code, Doku und Plan liegen im privaten Repo `gamingnet006/own-recipe-app` (eigenes Repo, Mealie per `upstream`, kein GitHub-Fork); nie Zugangsdaten, Passwörter oder Keys im Repo, nur Platzhalter in `.env.example` | beschlossen |
| D17 | Unsere Regeln liegen in `.claude/CLAUDE.md`, unsere README bis Phase 8 in `docs/kh/`; Mealies `CLAUDE.md`, `README.md` und `.gitignore` bleiben unverändert (Eng-Review) | beschlossen |
| D18 | Entwürfe in eigener `kh`-Tabelle; erst die Freigabe erzeugt ein Mealie-Rezept (Eng-Review) | beschlossen |
| D19 | Mengen im Schritttext: Text unverändert, Verknüpfungen in `kh`-Nebentabelle auf Basis von `ingredient_references` (Eng-Review) | beschlossen |
| D20 | arm64-Images auf dem Mac bauen und nach GHCR schieben, solange das Repo privat ist; amd64 in der CI (Eng-Review). Umsetzung: Veröffentlicht wird das App-Image als `<version>-arm64` (Pi, Apple Silicon) und `<version>-amd64` (PC); ein gemeinsamer Tag folgt, wenn die CI beide Architekturen selbst baut (Phase 8). Das kleine Backup-Image baut jedes Gerät selbst aus dem Release-Stand (Sekunden, kein schwerer Build) | beschlossen |
| D21 | Backups über Mealies Backup-Schnittstelle; `update.sh` holt bei Fehler Image und Datenbank aus dem Backup vor dem Update zurück (Eng-Review). Umsetzung: Die Datenbank kommt aus einem Datei-Schnappschuss, der direkt vor dem Wechsel bei gestopptem Mealie entsteht; das klappt auch, wenn die neue Version die Datenbank schon umgebaut hat. Das Mealie-Backup am zweiten Ort bleibt zusätzliches Sicherheitsnetz | beschlossen |
| D22 | Zugang von unterwegs: Selbstregistrierung aus, Tunnel-Anbieter in „Was geht wohin“ (Eng-Review) | beschlossen |
| D23 | Upgrade-Test automatisch in der CI; KI-Aufrufe in Tests nur mit aufgezeichneten Antworten (Eng-Review). Umsetzung: `kh-release.yml` testet das Upgrade vom vorigen Release, bevor das amd64-Image hochgeladen wird; scheitert der Test, wird nichts veröffentlicht | beschlossen |
| D24 | Eigene Migrationen als Alembic-Zweig `kh` (`mealie/kh/alembic/versions/`), Mealie startet mit `"heads"` statt `"head"` (`init_db.py:119`), damit Mealie-Updates keine Zusammenführungs-Migrationen brauchen (Code-Rundgang); das Wiederherstellen baut jeden Kopf, den ein Backup verzeichnet (1.11.2026) | beschlossen |
| D25 | KI-Anbindung ab Phase 2 über Mealies vorhandene KI-Anbieter-Verwaltung (Admin, pro Gruppe) statt über `.env`; D6 bleibt inhaltlich gleich (Code-Rundgang) | beschlossen |
| D26 | Frontend-Erweiterungen als Nuxt-Layer `frontend/kh/` mit einer `extends`-Zeile in `nuxt.config.ts` (Code-Rundgang) | beschlossen |
| D27 | Zugang von unterwegs über Cloudflare Tunnel auf `kochbuch.example.org` (Domain bei Cloudflare, bezahlt bis 3.7.2027). Bewusst ohne Cloudflare Access, damit es für die Familie einfach bleibt; eine Anmeldung bleibt 30 Tage gültig (`TOKEN_TIME=720`). `tunnel.sh` startet den Tunnel nur, wenn die Selbstregistrierung aus ist, kein Konto mehr die Standard-E-Mail nutzt und alle Gruppen und Haushalte privat sind (Letzteres seit 31.10.2026). Access lässt sich jederzeit nachrüsten | beschlossen |
| D28 | Betrieb überall, wo Docker läuft: Raspberry Pi, alte und neue Macs, Linux, Windows (Docker Desktop mit WSL2, noch ungetestet). Wer installiert, entscheidet selbst, wo; die Images gibt es für arm64 und amd64, die Betriebs-Skripte sind POSIX-sh. Bis der Pi vom Radiowecker fertig ist, läuft Küchenhelfer auf dem Mac mini (Intel, macOS 12, Colima, `KH_MEMORY_LIMIT=768m`); entwickelt wird weiter auf dem MacBook. Umzug auf den Pi nach der Entwicklung per Backup und Wiederherstellen; der Tunnel läuft immer nur auf einem Rechner | beschlossen |
| D29 | Automatische Updates: Jede Installation holt nachts um 4 Uhr die neueste stabile Version (Tags `vX.Y` oder `vX.Y.Z` ohne `-rc`) für ihren Prozessortyp und spielt sie über `update.sh` ein (Backup, Schnappschuss, Prüfung, Rückfall). Standardmäßig an, Schalter `KH_AUTO_UPDATE` in `.env` (`kh/ops/auto_update.sh on|off|status|check|run`); das Häkchen in der App kommt in Phase 8. Die Betriebsdateien kommen im Image mit (`/app/kh-bundle`), kein Git auf dem Server. Bricht `update.sh` vor jeder Änderung ab, versucht die nächste Nacht dieselbe Version erneut; übersprungen wird nur eine Version, die nach dem Wechsel gescheitert ist. Design: `docs/kh/specs/2026-10-30-auto-update-design.md` | beschlossen |
| D30 | `v0.0` darf erscheinen, bevor der Pi bereitsteht. Die Installation auf einem frischen Pi aus „Fertig wenn“ von Phase 1 wird nachgeholt; Fehler daraus kommen als `v0.0.1` (31.10.2026) | beschlossen |
| D31 | Keine Beispielrezepte als Startdaten, die Familie startet mit leerer Rezeptliste. Familienkonten entstehen per Einladungslink; jede Person legt ihr Konto ohne Admin-Rechte selbst an und setzt ihr Passwort selbst (31.10.2026) | beschlossen |
| D32 | Die Installation fragt, wo die Backups liegen sollen. Den zweiten Ort für den Mac mini legen wir danach fest; bis dahin liegen seine Backups auf derselben Platte wie die Datenbank (31.10.2026). Gewählt: ein USB-Stick; eingerichtet wird, sobald er steckt (31.10.2026). Umgesetzt mit `kh/ops/backup_copy.sh`: jede Nacht um 3:45 Uhr eine Kopie auf den Stick (D33). Am Mac mini eingerichtet: Festplattenvollzugriff für `/bin/dash`, Stick als exFAT `KH-Backup`, `backup_copy.sh on` ohne Passwort; die erste Kopie (3 Backups) stimmt mit den Originalen überein (31.10.2026). Den Ort später wechseln (2.11.2026): am Gerät selbst per Doppelklick auf `kh/ops/backup-ort-aendern.command` (Mac) oder mit `backup_copy.sh on` ohne Ordner; es erklärt, wie man ein Laufwerk vorbereitet, und listet die eingesteckten. Bewusst nicht über die Webseite, damit von außen niemand den Ort ändern kann | beschlossen |
| D33 | Kopien, die das Gerät verlassen, bekommen auf Wunsch ein Passwort (age); `backup_copy.sh on` fragt einmal j/n. Wichtig für die Wahl: Ein Mealie-Backup enthält den API-Schlüssel des Backup-Dienstes im Klartext, ein offener Stick öffnet also die App. Mit Passwort liegt der private Schlüssel gesperrt auf dem Stick, das Passwort nirgends, und auch Mealies `.secret` darf mit; nach einer Wiederherstellung bleiben alle angemeldet. Am Mac mini ohne Passwort: Es ist zu umständlich, und die Daten sind nicht heikel. Was bei Verlust des Sticks zu tun ist, steht in der Anleitung. Erschienen als `v0.0.1` (immer mit Passwort) und `v0.0.2` (Frage j/n); Fehler aus dem Pi-Test (D30) kommen als nächste Patch-Version (31.10.2026) | beschlossen |
| D34 | Vorerst keine eigene lokale KI: kein Ollama oder Whisper im Dauerbetrieb, weder auf dem MacBook (es soll nicht durchlaufen müssen) noch auf dem Mac mini (zu schwach). Die KI kommt über Mealies KI-Anbieter-Verwaltung (D25) mit eigenem Key bei einem Anbieter mit kostenloser Stufe; welcher, klären wir zu Beginn von Phase 2. Das dreht die Reihenfolge aus D6 (lokal zuerst) vorerst um (31.10.2026) | beschlossen |
| D35 | Phase 2 (Eingang, Prüfen, Duplikate): eigene Entwurfs-Funktion, die Mealies Erkennung mitbenutzt (`create_from_html`, `AIRecipeService.build_recipe`); Mealies Import-Seiten führen auf den Eingang. Jeder im Haushalt sieht alle Entwürfe und darf jeden freigeben; gebaut für Handy und iPad. KI: Google Gemini mit kostenlosem Schlüssel, Training durch den Anbieter ist in Ordnung. „Teilen“ per Kurzbefehl folgt als eigener Schritt (`v0.1.1`). Design: `docs/kh/specs/2026-10-31-phase-2-eingang-design.md` (31.10.2026) | beschlossen |
| D36 | Rezeptsprache und KI-Modelle (Probelauf 1.11.2026): Der Admin trägt in `kh/ops/.env` `KH_RECIPE_LANGUAGE` als englischen Namen ein, z. B. `German`. Was die KI liest (Text, Fotos, Links ohne Rezeptdaten), übersetzt dann Mealies Übersetzungsschritt; Rezepte, die schon in dieser Sprache sind, kosten keine Anfrage. Links mit Rezeptdaten bleiben in der Sprache der Seite, vorhandene Rezepte werden nicht übersetzt (zu viele Anfragen). Modelle im Gratis-Angebot: `gemini-3.5-flash-lite` als Standard- und `gemini-3.1-flash-lite` als Bildanbieter, je 500 Anfragen am Tag; ein Foto braucht zwei, ein Text eine, ein Link mit Rezeptdaten keine. Portionen und Portionsangabe lassen sich in der Prüfansicht vor dem Übernehmen eintragen. Seit 17.12.2026: ohne Eintrag folgt die Rezeptsprache der Sprache aus dem Einrichtungsassistenten; `KH_RECIPE_LANGUAGE` geht vor. | beschlossen |
| D37 | Teilen per Kurzbefehl (`v0.1.1`): Jeder baut den Kurzbefehl nach der Anleitung oder übernimmt ihn per iCloud-Link mit Importfrage für den Schlüssel. Schlüssel ist ein eigener Mealie-API-Token je Gerät (Profil → API-Tokens), widerrufbar. Keine neue Schnittstelle, der Kurzbefehl nutzt `POST /api/kh/drafts`; kein fertiger Kurzbefehl im Repo, weil er einen Schlüssel tragen würde. | beschlossen |
| D38 | Oberfläche (1.11.2026, Spezifikation `docs/kh/specs/2026-11-01-oberflaeche-design.md`): erst der Alltag, dann der Look. Handy und iPad hochkant: Leiste unten mit Rezepte, Eingang, Einkaufsliste, Mehr; ab 840 px Mealies Seitenmenü mit denselben Zielen aus einer Liste. Eingang heißt: Rezept hinzufügen und Entwürfe auf einer Seite. Eigene Rezeptansicht im kh-Layer, Bearbeiten und Kochmodus bleiben Mealies; Sterne, Kommentare und „Zuletzt gemacht“ sind ausgeblendet. Look „Salbei“: Akzent `#2F7A55`, Grund `#F4F5F1`, Systemschrift des Geräts. Einkaufsliste, Essensplaner und Einstellungen bleiben Mealies Seiten. Einführung in `v0.1.2` (Rahmen) und `v0.1.3` (Rezeptseite). | beschlossen |
| D39 | `v0.2` (3.11.2026, Spezifikation `docs/kh/specs/2026-11-03-v0.2-mengen-ki-liste-design.md`): Phase 3 „Mengen“ baut auf Mealies NLP-Parser auf und erkennt deutsche Angaben beim Import ohne KI-Anfrage; Mengen im Schritttext rechnen über eine `kh`-Nebentabelle mit (D19); Umrechnen über Portionen, „Ich habe nur …“ und Backform. Dazu eine KI-Prio-Liste mit beliebig vielen kostenlosen Anbietern, die bei leerem Kontingent, ungültigem Schlüssel, fehlendem Modell oder Ausfall zum nächsten wechselt, mit Infofeld zu kostenlosen Schlüsseln (Stand mit Datum) und einer Glocke mit Meldungen für alle mit `can_manage`. Der Ton-Anbieter bleibt Mealies Auswahl; keine Push-Nachrichten aufs Handy. Beim Update beginnt die Liste mit Mealies bisherigem Standard- und Bildanbieter, neue Anbieter kommen ans Ende (4.11.2026, Review). Zwei Pläne, ein Release; erst KI-Liste und Glocke, dann Mengen. | beschlossen |
| D40 | Deutsche Mengen liest Küchenhelfer selbst (`parse_ingredient()`), weil Mealies NLP-Bibliothek deutsche Einheiten nicht erkennt (Probe 4.11.2026); von Mealie kommt nur der Abgleich mit Einheiten und Lebensmitteln der Gruppe. Verknüpfungen im Schritttext nennen ihren Schritt nach Position, weil Mealie bei jedem Speichern neue Schritt-IDs vergibt. | beschlossen |
| D41 | Mengen neben Zutatennamen im Schritttext („die Butter (200 g) schmelzen“) kommen in Phase 4 (Kochmodus), nicht mehr in `v0.2`; Phase 3 rechnet nur Mengen um, die schon im Schritt stehen (8.11.2026) | beschlossen |
| D42 | Kochmodus `v0.3` (8.11.2026, Spezifikation `docs/kh/specs/2026-11-08-kochmodus-design.md`), alles wie empfohlen: ein Schritt groß mit großen Tasten und Wischen, „Alle Schritte“ öffnet Mealies Liste, Bildschirmsperre im Kochmodus aus, „✕“ zurück zum Rezept, Balken mit einem Abschnitt je Schritt zum Springen, Zeile „Du brauchst: …“ mit den Zutaten des Schritts, keine Utensilien pro Schritt (E1); Mengen in Klammern hinter der Zutat, nur bei Verknüpfung mit genau diesem Schritt und ohne Menge im Satz, überall wo Schritte stehen (E2); Zeiten werden Timer, bei Spannen bis zur kürzeren Zeit mit „noch … Min.“ (E3); Timer klingelt in der App, dazu „Auf Uhr-Timer legen“ per Kurzbefehl, falls T1 klappt, Push nur wenn nicht (E4); Sprachbefehle erst in `v0.3.1` nach T2 (E5); die letzten 30 geöffneten Rezepte offline, beim Abmelden geleert (E6) | beschlossen |
| D43 | Familienkochbuch `v0.4` (8.11.2026, Spezifikation `docs/kh/specs/2026-11-08-familienkochbuch-design.md`), alles wie empfohlen: PDF über den Druckdialog, Inhaltsverzeichnis mit Rezeptnummern statt Seitenzahlen (F1); Buch-Editor mit Vorschau pro Mealie-Kochbuch, Einstellungen pro Kochbuch gespeichert (F2, Wunsch nach dem Vorschlag); Rezeptkarte A4 mit demselben Editor (F3); Fotos nur mit der Markierung „Foto ist von uns“ (F4); Umzug über Mealies Migrationen plus Duplikat-Bericht (F5); Umluft-Klammer im Schritt, Menü-Zeitplan später (F6) | beschlossen |
| D44 | Nährwerte und Allergene `v0.5` (8.11.2026, Spezifikation `docs/kh/specs/2026-11-08-naehrwerte-allergene-design.md`), alles wie empfohlen: BLS 4.0 (CC BY 4.0) als schlanke Tabelle im Image (N1); Zuordnung einmal pro Mealie-Lebensmittel mit Vorschlag (N2); Gramm über Dichte und Stückgewichte (N3); eigener Block „Nährwerte pro Portion (ca.)“, Handwerte in Mealie gehen vor (N4); Allergene der 14 EU-Gruppen aus festen Regeln, pro Rezept korrigierbar (A1); „Ich vertrage nicht“ pro Konto mit Warnung und Namen (A2); Austausch-Hinweise und „Als Variante speichern“ (X1) | beschlossen |
| D45 | Großes Update `v0.5` (8.11.2026, `docs/kh/specs/2026-11-08-v0.5-paket-design.md`): Phase 6 plus aus Phase 8 „Über Küchenhelfer“ mit Lizenz und Quellcode-Link, Häkchen „Automatische Updates“ (Brücke über `data/kh/auto_update.json`), Systemprüfung mit Erststart-Liste, „Was geht wohin“, Installations- und Wartungsanleitung, Rechts-Checkliste und Lizenz-Scan, Issue-Vorlagen; aus Phase 7 Telegram-Bot und Whisper als abschaltbare Zusatzmodule ohne Schlüssel im Repo, Video-Links nach D5 ohne Abruf, Profile mit Hardware-Test, Sprachbefehle als Test-Schalter (T2). Nicht dabei: Name und Logo (T7), Entfernen von Mealie-Tabellen, gemeinsamer Image-Tag, Ollama | beschlossen |
| D46 | Zusatzfunktionen (8.11.2026): Admin-Seite „Mehr → Zusatzfunktionen“ für den ganzen Haushalt; ausgeschaltet verschwindet die Funktion aus der Oberfläche, die Daten bleiben. Oben „Große Bereiche“ Einkaufsliste und Essensplaner (Vorschlag G1–G5 wie empfohlen: zwei große Karten plus Frage in der Erststart-Liste, nur ausblenden, Leiste dann mit drei Plätzen, gilt für den Haushalt, Standard beide an). Darunter an: Familienkochbuch, Doppelte Rezepte, Umluft-Klammer, Nährwerte, Allergene, Austausch und Varianten, Offline-Rezepte; aus: Uhr-Timer, öffentliche Teilen-Links, Telegram, Whisper, Sprachbefehle. Grundfunktionen (Eingang, Prüfansicht, Mengen, Kochmodus, Timer, Backups, Updates) bleiben immer an. Lokale KI (Ollama) wird nicht gebaut: nur ein Hinweis bei der KI-Einrichtung und eine als ungetestet markierte Anleitung `docs/kh/LOKALE-KI.md` | beschlossen |
| D47 | Das große Update aus D45 und D46 erscheint als `v1.0` statt `v0.5` (8.11.2026, Wunsch des Nutzers). Dazu kommen Name und Logo: 5 bis 10 Vorschläge mit grober Konfliktprüfung (T7) vor dem Release, nach der Wahl überall eingebaut. Schlüssel-Scan bis zur Veröffentlichung des Repos mit gitleaks in der CI. Der Pi-Test aus „Fertig wenn“ von Phase 8 bleibt offen, bis der Pi bereitsteht; ersatzweise eine frische Installation mit Pi-ähnlichen Grenzen | beschlossen |
| D48 | Zusatzfunktionen, Umsetzung (9.11.2026): gespeichert pro Haushalt (Tabelle `kh_household_addons`, `kh0007`; ohne Zeile gelten die Standardwerte, bei Altinstallationen ändert sich nichts), nur Admins ändern. Was der Host schon eingerichtet hat (Telegram-Token, Whisper-URL, Teilen-Links per Umgebung, Uhr-Kurzbefehl) startet an, die Umgebung bleibt die harte Obergrenze. Ausgeschaltet: eigene `/api/kh`-Endpunkte antworten 403, Mealies Einkaufslisten- und Essensplan-API bleibt unberührt (nur die Oberfläche blendet aus). Telegram-Bot meldet sich per Kopfzeile `X-KH-Via`, Aufnahmen gelten als Whisper-Funktion; Teilen-Links zusätzlich pro Haushalt geschlossen | beschlossen |
| D49 | Name `Kochheft` mit dem Logo aus Vorschlag 1 (Heft mit Löffel als Lesezeichen), Wahl des Nutzers am 9.11.2026. Umbenannt wird alles, was Nutzer sehen (App-Titel, Logo, Symbole, Texte, Anleitungen, Bot-Antworten); technische Namen bleiben, damit laufende Installationen und Updates weiter funktionieren (`kh`-Ordner, `KH_*`-Variablen, Compose-Projekt und Container `kuechenhelfer-*`, Image `own-recipe-app`, Repo-Name). Markenprüfung bei DPMA und TMview vor dem Release (T7) | beschlossen |
| D50 | Idee (10.11.2026), zurückgestellt: Den KI-Anbieter richtet ein Admin einmal für die ganze Installation ein, er gilt dann für alle, die Kochheft benutzen, und die Einstellung taucht sonst nirgends mehr auf. Heute gilt sie pro Gruppe (Mealie, D25), was bei einer Familie mit einer Gruppe praktisch dasselbe ist. Neu entscheiden, falls Kochheft einmal für mehrere Familien oder öffentlich betrieben wird | zurückgestellt |
| D52 | Haushalt wechseln (17.11.2026): Eine Person kann zwischen Haushalten umschalten, die der Admin freigibt, auch in anderen Gruppen. Umgesetzt als verbundene Konten (Tabelle `kh_account_links`): Für jeden weiteren Haushalt legt Kochheft ein eigenes Konto an, „Haushalt wechseln“ meldet per Tipp ohne Passwort dorthin um. Ein echter Wechsel von `household_id` scheidet aus, weil Rezepte, Einkaufslisten und Essenspläne ihren Haushalt über den Ersteller bekommen und mitwandern würden. Rechte kommen bei jedem Wechsel vom Hauptkonto, Unverträglichkeiten werden beim Anlegen einmal kopiert. Nur der Admin vergibt Freigaben. | beschlossen |
| D53 | Konten ohne E-Mail (18.11.2026): Der Admin legt Konten auch ohne E-Mail an; Kochheft trägt dann eine Platzhalter-Adresse `<hex>@no-email.invalid` ein, die die Oberfläche als „keine E-Mail“ zeigt, damit Mealies Kern unverändert bleibt. „Passwort zurücksetzen“ erscheint nur mit eingerichtetem Mail-Versand, sonst der Hinweis auf den Admin. Wer vom Admin angelegt wird, legt beim ersten Anmelden ein eigenes Passwort fest. Mit E-Mail und Mail-Versand kommt eine Willkommens-Mail mit einem Link zum Festlegen des Passworts, ohne Passwort im Klartext. Der Admin-Schalter „E-Mail-Adresse Pflicht“ (nur mit Mail-Versand) verlangt von Personen ohne bestätigte Adresse eine, die per Link bestätigt wird. Links gelten `KH_ACCOUNT_LINK_HOURS` (72) Stunden. Die Sperre beim ersten Anmelden sitzt nur in der Oberfläche. | beschlossen |
| D54 | Kommentare zurück (18.11.2026): Die Rezeptseite zeigt wieder Mealies Kommentare (D38 hatte sie ausgeblendet). Jede Person kann beliebig viele Kommentare schreiben, alle sehen sie. Abschalten lassen sie sich mit Mealies eigenen Schaltern pro Haushalt und pro Rezept, eine eigene Zusatzfunktion braucht es nicht. Nur in der eigenen Gruppe, nicht im Bearbeiten- und Kochmodus. | beschlossen |
| D55 | Neues Rezept direkt prüfen (18.11.2026): In der Vorschau eines Entwurfs tippt man auf Titel, Zutat oder Schritt und ändert ihn dort; eine Zutat wird neu gelesen, Schritt-Verknüpfungen folgen dem Text oder fallen weg. Darunter fragt „Wohin kommt das Rezept?“ nach Kategorien und Kochbuch; ein Kochbuch zählt, wenn sein Filter genau eine Kategorie ist, „+ Neu“ legt Kategorie oder Kochbuch an (nur mit Recht zum Organisieren). Ein Knopf „Übernehmen“ wie bisher. | beschlossen |
| D56 | Einkaufsliste weitergeben (19.11.2026): „Teilen“ öffnet das Teilen-Menü des Geräts mit den offenen Artikeln, eine Zeile pro Artikel, ohne Etiketten-Überschriften; ohne Teilen-Menü wird kopiert. Bring!s eigener Import liest nur öffentliche Rezeptseiten (schema.org) und nimmt keine Liste, deshalb keine eigene Bring!-Anbindung; ob Bring! geteilten Text annimmt, entscheidet Bring!. | beschlossen |
| D57 | Import aus dem Teilen-Menü (19.11.2026): Neben `recipe_import_url` nimmt `/r/create/url` auch `recipe_import_text`; der Text steht danach im Eingang bereit. Wer nicht angemeldet ist, meldet sich an und landet danach dort (Mealies Weiterleitung mit der ganzen Adresse). Kein Schlüssel nötig; der Kurzbefehl mit Geräteschlüssel (D37) bleibt für lange Texte. | beschlossen |
| D58 | Eigene Seitenleiste (19.11.2026): Jede Person blendet unter Mehr per Haken aus, was in ihrer Seitenleiste steht (nicht Rezepte und Mehr). Gespeichert pro Konto in `kh_user_navigation`, also auf allen Geräten gleich. Die Leiste unten am Handy bleibt (seit D116 pro Person einstellbar). | beschlossen |
| D59 | Einführung beim ersten Anmelden (19.11.2026): Der Admin setzt beim Anlegen den Haken „Mit Einführung“ (Standard an). Nach den ersten Schritten zeigt die Startseite sechs kurze Karten; „Überspringen“ unten links. Unter Mehr jederzeit „Einführung ansehen“. Eine Karten-Folge statt eines Rundgangs mit Hervorhebungen, ohne neue Bibliothek. | beschlossen |
| D60 | Einkaufsliste mit Kacheln (19.11.2026): Eigene Seite `/einkauf` im Bring!-Stil auf Mealies Listen, pro Laden eine Liste (Ladenwahl setzt die Abteilungs-Reihenfolge), rote Kacheln für Offenes, „Zuletzt gekauft“, Katalog nach Abteilung aus Mealies Lebensmitteln plus Alltags-Artikeln; Details (Menge, Eigenschaften in der Notiz, Dringlichkeit in `extras.kh_urgency`) beim Aufschreiben. Mealies `/shopping-lists` leitet dorthin, außer mit `?klassisch=1`. Eigenes Manifest `/einkauf.webmanifest` und Android-Kurzbefehl für ein Symbol auf dem Home-Bildschirm. Entwurf: `docs/kh/specs/2026-11-19-einkaufsliste-design.md`. | beschlossen |
| D61 | Rezepte als Text (19.11.2026): „Als Text teilen“ im Rezeptmenü (Portionen wählbar; Teilen, Kopieren, `.txt`) und „Als Textdateien exportieren“ im Kochbuch (ZIP mit je einer `.txt` pro Rezept, optional Fotos daneben; keine neue Abhängigkeit, eigener ZIP-Schreiber ohne Kompression). Textformat: Titel, Info-Zeile, „Zutaten:“, „Zubereitung:“, optional „Notizen:“ und „Quelle:“, letzte Zeile „Exportiert aus Kochheft“; Mengen rechnen mit. Entwurf: `docs/kh/specs/2026-11-19-text-export-import-design.md`. | beschlossen |
| D62 | Import von Dateien (19.11.2026): Im Eingang die Quelle „Datei“ (`POST /api/kh/drafts/file`): `.txt`/`.md` ein Text-Entwurf, `.zip` im Speicher entpackt (Texte → Entwürfe, Foto mit gleichnamigem Text = dessen Titelbild, übrige Fotos → Foto-Entwürfe, versteckte Dateien ignoriert); Grenzen `KH_IMPORT_MAX_DRAFTS=100`, `KH_IMPORT_MAX_UNZIPPED_MB=50`. Texte im Kochheft-Format liest `mealie/kh/drafts/text_format.py` ohne KI; keine PDF. Ergänzt D61. | beschlossen |
| D63 | Einkaufsliste ohne Netz (19.11.2026): `/einkauf` öffnet auch ohne Empfang: Der letzte geladene Stand (Listen, Artikel, Foods, Abteilungen, Einheiten) liegt pro Nutzer im `localStorage` (`kh/app/lib/shopping-offline.ts`) und erscheint sofort, danach lädt die Seite neu. Ohne Netz oder bei einer Anfrage ohne Antwort gelten Abhaken, Zurücklegen, Kachel aufschreiben, Menge, Eigenschaften, Dringlichkeit und Notiz sofort auf dem Bildschirm und wandern in eine gespeicherte Warteschlange (zwei Änderungen am selben Artikel werden zusammengelegt, ein Entfernen streicht sie); ein Hinweis „Offline – Änderungen werden nachgeschickt“ erscheint. Kommt das Netz zurück (`online`-Ereignis oder nächste Aktualisierung), läuft die Warteschlange der Reihe nach mit dem Lesen-dann-Schreiben von `change()`; ein inzwischen gelöschter Artikel wird übersprungen, ein schon auf der Liste stehendes Food wird zusammengeführt. Das Ganze gilt nur bei eingeschaltetem Zusatz „Offline-Rezepte“ (`offline`); ausgeschaltet und beim Abmelden löscht `clearOfflineCaches()` auch die gespeicherten Listen. Die Seite selbst lädt über den Service Worker (Skripte vorab gespeichert, Navigation fällt auf die App-Hülle zurück). Nicht offline möglich: neue Artikelnamen tippen (der Server liest die Zeile), „Immer im Haus“ ändern, neuen Laden anlegen. Erweitert (24.11.2026): Offline gilt für alle Rezepte des Haushalts (nur das Hauptfoto, `min-original`, höchstens 400 Fotos, älteste zuerst), Listen, Woche, Wünsche; Erreichbarkeitsprüfung alle 25 s nur bei sichtbarer Seite (`GET /api/app/about`), Banner „Keine Verbindung zum Server“, bei Rückkehr Warteschlange senden und im Hintergrund neu laden; der Zusatz „Offline-Rezepte“ bleibt als Abschalter (Standard an, schon heute im Server-Default). | beschlossen |
| D64 | „Hey Siri, Milch auf die Einkaufsliste“ (19.11.2026): `POST /api/kh/shopping/add {text, list?}` für den angemeldeten Nutzer, auch mit API-Schlüssel wie beim Teilen-Kurzbefehl (D37). Der Text wird mit `parse_shopping_line` gelesen, an „und“ und Kommas in mehrere Artikel geteilt, Food und Einheit wie in `mealie/kh/shopping` angelegt und auf die Liste `list` (ohne Groß-/Kleinschreibung) oder die zuletzt geänderte Haushaltsliste geschrieben; ein offener Artikel bekommt die Menge dazu, ein abgehakter wird wieder offen. Antwort `{message}` auf Deutsch zum Vorlesen („Milch und Butter stehen auf der Liste Rewe.“); 404 ohne Liste, 422 ohne verstandenen Artikel, 403 bei ausgeschaltetem Einkaufs-Add-on. Kurzbefehl-Anleitung in der README. Code in `mealie/kh/shopping/voice.py`. | beschlossen |
| D65 | „Immer im Haus“ (19.11.2026): Mealie merkt sich pro Haushalt, welche Foods immer da sind (`households_to_ingredient_foods`, in der API `householdsWithIngredientFood` als Haushalts-Slugs); „Zur Einkaufsliste hinzufügen“ lässt solche Zutaten bereits ungehakt (der Dialog liest den Haushalt des Nutzers, der Dienst den der Liste, kein globales Flag; das alte Flag `on_hand` ist veraltet und wird nicht gelesen). Neu: `POST /api/kh/shopping/on-hand {foodId, onHand}` (`mealie/kh/shopping/on_hand.py`) setzt oder löscht die Verknüpfung des eigenen Haushalts für jedes Mitglied ohne Organisieren-Recht; fremde Gruppe 404, Zusatz „Einkaufsliste“ aus 403, andere Haushalte unberührt. In der Einkaufsliste: Schalter „Immer im Haus“ im Detailblatt, langes Drücken auf eine Katalog-Kachel öffnet ihn ebenfalls; solche Kacheln tragen ein kleines Haus und stehen am Ende ihrer Abteilung. | beschlossen |
| D66 | Ganze Woche auf die Einkaufsliste (19.11.2026): Geprüft: Mealies Wochenplaner (Menü ⋮ → „Alle zur Einkaufsliste hinzufügen“) legt alle Rezepte der angezeigten Tage mit ihren Portionen (Maßstab je Eintrag, gleiche Rezepte werden addiert) in einem Dialog auf eine wählbare Liste (also einen Laden aus D60) und lässt Zutaten unmarkiert, die der Haushalt als „immer im Haus“ führt. Es ist also kein Code nötig; die README beschreibt den Weg („Ganze Woche auf die Einkaufsliste“). Das Menü fehlt nur bei ausgeschaltetem Einkaufs-Add-on (D46). | beschlossen |
| D67 | „Oft gekocht“ und „Lange nicht gekocht“ (19.11.2026): Auf der Startseite über der Rezeptliste zwei waagerechte Reihen mit Mealies Rezeptkarten (leer = nicht gezeigt); `GET /api/kh/recipes/cooked` → `{often, longAgo}` mit je bis zu 8 Karten `{id, slug, name, image, count, lastMade}`. „Oft“: die Rezepte der Gruppe mit den meisten „gekocht“-Einträgen der letzten 365 Tage, mindestens 2. „Lange nicht“: Rezepte, die der Haushalt mindestens einmal gekocht hat und zuletzt vor mehr als 30 Tagen, das am längsten Zurückliegende zuerst. Ein „gekocht“-Eintrag ist ein Zeitleisten-Eintrag „… made this“/„… hat's gemacht“ (Vom Dialog „Ich hab's gemacht“, Typ Kommentar; nur deutsch und englisch erkannt) oder „recipe.made-this-…“ (vom Tagesplan, Typ Info). Code in `mealie/kh/cooked/`, `KhCookedRows.vue`. | beschlossen |
| D70 | „Was koche ich diese Woche?“ (19.11.2026): Im Essensplan (Zusatzfunktion „Essensplan“) öffnet „Woche vorschlagen“ ein Fenster mit einem Gericht je Tag ohne Abendessen (vergangene Tage nicht): Bild, Name, „Anderes“ (holt eines nach, ohne die gezeigten) und Haken. „Übernehmen“ legt Abendessen für die Haken an und fragt, ob alles auf die Einkaufsliste soll. `GET /api/kh/recipes/week-suggestion?days=7&exclude=<id>&seed=<n>` → Liste `{id, slug, name, image}`: zuerst Wünsche (D72, die längste zuerst), dann abwechselnd „oft“ und „lange nicht“ (der Dienst aus D67), dann nie gekochte Favoriten der Person, dann zufällige Rezepte der Gruppe; nie eines, das in den letzten 7 Tagen gekocht wurde, in den nächsten 14 Tagen geplant ist (Plan des Haushalts) oder in `exclude` steht. `seed` macht die Auswahl wiederholbar (Tests). Code in `mealie/kh/weeksuggestion/`, `KhWeekSuggestion.vue`. | beschlossen |
| D71 | Handy bleibt hochkant (19.11.2026): iOS ignoriert `orientation` im Manifest und kennt kein `screen.orientation.lock`. Auf Handys (Touch und kürzere Bildschirmseite unter 500 px, am Bildschirm gemessen, nicht am Fenster) deckt ein Hinweis „Bitte dreh dein Handy hochkant.“ die App ab, solange das Handy quer liegt, auch im Kochmodus. iPads (ab 744 px) und Computer sehen ihn nie, ein globales Manifest-`orientation` gibt es deshalb nicht. Auf Android in der installierten App wird zusätzlich `screen.orientation.lock('portrait')` versucht (Ablehnung ignoriert). Der Hinweis ist ein Client-Plugin (`kh-portrait.client.ts`, reines DOM, deckt jedes Layout ab); Entscheidung `isPhoneLandscape` in `lib/portrait.ts`; die Drehung des Symbols entfällt bei „weniger Bewegung“. | beschlossen |
| D72 | Wunschliste (19.11.2026): Auf der Rezeptseite „Wünsch ich mir“ (jede Person für sich) mit der Zeile „Anna und Opa wünschen sich das“. Im Essensplan ein Bereich „Wünsche“ (neben dem Plan ab 960 px, darüber einklappbar auf Handys; ohne Wünsche nicht gezeigt): Wunsch antippen, Tages-Chip der gezeigten Woche antippen, das Rezept wird als Abendessen eingeplant, der Wunsch ist weg. Tabelle `kh_recipe_wishes` (Migration kh0012, eindeutig je Haushalt, Rezept und Person). `GET /api/kh/wishes` → `[{recipe, people, since}]`, die längste zuerst; `PUT`/`DELETE /api/kh/wishes/{recipe_id}` (eigener Wunsch); `POST /api/kh/wishes/{recipe_id}/plan {date, entryType}` legt den Eintrag wie Mealies Anlegen an (mit Ereignis) und löscht die Wünsche. Ein Wunsch ist erfüllt (für alle gelöscht), sobald der Haushalt das Rezept für heute oder später eingeplant hat: beim Auflisten geprüft, auch bei Plänen über Mealies eigene Schnittstelle. Zusatzfunktion „Essensplan“ aus: 403. SQLite erzwingt das CASCADE nicht; Wünsche gelöschter Personen oder Rezepte werden deshalb beim Auflisten durch Inner Joins nicht gezeigt. | beschlossen |
| D73 | Wochenplan teilen (19.11.2026): Im Essensplan „Woche teilen“ schickt den gezeigten Zeitraum als Text („Essen diese Woche“, je Tag mit Einträgen eine Zeile „Mo 24.11.: Lasagne · Salat“, Tage ohne Einträge fehlen, am Ende die Adresse) ans Teilen-Menü, sonst in die Zwischenablage. Gleiche Hilfen wie der Rezepttext (D61), Text in `lib/week-text.ts`. | beschlossen |
| D74 | Kochmodus am iPad quer (19.11.2026): Ab 1024 px Breite im Querformat (iPad 11"/13" quer, Mac) zeigt der Kochmodus zwei Spalten: links die Zutaten in der gewählten Menge mit Häkchen (dieselben wie auf der Rezeptseite), die Zutaten des aktuellen Schritts hervorgehoben; rechts groß der Schritt mit Timern und Zurück/Weiter. Handy und Hochformat bleiben wie bisher. | beschlossen |
| D68 | Kochheft einrichten (19.11.2026): Seite `/aufs-handy` (Mehr → „Kochheft einrichten“), Gerät aus dem Browsernamen (iPhone, iPad auch als „Macintosh“ mit Touch, Android, Mac, anderer Computer; Umschalter „Gerät“), Karten mit 2 bis 5 Schritten und Haken „Erledigt“ (localStorage je Person): Home-Bildschirm oder Dock (bei laufender App schon erledigt), Einkaufsliste als eigenes Symbol (Link mit `target=_blank`), Schlüssel für Kurzbefehle (Mealies Token-Route, einmal gezeigt, nie gespeichert), Import-Kurzbefehl und Siri (Knopf bei gesetztem `KH_IMPORT_SHORTCUT_URL` / `KH_SIRI_SHORTCUT_URL`, sonst die Schritte; am Mac über iCloud-Sync), Uhr-Timer nur iOS. Frage auf neuen Geräten nach der Anmeldung (`kh-device-setup:<userId>`: Ja, Später = 7 Tage, Nein = nie; Handy, iPad, Computer nur in Safari, Chrome, Edge), genau ein Dialog auf der Startseite (`KhStartDialogs`: Einführung vor Neuigkeiten vor Geräte-Frage). Einführung um „Teilen“ und „Kochheft einrichten“ erweitert; Dialog-Rahmen `KhCards.vue` (Vollbild nur unter 600 px, sonst Karte höchstens 92 % der Fensterhöhe, Inhalt scrollt, Tasten bleiben unten). Reine Regeln in `lib/device-setup.ts`, `lib/start-dialog.ts`. | beschlossen |
| D69 | „Neu in Kochheft“ (19.11.2026): `lib/whats-new.ts` (Versionen, neueste zuerst, Karten mit Symbol, Schlüssel, optionalem Add-on und Knopf), `unseenNews` (neuer als `newsSeen`, höchstens die zwei neuesten Versionen, Karten ausgeschalteter Add-ons weg). Spalte `kh_user_onboarding.news_seen` (kh0011); `GET /api/kh/onboarding/me` liefert `newsSeen`, `POST /api/kh/onboarding/news-seen {version}` setzt es; vom Admin angelegte Personen starten mit `NEWS_VERSION` (`mealie/kh/onboarding/news.py`), sehen also die Einführung statt der Neuigkeiten. Ein pytest liest die erste Version aus `whats-new.ts` und vergleicht sie mit `NEWS_VERSION` (einfachster robuster Weg ohne gemeinsame Datei). Mehr → „Neuigkeiten“ zeigt alle Versionen. Pflicht vor jedem Release: Karten ergänzen (`.claude/CLAUDE.md`, Phasen-Regeln). | beschlossen |
| D75 | Mitteilungen (19.11.2026): Web Push (kein Store), `pywebpush` 2.5.0 (MPL-2.0, Lizenz-Scan besteht; bringt py-vapid, http-ece, aiohttp u. a.). VAPID-Schlüssel beim ersten Gebrauch in `<Daten>/kh/vapid.json` (0600), öffentlicher Teil unter `GET /api/kh/notifications/key`. Tabellen `kh_push_subscriptions`, `kh_notification_settings` (kh0013). API: `GET/PUT /settings`, `GET/POST/DELETE /subscriptions` (DELETE mit `?endpoint=`), `POST /test`. Ereignisse (nie an die auslösende Person, nur eigener Haushalt, nur mit Schalter): Essensplan (Hook in Mealies Anlegen und in `/api/kh/wishes/{id}/plan`, Bündel von 2 Minuten), Abend-Erinnerung (minütliche Aufgabe, einmal je Tag und Person, Hinweise aus Food-Label und Schritten, `hints.py`), Einkaufsliste (höchstens eine Mitteilung je Liste in 15 Minuten, Hooks in Mealies `create-bulk` und Siri-`/add`), Wünsche, Eingang (auch an die einreichende Person: sie wartet darauf), Neuigkeiten (einmal je `NEWS_VERSION`, Marke in `<Daten>/kh/news-pushed`). Versand im Hintergrund, 404/410 löscht das Gerät. Seite Mehr → „Mitteilungen“ (`/mitteilungen`), Handler `frontend/public/kh-push.js` über `importScripts` im Service Worker. Abweichungen: Texte der Mitteilungen nur auf Deutsch; Zutaten, die über „Auf die Einkaufsliste“ am Rezept kommen, lösen keine Mitteilung aus. | beschlossen |
| D76 | Abläufe vereinfacht (19.11.2026, auf Wunsch: weniger Tipps, klarer; Einkauf und Kochen siehe D77): **Essensplan:** Mealies englischer Umschalter „Weeks/Days“ ist weg (Wochenansicht), die Woche beginnt in deutschsprachigen Haushalten ohne eigene Wahl am Montag (`lib/week-start.ts`; Mealie speichert 0 = Sonntag auch für „nie gewählt“, deshalb kann ein deutscher Haushalt den Sonntag nicht mehr wählen), „Alle zur Einkaufsliste“ ist ein eigener Knopf neben „Woche vorschlagen“ und „Woche teilen“, Seitentitel und Menüeintrag heißen beide „Essensplan“ (`kh.nav.mealplan`). **Änderung an D38:** Die untere Leiste bekommt als fünften Platz „Woche“ (Kalender, Essensplan), solange die Zusatzfunktion „Essensplan“ an ist; ohne sie bleibt es bei vier (ohne Einkaufsliste drei); die Plätze schrumpfen auf 375 px. **Kochmodus** hat den ganzen Bildschirm: bei `cook=true` verschwinden Leiste, Seitenleiste, Menüknopf und „Abmelden“ (`use-kh-cook-screen.ts`). **Eingang:** wartende Entwürfe stehen oben, das Formular ist unter „Rezept hinzufügen“ eingeklappt (offen ohne Entwürfe oder bei geteiltem Link); der KI-Hinweis ist eine Zeile; „Kochheft einrichten“ statt „Anleitung“. **Ohne KI:** „Selbst eintippen“ (öffnet Mealies Namensformular, ein Vorausfüllen mit dem Entwurfstext gibt es dort nicht) statt „Neu versuchen“; wer die KI nicht verwalten darf, liest „Frag den Admin, eine KI einzurichten.“; fehlgeschlagene Entwürfe zählen nicht im Eingang-Zähler (`waitingCount`). **Entwurf prüfen:** „Übernehmen“ bleibt unten am Bildschirm stehen (über der Leiste, `--v-layout-bottom`), eine Zeile „Ergibt [12] [Muffins]“ schreibt Portionen und Menge gleich, den Text als Ergibt-Text, das Dublettenfenster bietet „Diesen Entwurf verwerfen“. **Mehr** in fünf Gruppen: Planen · Sammlung · Einstellungen (eine Zeile, Seite `/g/<Gruppe>/einstellungen` mit Profil, Daten, Zusatzfunktionen, Haushalten, Einladen, Mitteilungen, Ofen, Nährwerten, Timer und ab 840 px der Seitenleiste) · Hilfe (Einführung, Kochheft einrichten, Neuigkeiten, Über) · Konto (Sprache, Hell/Dunkel, Abmelden); nichts ist unerreichbar. **Wochenvorschlag** auf dem Handy: Vollbild, Tag als „Do 20.11.“ (`dayLabel`), kein Platz für fehlende Fotos, Rezeptlink im selben Tab. **Wörter:** eine Bezeichnung je Sache in den Kochheft-Texten (Eingang für den Ort, Entwurf für den Eintrag, „Mealie“ nur noch im Lizenzhinweis); ein Schlüssel in `kh/lang`, der einen Mealie-Schlüssel gleichen Namens trägt, wird von Mealies Datei überstimmt (beim Zusammenführen der Sprachen steht die Hauptanwendung nach der Schicht `kh`), deshalb ersetzen KH-Schlüssel Mealies Texte nur dort, wo Kochheft den Schlüssel selbst wählt; Mealies „Koch-Modus“-Knopf unter Zubereitung ist entfernt („Kochen starten“ bleibt). **Neuigkeiten 1.3:** sechs statt elf Karten. | beschlossen |
| D77 | Einkauf und Kochen vereinfacht (19.11.2026): Rezeptzutaten ohne Lebensmittel („ml Milch“ mit Menge 200) zeigen die Einheit unter dem Namen („200 ml“ unter „Milch“), gehören zur Kachel „Milch“ und werden beim Öffnen der Seite mit dem Lebensmittel verknüpft, wenn die Gruppe es kennt (`foodLink`; Notizen mit Menge oder fehlender Einheit bleiben). Eine getippte Menge ohne Einheit („2 Milch“) behält die Einheit des Artikels auf der Liste und öffnet kein Blatt, sondern zeigt kurz „Milch: 2 l“. Bei 2 bis 5 Läden stehen sie als Chips unter dem Titel; im Rezept-Fenster „Auf die Einkaufsliste“ steht der zuletzt benutzte Laden oben (`lastUsedFirst`, derselbe Speicherschlüssel wie die Kachelseite). Kochmodus: „Du brauchst“ schreibt die Menge zuerst („200 ml Milch“); auf dem letzten Schritt ist der grüne Knopf „Fertig – gekocht“ (öffnet „Gekocht“ ohne Autofokus, Knopf „Gekocht speichern“), daneben „Nur schließen“; nach dem Speichern verschwinden `cook` und `step` aus der Adresse (`useKhCook().finish`). Timer heißen „Schritt 3 · 20 Min“ statt des abgeschnittenen Schritttexts. |
| D78 | Konto löschen ohne Rezeptverlust (19.11.2026): Beim Löschen eines Kontos (Admin, `DELETE /api/admin/users/{id}?transferTo=`, und selbst, `POST /api/kh/account/delete`) gehen Rezepte, Einkaufslisten, Wochenplan-Einträge, Kommentare, „gekocht“-Einträge und Entwürfe an eine Person desselben Haushalts (Admin/Verwalter zuerst, sonst das älteste Konto, nie ein verbundenes Konto derselben Person); Favoriten, Bewertungen, Wünsche, Einstellungen, Schlüssel und Verbindungen werden gelöscht. Ohne Erben und mit Besitz: 409. Selbst löschen: Benutzername tippen, nicht für die letzte Admin-Person oder die letzte Person eines Haushalts, verbundene Konten gehen mit. Dienst `mealie/kh/accounts/removal.py`, `KhDeleteAccountDialog.vue`, keine Migration. |
| D79 | Einfache Ansicht (19.11.2026, beschlossen): pro Person (Spalte `simple` in `kh_user_navigation`, Migration kh0014, `GET/PUT /api/kh/navigation`, Admin: `PUT /api/kh/admin/navigation/{user_id}`) größere Schrift (112 %), Leiste und Seitenmenü nur Rezepte, Einkaufsliste, Woche, Mehr, Startseite ohne Filterreihe, Mehr mit „Mehr anzeigen“; Schalter unter Mehr → Konto. Nichts wird unerreichbar. |
| D80 | Saison (19.11.2026, beschlossen): Zusatz `season` (aus); Startseite zeigt, was in Deutschland Saison hat (eigene Liste `lib/season.ts`), und bis zu 8 passende Rezepte (`GET /api/kh/recipes/season?food=…`; der Kalender liegt nur im Frontend, das die Namen mitschickt). |
| D81 | Einkaufsliste per QR-Code und NFC (19.11.2026, beschlossen): auf `/aufs-handy` Abschnitt „Für die Küche“ mit druckbarem QR-Code (`uqr`), NFC-Sticker schreiben per Web NFC (Android Chrome) und Schritte für iPhone. |
| D82 | Notiz am Rezept (19.11.2026, beschlossen): eine Familiennotiz pro Rezept und Haushalt (`kh_recipe_notes`, Migration kh0015, `GET/PUT/DELETE /api/kh/recipes/{id}/note`, bis 2000 Zeichen), Kasten „Unsere Notiz“ am Rezept, Banner im Kochmodus, Textexport „Unsere Notiz:“ (D61/D62), beim Konto löschen an den Erben (D78). |
| D83 | Ersteinrichtung kennt Kochheft (19.11.2026, beschlossen): Mealies Assistent (`/admin/setup`) bekommt drei Schritte nach „KI“: Zusatzfunktionen (die drei Voreinstellungen als große Karten, darunter die Schalter von D46), Familie (Personen mit vorläufigem Passwort, Einführung D59, einfache Ansicht D79) und Prüfen (Backup, USB-Kopie, Updates, Zugang von unterwegs, Mail, KI aus der Systemprüfung). Deutsche Grunddaten werden nur angelegt, wo es noch keine gibt (die Abteilungen entstehen mit den Lebensmitteln). Zusammenfassung nennt die Kochheft-Wahl, Ende-Seite führt zu „Dieses Gerät einrichten“ und „Mitteilungen“. Wieder öffnen: Mehr → Einstellungen → Einrichtungs-Assistent (nur Admins), ohne Kontoschritt, geschrieben wird nur, was geändert wurde. Neu-Karte nur für Admins (`admin: true`). | beschlossen |
| D84 | Ein Teilen-Endpunkt und PDFs (19.11.2026): `POST /api/kh/drafts/share` (Formular `file`, `text`, `url`, gleiche Anmeldung und Prüfungen wie `POST /drafts`) entscheidet selbst, weil Kurzbefehle nicht nach dem Typ der Eingabe verzweigen können (`classify_share`, `mealie/kh/drafts/share.py`): Datei nach Inhalt (nicht Name) Foto (JPEG, PNG, WebP, GIF, HEIC) vor PDF vor ZIP/.txt/.md (D62), Web-Seiten und Web-Archive werden übergangen; danach genau eine Adresse mit höchstens 200 Zeichen Begleittext (Regel wie `readSharedImport`, D57) ein Link-Entwurf, sonst Text ein Text-Entwurf (die eine Adresse wird dann nicht gemerkt), sonst die erste Adresse; nichts Brauchbares 422; Videolinks nie geholt (D5). Antwort `{created, skipped}`. PDF mit `pypdf` 7.1.0 (BSD-3-Clause): Text der ersten `KH_PDF_MAX_PAGES` (20) Seiten ab 200 Zeichen ein Text-Entwurf, sonst die eingebetteten Seitenbilder (höchstens `KH_DRAFT_MAX_IMAGES`) ein Foto-Entwurf (pypdf kann nicht rendern); sonst übersprungen mit `pdf_unreadable`, `pdf_encrypted`, `unreadable`; auch im Datei-Import (D62) und in ZIPs. README: ein empfohlener Kurzbefehl „In Kochheft importieren“ statt D37 und D57 (der schlüssellose bleibt als Hinweis). Keine Migration. |
| D85 | Adresswechsel (20.11.2026, beschlossen): Kurzbefehle und Home-Bildschirm-Symbole enthalten die Adresse (BASE_URL). `mealie/kh/system/address.py` merkt sie in `<data>/kh/address.json` (`current`, `previous`, `changed_at`, `notified`); der 5-Minuten-Job (`send_address_change_once`) vergleicht sie, ein Platzhalter (localhost) zählt als nicht gesetzt. Admin: Zeile „Adresse geändert“ (gelb) 60 Tage lang in der Systemprüfung, sonst Hinweiszeile. Alle: einmal pro Person und Gerät die Karte „Neue Adresse“ (`KhStartDialogs`, Merker in localStorage nach `changed_at`, `address_changed_at` in `/api/kh/features`) und einmal Push (Schalter „Neuigkeiten“). Automatisch beim ersten Start nach dem Wechsel, kein Knopf; keine Migration. `/aufs-handy` nennt die BASE_URL. [x] |
| D86 | Antworten für den Kurzbefehl am Knopf (20.11.2026, beschlossen): In „Rezepte aus anderen Apps importieren“ und „Hey Siri, Auf die Einkaufsliste“ stehen unter „Kurzbefehl hinzufügen“ die beiden Antworten auf die Fragen des Geräts als Kopierfelder (`KhCopyField.vue`): „Adresse“ (BASE_URL) und „Dein Schlüssel“ (oder „Schlüssel erstellen“, nutzt `makeKey` der Karte „Schlüssel für Kurzbefehle“). Die Schlüssel (mehrere möglich, Namen „… (2)“) gelten für alle Karten der Seite und sind nirgends gespeichert. Nur Oberfläche, keine Migration. [x] |
| D87 | Laden beim Sprechen (20.11.2026, beschlossen): `POST /api/kh/shopping/add` erkennt am Textende „bei/für/auf/in/zu (die/der/den/dem) <Name>( Liste)“, wenn <Name> zu einer Liste des Haushalts passt (ohne Groß-/Kleinschreibung und ohne „Liste“; genauer Name vor eindeutigem Anfang wie „Rossmann“ für „Rossmann Innenstadt“), und nimmt diese Liste; der Rest wird zerlegt. Passt keine Liste („Kaffee für Gäste“), bleibt der Text. Das Feld `list` hat Vorrang, ohne Laden gilt die zuletzt geänderte Liste. Reine Funktion `split_store` in `mealie/kh/shopping/voice.py`. Ergänzt D64. | beschlossen |
| D88 | Kurzbefehle lesen Fehler vor (20.11.2026, beschlossen): iOS-Kurzbefehle lesen die Antwort mit „Wörterbuchwert für `message`“. `POST /api/kh/shopping/add` und `POST /api/kh/drafts/share` antworten darum bei **jedem** Fehler (außer 401 durch die Anmeldung, dort auch) mit einem sprechbaren deutschen Satz im obersten Feld `message`, neben dem unveränderten `detail` und Statuscode (ein KH-Fehler-Handler in `mealie/kh/speakable.py`, nur für diese zwei Pfade); `share` meldet auch Erfolg als „Ist im Eingang: 1 Entwurf“. Ergänzt D64, D84, D87. | beschlossen |
| D89 | Siri mit ganzen Sätzen (24.11.2026, beschlossen): `POST /api/kh/shopping/add` liest Mengen als Wörter („zweimal Butter“, „3-mal“, „3x“, „one“), streicht ein Verb vorn („Setz“, „Schreib“, „put“, „add“) und „drauf“/„on it“ hinten und verteilt mehrere Läden in einem Satz auf ihre Listen; die Antwort nennt jede Liste. Eine genannte Liste, die es nicht gibt, ergibt „Diese Liste gibt es nicht“ statt der Standardliste. Siri kann den Rest des Satzes nicht an einen Kurzbefehl geben, darum bleibt die Frage „Was soll auf die Liste?“. | beschlossen |
| D90 | Deutsch und Englisch (24.11.2026, beschlossen): Wählbar sind nur Deutsch und English. Die Wahl einer Person liegt am Konto, ohne Wahl gilt die Browsersprache, sonst Englisch. Der erste Start fragt zuerst die Sprache der Installation (Name der Home-Bildschirm-App, Startdaten, Schlagworte). Auf Englisch heißt die App „Cookbook“; Mealies „Kochbücher“ heißen „Sammlungen“/„Collections“. Alles, was der Server sagt (Siri, Kurzbefehle, Mitteilungen, Mails, Kalender), kommt in der Sprache der Person: Konto, dann Browser, dann Installation, dann Deutsch. Englische Kurzbefehl-Links kommen über `KH_*_SHORTCUT_URL_EN`. | beschlossen |
| D91 | Schlagworte (24.11.2026, beschlossen): 24 Start-Schlagworte je Familie in der Sprache der Installation, eigene und gelöschte bleiben respektiert. Beim Hinzufügen schlagen Regeln ohne KI vorhandene Schlagworte vor (schnell, vegetarisch, vegan, mit Fleisch, mit Fisch). „Schlagworte vorschlagen“ für Rezepte ohne Schlagworte nutzt die KI nur auf Knopfdruck, 10 Rezepte je Anfrage, nur vorhandene Schlagworte, gespeichert wird nur Angehaktes. | beschlossen |
| D92 | Einstellungen und Kontoarten (24.11.2026, beschlossen): Eine Seite (Mehr → Einstellungen) mit Ich, Auf diesem Gerät, Familie & Verwaltung (Admin) und Erweitert (Mealies Profil-Hub, nur Admin). Kontoarten Familie (Standard), Verwaltung und Admin ersetzen die Haken; Einzelhaken unter „Einzeln festlegen“. Einladungslinks ergeben Familienkonten. Die Frage nach Unverträglichkeiten kommt einmal pro Konto nach der Einführung. Die Gruppe unter Mehr heißt „Stöbern“/„Browse“. | beschlossen |
| D93 | Farben (24.11.2026, beschlossen): Zehn Akzentfarben (Salbei, Waldgrün, Petrol, Blau, Indigo, Lila, Beere, Tomatenrot, Terrakotta, Senf), in Hell und Dunkel lesbar. Der erste Start wählt die Farbe der Installation (auch Anmeldeseite, App-Symbol, Manifest); jede Person kann am Konto eine eigene wählen, das Logo folgt ihr. | beschlossen |
| D94 | Offline für alle (24.11.2026, beschlossen): Alle Rezepte des Haushalts (Text, Mengen, ein Hauptfoto klein, höchstens etwa 20 MB, älteste fallen zuerst heraus), Listen, Woche und Wünsche bleiben ohne Verbindung lesbar. Ein Banner zeigt fehlende Verbindung, Änderungen an der Einkaufsliste werden nachgeschickt, „Erstellen“ ist offline gesperrt. Die Zusatzfunktion „Offline-Rezepte“ bleibt zum Abschalten. Ergänzt am 31.12.2026: Auch die App selbst startet ohne Antwort des Servers (kein Netz, keine Antwort nach 4 Sekunden, Fehlerseite von Cloudflare). Was sie beim Start fragt (`START_ANSWERS` in `kh/app/lib/offline.ts`), bleibt dafür mit auf dem Gerät. Teilen-Links sind ausgenommen. Ergänzt am 1.1.2027: Der Editor öffnet nur mit der Fassung vom Server, nie mit der vom Gerät (`use-kh-fresh-recipe.ts`), sonst nähme das Speichern neuere Änderungen anderer zurück. | beschlossen |
| D95 | Öffentliches Repo (24./25.11.2026, beschlossen): Die Geschichte nur unserer Commits wurde mit `git-filter-repo` bereinigt (E-Mail → GitHub-noreply, Domain, Familienname, Rechnername → Platzhalter); Mealies Commits und Tags bleiben unverändert, damit der gemeinsame Stand mit Upstream erhalten bleibt (nie über das ganze Repo laufen lassen). README mit Mealie-Hinweis, AGPL, Quellcode-Link unter Mehr → Über, Haftungs- und Allergen-Hinweis, „Built with Claude Code“; `SECURITY.md` mit privater Meldung. Öffentlich schaltet der Besitzer selbst. Versionen heißen vX.Y oder vX.Y.Z und dürfen keinen Mealie-Tag treffen (v1.5.0 ist einer, darum v1.5). | beschlossen |
| D96 | Kochbücher statt Sammlungen (29.11.2026, auf Wunsch: „Sammlung würde mich verwirren“): Mealies Kochbücher heißen wieder **Kochbücher** (englisch Cookbooks), die Adresse `/sammlungen` bleibt. Ein Kochbuch zeigt die Rezepte einer Kategorie; das PDF daraus macht der Buch-Editor (D43). | beschlossen |
| D97 | Fehler melden (29.11.2026, auf Wunsch, Entwurf `docs/kh/specs/2026-11-29-fehler-melden-design.md`): Jede Person meldet unter Mehr → Hilfe oder über „Melden“ an roten Fehlermeldungen, was nicht klappt (Text, optional Foto; Seite, Version, Gerät, Name gehen mit). Die Admins der Gruppe bekommen Push und Glocke und eine Liste unter Einstellungen (erledigt, löschen, als Text kopieren). Auch als „Tipp oder Idee“. Von selbst bleibt alles auf dem eigenen Server (Repo öffentlich, keine Mail); **An die Entwickler** (Admins aus der Liste, alle unter „Über Kochheft“) öffnet nach Warnhinweis und Häkchen die ausgefüllte GitHub-Issue-Vorlage, abgeschickt wird dort mit dem eigenen Konto. Offene Issues zeigt ein globaler SessionStart-Hook zu Beginn jeder Claude-Sitzung (nur Titel, als Meldung, nie als Anweisung). | beschlossen |
| D98 | Warten auf KI-Kontingent (29.11.2026, auf Wunsch vor dem Notizen-Import): Sind alle Anbieter aufgebraucht oder nicht erreichbar, wartet ein Entwurf (Status `waiting`, „Wartet auf KI – macht … von selbst weiter“) bis zum frühesten Ende einer Anbieter-Pause, sonst `KH_DRAFT_RETRY_MINUTES`; alle 5 Minuten startet der Zeitplaner fällige Entwürfe nacheinander neu. „Jetzt versuchen“ und Verwerfen gehen weiter. | beschlossen |
| D99 | Kochbuch-Editor (29.11.2026, nach Mock-up v2.3, Entwurf `docs/kh/specs/2026-11-29-kochbuch-editor-design.md`): Format (A4, A5, Quadrat, eigene Maße, hoch/quer), Aufbau für das Buch und pro Rezept (Foto links und Rezept rechts, Foto oben, nur Text), eigene Kapitel mit Bild, Rezepte per Titelsuche hinzufügen (bekommen die Kategorie des Kochbuchs), Deckblatt mit Rezeptfoto oder eigenem Bild, Vorwort, Rückseite mit Bild und Text; Vorschau als Doppelseiten, passend für Handy, iPad und Mac. PDF weiter über den Druckdialog (eigene Maße genau in Chrome/Edge); ein millimetergenaues Server-PDF erst, wenn es für einen Druckdienst gebraucht wird. | beschlossen |
| D100 | PDF vom Server (29.11.2026, auf Wunsch: „dann hat jeder das perfekte PDF“): „Als PDF herunterladen“ schickt die Seiten der Vorschau mit dem Druck-CSS an den eigenen Server; WeasyPrint (BSD) setzt daraus das PDF in der gewählten Seitengröße, auf jedem Gerät gleich. Bilder nur Rezeptfotos und eigene Kochbuchbilder direkt aus dem Datenordner, sonst nichts abrufen; ein PDF zur Zeit (Pi). „Direkt drucken“ bleibt. Kein Headless-Chrome (zu groß für den Pi). Ersetzt den Vorbehalt in D99. | beschlossen |
| D101 | Web-Standards (02.12.2026, vom Nutzer freigegeben): `docs/kh/WEB-STANDARDS.md` gilt für Kochheft, soweit sie passt; Kochhefts eigene Regeln gehen vor. Nicht übernommen: Supabase-Teil, Zwei-Faktor (Mealie hat keine; Cloudflare Access bräche die Kurzbefehle), 1-Stunden-Sitzungen (Anmeldung bleibt 30 Tage, D27), Design-Tokens, knip/jscpd, Datenexport je Person. Kochheft ist Fall S1 (nur Familie, hinter Anmeldung): kein Impressum, keine Datenschutzerklärung, kein Banner. Bot-Schutz doppelt: Bremse je Absender-IP in der App und Regeln in Cloudflare. Der Mac mini zieht auf Ubuntu Server 24.04 LTS um (macOS 12 ohne Updates). | beschlossen |
| D102 | Wöchentliches verschlüsseltes Backup in die Cloud (02.12.2026, vom Nutzer freigegeben): `kh/ops/cloud_backup.sh` lädt das neueste Backup über rclone (MIT, Image `rclone/rclone` per Digest festgenagelt) in das eigene Cloud-Laufwerk des Nutzers, Standard Google Drive mit Zugriff `drive.file` (Kochheft sieht nur seine eigenen Dateien), Ziel `kochheft:Kochheft-Backups`. Nur auf Wunsch (`on`), standardmäßig aus. Es geht nur verschlüsselt hoch, mit dem age-Schlüssel der USB-Kopie (D33); ohne echten Schlüssel weigert sich das Skript, damit nichts Unverschlüsseltes das Haus verlässt. Dazu der gesperrte Schlüssel und die Wiederherstellungs-Anleitung. Der nächtliche Job (3:50 Uhr) lädt nur hoch, wenn die neueste Cloud-Kopie älter als `KH_CLOUD_EVERY_DAYS` (7) ist, ein verpasster Sonntag wird also nachgeholt; die neuesten `KH_CLOUD_KEEP` (8) Kopien bleiben, ältere werden nur dort gelöscht. Anmeldung einmal über rclones Fern-Anmeldung (Browser-Schritt am MacBook), eigene Google-Client-ID nötig, weil rclones gemeinsame 2026 abgeschaltet wird. Andere Anbieter (OneDrive, Dropbox, pCloud) gehen genauso. Frühere Entscheidung „Off-Site-Backup nie freigegeben“ damit für diese Form freigegeben. |
| D103 | Optionaler eigener Video-Helfer (05.12.2026, vom Nutzer freigegeben; fügt sich in D5): Kochheft liefert keinen Video-Downloader. Wer selbst einen Helfer betreibt (eigenes, privates Projekt, z. B. yt-dlp in einem Container), trägt `KH_VIDEO_HELPER_URL` und `KH_VIDEO_HELPER_TOKEN` ein; standardmäßig leer und aus. Dann fragt Kochheft bei Links aus `VIDEO_HOSTS` nur diese eine Adresse (mit Token, Zeit- und Größengrenzen) nach der Beschreibung und macht daraus wie aus geteiltem Text einen Entwurf; steht darin kein Rezept und ist Whisper eingerichtet, holt es den Ton und lässt ihn in Text verwandeln. Der Link bleibt Quelle. Ohne Helfer bleibt alles wie bisher. Pinterest-Links gehen ebenfalls über den Helfer (06.12.2026): Verweist der Pin auf eine Rezeptseite (`recipe_url`), wird diese Originalseite gelesen und ist die Quelle, sonst gilt die Beschreibung. Die Schnittstelle steht in der README; die Bedingungen der Plattformen beachtet jeder selbst. | beschlossen |
| D104 | Prüfen und Teilmengen (06.12.2026, vom Nutzer gewünscht): Erkennen liest Text zuerst mit der KI, der Regel-Leser springt nur ohne KI oder bei erschöpftem Kontingent ein. Ohne erkannte Portionen gelten 4 (Hinweis „bitte prüfen“), ohne Schritte zeigt die Prüfseite ein Banner mit „Video ansehen“ und „Schritt hinzufügen“. „Übernehmen und bearbeiten“ ohne Speichern macht das Rezept wieder zum Entwurf (`POST /api/kh/drafts/{id}/revert`, nur solange das Rezept unverändert ist). Schritte mit „alle Zutaten“/„alles verrühren“ oder „die restlichen Zutaten“ werden mit den passenden Zeilen verknüpft; der Anteil einer Zutat je Schritt („die Hälfte der Milch“, „250 ml“ von 500 ml, der Rest) wird beim Abruf aus den Schritten berechnet und nicht gespeichert, damit er nach Änderungen und für alte Rezepte stimmt. Zeilen mit Zweck („Öl zum Anbraten“, „zum Einfetten“, „Beilage“) gehören nicht zu „alle/restliche Zutaten“, brauchen keine Menge und keinen eigenen Schritt (06.12.2026). Ergänzt 06.12.2026: Mengen im Schritt zählen auch in anderer Einheit gleicher Art (Mealies Standard-Einheiten: „500 ml“ von 1 l, auch EL/TL und Tasse/ml; der umgerechnete Schritt zeigt die Einheit der Zeile); Namen treffen per Wortstamm, sonst als Teil eines zusammengesetzten Wortes in beide Richtungen, aber nur für großgeschriebene Wörter und nur ohne genauen Treffer („Lachs“/„Lachsfilets“, „Rahmspinat“/„Spinat“; auch „Puderzucker“ trifft „Zucker“: bewusst so); ein Verb am Satzanfang („Backen …“) und „Eis“ → „Ei“ bleiben als Grenze des Wortstamms hingenommen; „die restliche/übrige Milch“, „der Rest der Milch“ nimmt, was frühere Schritte übrig ließen; eigene Verknüpfungen eines Schritts bleiben, „alle Zutaten“ ergänzt sie; „alle/restlichen Zutaten für die Soße“ bleibt im Abschnitt mit diesem Titel; als Text getippte Zeilen („1 l Milch“) zeigen im Schritt ihren Anteil in eigenen Worten („½ l Milch“), skalieren aber wie in der Liste nicht mit den Portionen; Anteile folgen der Reihenfolge der Schritte, wie sie dasteht. | beschlossen |
| D105 | Schriften im Kochbuch (15.12.2026, vom Nutzer gewünscht): vier freie Schriften (OFL-1.1, Fontsource 5.3.1, lateinischer Teil, normal und fett) liegen in `mealie/kh/books/fonts`: Roboto (Modern, Standard wie bisher), Lora (Klassisch), Nunito (Rund), Kalam (Handschrift). Die Vorschau lädt sie vom eigenen Server (`/api/kh/print/fonts/…`), das Server-PDF liest dieselben Dateien; nie von Google Fonts oder anderen Diensten. Die Wahl steht in den Druck-Einstellungen (`font`, JSON, keine Migration), auch für die Rezeptkarte. Debians Roboto-Paket entfällt, DejaVu bleibt für fehlende Zeichen. |
| D106 | Regel-Leser zuerst (15.12.2026, vom Nutzer gewünscht, Spezifikation `docs/kh/specs/2026-12-15-regel-leser-zuerst-design.md`): Liest der Beschreibungs-Leser einen Text **sauber** (Zutaten-Überschrift, davor nichts mit Menge, Zutatenzeilen mit Menge, Abschnittstitel oder höchstens 6 Wörtern, kein Schritt über 60 Wörter, Rezeptsprache, kein gesprochener Video-Text), fragt Kochheft die KI nicht; die Einleitung nach dem Titel wird die Beschreibung. Alles andere liest wie in D104 zuerst die KI. Mit eingerichteter KI zeigt die Prüfseite „Ohne KI gelesen“ und „Mit KI neu lesen“; „Alle ohne Hinweise übernehmen“ nimmt solche Entwürfe weiter mit. Ersetzt in D104 nur „Erkennen liest Text zuerst mit der KI“. |
| D107 | Wer hat gelesen? und lokale KI (16.12.2026, vom Nutzer gewünscht, Spezifikation `docs/kh/specs/2026-12-16-ki-herkunft-lokale-ki-design.md`): Die Prüfseite nennt bei jedem von einer KI gelesenen Entwurf die KI und ob sie im Heimnetz lief („Gelesen von KI im Heimnetz: …“ / „aus dem Internet: …“). Festgehalten beim Lesen in `kh_drafts.ai_local` (Migration kh0022): wahr, wenn jede antwortende KI nur auf Adressen auflöst, die Mealies Abruf-Schutz sperrt (privat, Loopback, Link-Local, CGNAT); ohne Adresse (OpenAI) falsch, nicht auflösbar leer. In den KI-Einstellungen „Lokale KI hinzufügen (z. B. Ollama)“: Adresse (vorgegeben `http://host.docker.internal:11434/v1`), „Verbindung prüfen“ über `POST /api/kh/ai/local-models` (nur Gruppen-Verwaltung, nur Modellnamen, höchstens 200, 10 s), Modell wählen; angelegt über Mealies Weg mit Schlüssel `local`, danach an erster Stelle und selbst geprüft. Mit echter lokaler KI ungetestet. | beschlossen |
| D108 | Images ohne Docker Hub in CI und Release (16.12.2026, vom Nutzer gewünscht: „reparieren, ohne Kompromisse“): Docker Hub verweigerte den geteilten GitHub-Rechnern am Release-Tag von v1.13 sechsmal den Abruf (429). Basis- und Test-Images (node, python, alpine, postgres, test-openldap) kommen von `mirror.gcr.io`, Googles öffentlicher Kopie von Docker Hub, mit denselben sha256-Prüfsummen, also Byte für Byte dasselbe. `setup-buildx` nutzt das Docker des Rechners (`driver: docker`) statt BuildKit von Docker Hub zu laden. Auf dem Server kommt das Alpine-Basisimage des Backup-Dienstes damit auch von Google; cloudflared weiter von Docker Hub. |
| D109 | Einführung neu, Kurzanleitung, alte Neuigkeiten-Karten weg (17.12.2026, Nutzer: „Kurzanleitung finde ich gut … Durchklick-Ding wieder anpassen … alte Zwischenupdates wegmachen“): Die Einführung (D59) beschreibt den heutigen Stand und endet mit der neuen Seite **Kurzanleitung** (Mehr → Hilfe, Deutsch und Englisch, zum Ausdrucken). Eine Version kann die Einführung als Neuigkeit bringen (`tour: true` in `whats-new.ts`): Wer diese Version noch nicht gesehen hat, bekommt einmal die Einführung statt der Karten. Die Karten 1.3 bis 1.12 sind aus der App entfernt; die Geschichte steht im CHANGELOG. |
| D110 | Mehrere Rezepte aus einer Quelle (17.12.2026, Nutzer: „Mehrere Rezepte aus einem Link ist eine gute Sache“): Ein Text-Entwurf (eingefügt, geteilt, gesprochen oder die Beschreibung eines Videos über den Helfer) mit mehreren Gerichten wird ein Entwurf je Gericht. Erst die Regel (mindestens zwei Blöcke Name → „Zutaten:“ → „Zubereitung:“, D106), sonst eine KI-Frage mit festem Schema, nur wenn der Text ohnehin zur KI geht. Ein eigenes Gericht hat eigenen Namen, eigene Zutaten und eigene Schritte; Teig und Füllung bleiben eins. Gleicher Link und gleiches Titelbild, Hinweis „several_dishes“ (zählt bei „Alle übernehmen“ als Notiz), beim Doppelt-Check zählt der gemeinsame Link nicht. Höchstens `KH_DRAFT_MAX_DISHES` (6). Webseiten und Fotos bleiben je ein Rezept. Entwurf: `docs/kh/plans/2026-12-17-mehrere-rezepte.md`. |
| D111 | YouTube-Links über die offizielle YouTube Data API v3 (17.12.2026, Nutzer wählte „trotzdem bauen“, nachdem er auf YouTubes Regeln hingewiesen wurde: Daten höchstens 30 Tage, keine abgeleiteten Daten, Link auf YouTubes Bedingungen und Datenschutzerklärung verlangt): Mit eigenem Schlüssel `KH_YOUTUBE_API_KEY` wird ein YouTube-Link allein ein Text-Entwurf aus Titel und Beschreibung, auch ohne Video-Helfer. Nur diese zwei Felder, Schlüssel im Header `x-goog-api-key`, nie in der Adresse; kein Video, Ton oder Vorschaubild. Scheitert die Abfrage, gilt alles wie ohne Schlüssel. Mit Helfer und Whisper und ohne vollständiges Rezept in der Beschreibung bleibt es beim Helfer. Im Profil „lokal“ aus. Eigene Verantwortung, in der README so beschrieben. |
| D112 | Rezept-Link aus der Videobeschreibung (17.12.2026, Nutzer: „Ja, so bauen“): Bevor Kochheft bei einem Videolink (Video-Helfer D103 oder YouTube-Schlüssel D111) die Beschreibung liest oder den Ton abhört, sucht es dort den Rezept-Link: zuerst einen Link, vor dem „Rezept“ oder „Recipe“ in der Einzahl steht („Rezepte“ zählt nicht, das steht meist vor Werbelinks), sonst den einzigen Link, der nicht zu einer Plattform des Helfers führt. Diese eine Seite liest Mealies Leser für strukturierte Rezeptdaten mit denselben Schutzregeln wie jeder eingefügte Link; keine KI, nicht mehrere Links durchprobieren. Mit Rezept wird der Entwurf ein Link-Entwurf zu dieser Seite (die Seite ist die Quelle, das Video eine Notiz „Video“), sonst geht es weiter wie bisher. Design: `docs/kh/specs/2026-12-17-rezept-link-aus-beschreibung-design.md`. |
| D113 | Rezeptseiten in anderen Sprachen (18.12.2026, Nutzer: „ja das kannst du machen“): Hat eine eingefügte Seite Rezeptdaten und nennt sie in ihrem `<html lang>` eine andere Sprache als die Rezeptsprache, übersetzt Mealies eigener Übersetzungsschritt die Rezeptdaten mit einer KI-Anfrage; Bild und Quelle der Seite bleiben. Gilt auch für die Rezeptseite aus einer Videobeschreibung (D112). Seiten in der Rezeptsprache, Seiten ohne Sprachangabe und Installationen ohne Rezeptsprache bleiben ohne KI wie bisher; ohne KI oder ohne Antwort bleibt das Rezept unübersetzt. Keine Spracherkennung am Text, keine Umrechnung von Einheiten (cups bleiben cups). |
| D114 | Restore-Test von allein (23.12.2026, Nutzer: „mach die auch einmal und füg die auch einmal hinzu“): `kh/ops/restore_test.sh on` trägt eine nächtliche Aufgabe ein (5:15 Uhr, nach dem Update; seit 24.12.2026 nicht mehr um 5 Uhr, weil sich Server zur vollen Stunde für Systemupdates neu starten können), die etwa einmal im Monat das neueste Backup in eine Wegwerf-Installation einspielt, Rezepte und Dateien vergleicht und das Ergebnis an den Backup-Monitor meldet. Scheitert er, versucht er es jede Nacht wieder. Die Wegwerf-Installation hat keinen Weg ins Internet, damit sie nichts verschickt. Standardmäßig aus. |
| D115 | QR-Code im gedruckten Kochbuch (23.12.2026, Nutzer: Code soll „einfach eine PDF-Datei von dem Rezept“ öffnen): Schalter „QR-Code bei jedem Rezept“ im Kochbuch-Editor und auf der Rezeptkarte, anfangs aus. Jeder Code trägt einen dauerhaften Teilen-Token des Rezepts (gültig bis 2999; ihn im Teilen-Dialog zu löschen macht den Code ungültig). Sind die Teilen-Links an (Leitplanke 1: nur bewusst, standardmäßig aus), kommt das PDF mit dem neuesten Stand ohne Anmeldung, sonst die Rezeptseite nach der Anmeldung. Gedruckte Codes folgen einem späteren Umschalten und hängen an der Adresse von Kochheft (D85). **Geändert am 24.12.2026** (Nutzer: „Ja, Rezeptseite“): Statt des PDFs öffnet der Code die Rezeptseite ohne Anmeldung, auch zum Umrechnen und Kochen; Angemeldete landen in ihrem normalen Rezept. Besucher drucken die Seite selbst oder kopieren ihren Link; der Zurück-Pfeil, der nur zur Anmeldung führte, fehlt bei ihnen. Für alle Teilen-Links gilt seitdem: Fotos nur mit „Foto ist von uns“ (ohne den Haken bekommt der Besucher auch eine andere Rezept-Nummer, denn unter der echten öffnet Mealie das Foto ohne Anmeldung), und die Timer-Leiste klingelt auch dort. |
| D116 | Eigene Leiste unten am Handy (31.12.2026, Wunsch aus der Familie): Jede Person wählt unter Einstellungen → Leiste unten für vier Plätze aus elf Zielen (Rezepte, Eingang, Einkaufsliste, Woche, Favoriten, Kategorien, Schlagworte, Kochbücher, Was kochen?, Zeitstrahl, Utensilien); **Mehr** steht immer ganz rechts. Doppelt gewählt heißt tauschen, Plätze dürfen leer bleiben. Gespeichert pro Konto in `kh_user_navigation.bar` (Migration kh0023); ohne eigene Wahl bleibt die übliche Leiste, auch die der Einfachen Ansicht. Ändert D58. |
| D117 | Wer das Rezept eingestellt hat (31.12.2026, Wunsch aus der Familie): der Vorname in Klammern hinter dem Rezeptnamen, automatisch, in der Übersicht und am Rezept; beim Prüfen steht der volle Name über „Wohin kommt das Rezept?“. Genannt wird, wer den Entwurf eingereicht hat, sonst der Besitzer des Rezepts; am Besitzer selbst ändert sich nichts, weil daran Rechte hängen. Teilen zwei den Vornamen, steht der volle Name da. Besucher mit einem Teilen-Link sehen keine Namen (D115). Die Kärtchen zeigen außerdem alle Schlagworte, und die Auswahllisten bekommen einen eigenen, immer sichtbaren Scrollbalken, weil iOS seinen nur beim Scrollen zeigt. |
| D118 | Fotos, die beim Teilen fehlen (31.12.2026): iOS setzt für ein Bild in einer Notiz ein leeres Kästchen (U+FFFC) in den Text. Kochheft nimmt es heraus, sagt in der Antwort an den Kurzbefehl und beim Prüfen, dass ein Foto fehlt, und nimmt Fotos auch für fertig gelesene Entwürfe noch an (höchstens so viele wie sonst, `KH_DRAFT_MAX_IMAGES`). Selbst holen kann Kochheft das Bild nicht: Es kommt vom iPhone gar nicht erst an. |
| D119 | Thermomix (1.1.2027): Kochheft findet Einstellungen für den Thermomix im Text der Schritte und zeigt sie mit Symbol und Wort (Zeit, Temperatur, Stufe, Linkslauf, Sanftrührstufe, Teigstufe, Mixtopf, Varoma), im Rezept, im Kochmodus, beim Drucken und im Kochbuch. Gespeichert wird weiter nur der Text, ohne neues Feld in der Datenbank; so gilt es auch für alte Rezepte. Es zählt nur als Thermomix-Rezept, wenn ein Schritt etwas nennt, das es sonst nicht gibt (Mixtopf, Linkslauf, „5 Min./…/Stufe 1“), damit alle anderen Rezepte bleiben, wie sie sind. Die Symbole sind ähnliche aus Material Design Icons, nicht die von Vorwerk, weil der Code öffentlich ist. Rezeptwelt: Schritte aus den Rezeptdaten der Seite, ohne KI. Fotos: Die KI schreibt die Zeichen als Wörter. Cookidoo nur über Screenshot oder Text, weil die Schritte dort eine Anmeldung brauchen. |
| D120 | Bilder in den Schritten (1.1.2027, Wunsch des Nutzers): Eigene Fotos oder Zeichnungen aus einer kleinen Sammlung, angehängt mit einem Knopf beim Kochen und beim Bearbeiten. Die Zeichnungen sind selbst gemacht und liegen in `frontend/kh/public/kh-steps`; ihre Dateinamen bleiben für immer, weil gespeicherte Rezepte darauf zeigen. Kochheft schlägt passende vor, hängt aber nie von sich aus eine an. Ein Bild steht als `<img>` im Text des Schritts, wie bei Mealie, ohne neues Feld in der Datenbank. Über oder unter dem Text: je Gerät, vorgegeben ist darunter. Eigene Fotos in Schritten folgen „Foto ist von uns“ (D43), im Buch und für Besucher; Zeichnungen sind immer dabei. Name und Tipp einer Zeichnung zählen nicht als Text des Schritts (keine Zutat, keine Menge, keine Zeit). Wird ein eigenes Foto entfernt, verschwindet auch die Datei. | beschlossen |
| D121 | Neuigkeiten für neue Personen und nach langer Pause (1.1.2027, Wunsch des Nutzers: „neue Personen … erst ab dann“, „ein zusammengefasster Zwischenstand“): Was jemand gesehen hat, zählt ab der ersten Anmeldung (eigenes Passwort, Willkommens-Link oder Link zum Zurücksetzen), nicht ab dem Anlegen des Kontos. Karten gibt es weiter nur für die zwei neuesten Versionen (D69). Ist die älteste ungelesene Version mehr als 30 Tage alt, kommt stattdessen eine einzige Seite (`KhNewsList.vue`): von jeder Version zuerst die wichtigste Karte, höchstens sechs Zeilen, die sich auf Tipp öffnen. Gemessen wird am Tag des Releases (`date` in `whats-new.ts`, ein Test vergleicht ihn mit dem CHANGELOG), nicht an der letzten Anmeldung: Kochheft führt nicht Buch darüber, wer wann da war, und wer angemeldet bleibt, meldet sich wochenlang nicht neu an. Nach der Einführung kommen keine Neuigkeiten, sie zeigt ja den heutigen Stand. Einführung und Neuigkeiten gehören zur Person, nicht zum einzelnen Haushaltskonto (D52); die Frage nach Unverträglichkeiten bleibt je Konto, ihre Antwort wird mitkopiert. Die Einführung bekommt „Woche planen“ statt „Kochheft einrichten“, weil die Startseite danach ohnehin nach dem Gerät fragt; die Kurzanleitung bekommt „Kochheft einstellen“. | beschlossen |
| D51 | Seitenmenü ab 840 px (15.11.2026): Am Ende steht „Mehr“. Nur dort liegen die Zusatzfunktionen, Systemprüfung, Über und die Einstellungen für Umluft, Nährwerte und Uhr; ohne den Eintrag waren sie auf iPad quer und Computer nicht erreichbar. Ergänzt D38. | beschlossen |

---

## 3. Architektur

Eine Anwendung (unser Mealie-Fork) plus ein Backup-Container; KI und Whisper sind austauschbare Zusatzdienste.

```text
Handy · iPad · Browser  (Web-App, als App installierbar)
        │
Küchenhelfer = Mealie-Fork  (Backend FastAPI · Frontend Nuxt)
  ├─ Eingang · Prüfansicht · Duplikate · Plausibilität
  ├─ Mengen: Parser · Portionsrechner · Nährwerte · Allergene · Austausch
  ├─ Kochmodus: Timer · Sprachbefehle · Offline
  ├─ Teilen und Ausgabe: Kurzbefehl · Telegram · PDF
  ├─ Betrieb: Erststart · Systemprüfung · Profile
  └─ Datenbank (SQLite; Postgres optional) + Bilder
        │
        ├─ KI-Dienst       OpenAI-kompatibel: Ollama lokal oder Gratis-Cloud
        └─ Whisper-Dienst  OpenAI-kompatibel, lokal
Backup-Container → zweiter Speicherort → Push-Meldung an Uptime Kuma
```

**Fork-Regeln**

1. Unsere Funktionen liegen in eigenen Unterordnern mit dem Kürzel `kh`; die genauen Pfade legt der Code-Rundgang in Phase 0 fest.
2. Änderungen an Mealies vorhandenem Code bleiben klein; jede trägt den Kommentar `KH: <Grund>`, damit man sie beim Upstream-Abgleich findet.
3. Upstream: Remote `upstream` zeigt auf Mealie. Sicherheitsfixes immer einzeln übernehmen (`cherry-pick`), neue Funktionen nur bei Bedarf, Abgleich alle drei Monate.
4. Entfernen in zwei Stufen: erst Oberfläche und Routen ausblenden, Datenbank-Tabellen erst später per Migration.
5. Neuer Name und neues Logo; „basiert auf Mealie“, Lizenz und Copyright bleiben; Quellcode-Link in der Oberfläche (AGPL).

---

## 4. Funktionen und Reihenfolge

Grundsatz (D13): Die Familie nutzt es so früh wie möglich; was aufeinander aufbaut, kommt nacheinander; was nur für fremde Nutzer nötig ist, kommt zum Schluss. Keine Funktion fällt weg, sie kommt nur später.

| Funktion | Priorität | Woher | Phase |
|---|---|---|---|
| Tägliche Backups mit Restore-Test und Meldung | Muss | neu (Container) | 1 |
| Erreichbarkeit von unterwegs (HTTPS, Tunnel) | Muss | neu (Betrieb) | 1 |
| Beispielrezepte (selbst geschrieben, frei lizenziert) | Kann | neu | 1 |
| Eingang: Link, Text, Foto | Muss | umbauen: Mealies Import und KI-Import liefern einen Entwurf | 2 |
| Prüfansicht mit Original daneben | Muss | neu | 2 |
| Duplikat-Warnung | Muss | neu | 2 |
| Herkunfts-Badge (Quelle, Autor, geprüft) | Soll | neu | 2 |
| Deutscher Zutaten-Parser | Muss | umbauen (Mealies Parser) | 3 |
| Portionsrechner mit Mengen im Text, drei Wege | Muss | umbauen (Mealies Skalierung) | 3 |
| Plausibilitäts-Warnungen | Soll | neu | 3 |
| Kochmodus mit klickbaren Timern, auch bei gesperrtem Handy | Soll | umbauen (Mealies Kochmodus) | 4 |
| Sprachbefehle (weiter, zurück, Timer) | Soll | neu (Vosk im Browser) | 4 |
| Bildschirm bleibt an, Offline-Rezepte | Soll | Mealie hat „Bildschirm an“, Offline neu | 4 |
| PDF-Rezeptkarte und PDF-Familienkochbuch | Soll | neu | 5 |
| Teilen per Kurzbefehl | Soll | neu | 5 |
| Umzug aus anderen Apps | Soll | Mealie (Migrationen vorhanden) + Anleitung | 5 |
| Umluft-Umrechner, Menü-Zeitplan | Kann | neu | 5 |
| Nährwerte (BLS, „ca.“) | Muss | neu | 6 |
| Allergen-Tags und Familienprofil | Soll | neu | 6 |
| Eigene Austausch-Regeln | Soll | neu | 6 |
| Eingang: Video (Whisper) | Muss | umbauen (vorhandener KI-Import) | 7 |
| Telegram-Bot | Soll | neu | 7 |
| Profile: leicht, normal, stark, lokal; Hardware-Test | Muss | neu (Konfiguration) | 7 |
| Images für amd64/arm64 pro Release, `update.sh` | Muss | neu | 1 |
| Name, Logo | Muss | neu | 8 |
| Erststart-Assistent, Systemprüfung | Soll | neu | 8 |
| Wochenplan, Einkaufsliste | Später | Mealie (vorhanden) | – |
| Notizfeld „Nächstes Mal“ | Später | Mealie-Notizen | – |

---

## 5. Phasen

Jede Phase ist erst fertig, wenn ihr „Fertig wenn“ erfüllt ist. Die Familie nutzt den Fork ab Phase 1 (v0.0); die erste Version mit Prüfansicht (v0.1) ist das Ende von Phase 2. Nach v1.0 gilt ein Feature-Stopp, damit die Pflege machbar bleibt.

**Phasen-Regeln (D15)**

1. **Release pro Phase.** Jede Phase endet mit einem Git-Tag (`v0.0`, `v0.1`, …), fertigen Images in der GitHub Container Registry, einem `CHANGELOG.md`-Eintrag und einer Kurzanleitung. Wer Tag `v0.0` installiert, hat genau die Funktionen von Phase 1, vollständig lauffähig.
2. **Phasen bauen aufeinander auf.** Ein Release enthält seine Phase und alle davor (`v0.2` = Phasen 1 bis 3). Einzelne spätere Funktionen, die schwer sind oder Daten nach außen senden (Video, Telegram, Open Food Facts), lassen sich zusätzlich per Schalter in `.env` abschalten.
3. **Additiv statt Umbau.** Neue Funktionen kommen in einen eigenen Ordner `kh/<funktion>/` (Backend und Frontend). Fertiger Code früherer Phasen wird nur für Fehlerbehebungen geändert, jeweils mit Test.
4. **Erweiterungspunkte einplanen.** Wo absehbar ist, dass spätere Phasen andocken (Hinweise in der Prüfansicht, Importwege, Anzeige von Mengen), baut die frühere Phase eine einfache Liste oder einen Einhängepunkt, in den spätere Phasen sich eintragen. Nur dort, wo dieser Plan es schon vorsieht, nichts auf Vorrat.
5. **Stabile Schnittstellen.** API-Routen, Funktionen und Datenformate früherer Phasen bleiben kompatibel. Datenbank-Migrationen sind nur additiv (neue Tabellen oder Spalten); Umbenennen oder Löschen eigener Spalten erst mit Migrationsweg und Backup.
6. **Alte Tests bleiben grün.** Die CI führt die Tests aller Phasen aus. Ein roter Test einer früheren Phase blockiert den Merge.
7. **Upgrade-Test.** Vor jedem Release: vorherigen Tag installieren, Daten anlegen, auf den neuen Tag aktualisieren, Daten prüfen.

### Phase 0 · Fork und Code-Rundgang

- [x] Mealies Code ins eigene Repo `gamingnet006/own-recipe-app` holen: Remote `upstream` auf Mealie setzen, neueste stabile Version zusammenführen (kein GitHub-Fork, damit das Repo privat bleiben kann).
- [x] Mealies `CLAUDE.md`, `README.md` und `.gitignore` unverändert übernehmen (erledigt: v3.29.0 eingespielt, `# KH`-Block angehängt; 30.10.2026 bestätigt: Claude Code lädt Mealies `CLAUDE.md` und unsere `.claude/CLAUDE.md` gemeinsam); unsere `.gitignore`-Zeilen als markierten `# KH`-Block anhängen; prüfen, dass Claude Code `.claude/CLAUDE.md` zusätzlich lädt (D17).
- [x] Fork lokal auf dem Mac in Docker bauen und starten, Mealies Tests laufen lassen (29.10.2026: Image gebaut, mit 2 CPUs/2 GB gesund nach ~33 s, ~222 MB RAM; Backend-pytest Exit 0, Frontend 602/602 Tests grün); die echten Befehle in `.claude/CLAUDE.md` unter „Befehle“ eintragen.
- [x] Einfache CI auf GitHub: Lint und Tests bei jedem Push (`kh-ci.yml` ruft Mealies Test-Workflows auf; erster Lauf 29.10.2026 grün: Frontend, Backend SQLite und Postgres; übrige Mealie-Workflows im Repo deaktiviert).
- [x] Code-Rundgang: Aufbau notieren (Backend, Frontend, Datenmodell für Rezept, Zutat und Schritt, Import, Parser, Skalierung, Kochmodus, Backups) in `docs/code-rundgang.md`.
- [x] Liste „behalten · umbauen · entfernen · neu“ und die Pfade für unsere `kh`-Ordner in `docs/code-rundgang.md`.
- [ ] Frühe Tests T6 und T8 (Abschnitt 12); die übrigen jeweils vor ihrer Phase.
- **Fertig wenn:** Der Fork läuft lokal, die Tests sind grün, CI läuft und Rundgang und Liste stehen.

### Phase 1 · Läuft bei der Familie (v0.0)

- [x] CI baut das amd64-Image pro Tag und veröffentlicht es in der GitHub Container Registry; das arm64-Image wird auf dem Mac nativ gebaut und mit einem Befehl pro Release dorthin geschoben, solange das Repo privat ist (D20). (30.10.2026: `.github/workflows/kh-release.yml` und `kh/ops/release.sh` angelegt, Tests grün. Release-Kandidat `v0.0-rc.1` veröffentlicht: `-amd64` aus der CI, `-arm64` vom Mac, Lauf 8:48 Minuten. Auf dem Mac per `update.sh` aus GHCR geladen, gestartet und wieder zurück gewechselt, Daten geprüft. 31.10.2026: Release `v0.0` veröffentlicht. Vor dem Hochladen hat die CI den Upgrade-Test von `rc.2-amd64` bestanden, das arm64-Image auf dem MacBook `upgrade_test.sh` von `rc.2-arm64` (2 Rezepte, Bild unverändert). Offen: Test auf dem Pi.)
- [ ] `docker-compose.yml` und `.env.example` (nur Platzhalter, keine echten Zugangsdaten); auf dem Pi starten. (29.10.2026: `kh/ops/docker-compose.yml` und `kh/ops/.env.example` angelegt, auf dem Mac mit 2 CPUs/2 GB gesund nach ~36 s, ~299 MB RAM; offen: Start auf dem Pi.)
- [x] `update.sh`: erst Backup, dann neue Version, Gesundheitsprüfung; bei Fehler altes Image und Datenbank zurück (D21). (30.10.2026: `kh/ops/update.sh <image>` macht Mealie-Backup, Datei-Schnappschuss der gestoppten Datenbank, Wechsel, prüft Gesundheit, laufendes Image und Rezeptzahl; bei Fehler kommen altes Image und Schnappschuss zurück. Mealies Wiederherstellen allein reicht dafür nicht, weil es eine laufende App mit derselben Datenbank-Version braucht. Tests in der CI; auf dem Mac geprüft: „läuft bereits“, Update hin und zurück, kaputte Version, die alle Rezepte löscht und abstürzt, sowie Rückfall, wenn der alte Image-Name inzwischen woanders hinzeigt.)
- [x] Upgrade-Test automatisch in der CI: vorheriges Release mit Testrezepten starten, aktualisieren, Rezepte und Bilder prüfen; ein Fehler blockiert das Release (D23). (30.10.2026: `kh/ops/upgrade_test.sh` mit selbst geschriebenen Testdaten in `kh/ops/testdata/`, eingebaut in `kh-release.yml`. Lokal geprüft: Upgrade `v0.0-rc.1` → aktueller Stand bestanden, kaputte Version richtig durchgefallen. In der CI beim Release-Kandidaten `v0.0-rc.2` bestanden: `rc.1-amd64` → `rc.2-amd64`, 2 Rezepte und Bild unverändert, erst danach veröffentlicht.)
- [x] Automatische Updates nur für stabile Releases, standardmäßig an, abschaltbar (D29). (30.10.2026: `kh/ops/auto_update.sh on|off|status|check|run` mit cron um 4 Uhr, auf macOS als LaunchAgent, weil macOS `crontab` über SSH sperrt; Release-Images tragen die Betriebsdateien unter `/app/kh-bundle`, `check_bundle.sh` prüft jedes Image vor dem Hochladen; `update.sh` erneuert nach dem Wechsel Backup-Dienst und Tunnel. Tests in der CI; auf dem MacBook echt geprüft: Versionsliste von GHCR, Herunterladen mit Wegwerf-Anmeldung, Auspacken aus einem Probe-Image, Upgrade-Test samt Backup-Dienst. 31.10.2026: auf dem Mac mini eingeschaltet (LaunchAgent, Lese-Schlüssel in der `.env`), Probelauf über launchd erfolgreich. Nach dem Release von `v0.0` meldet `auto_update.sh check` dort, dass es auf `v0.0-amd64` aktualisieren würde. Offen: der erste echte Lauf in der Nacht zum 1.11.) (1.11.2026: erster echter nächtlicher Lauf auf dem Mac mini um 04:02, auf `v0.0.2-amd64` aktualisiert, alle Rezepte da.)
- [x] Kurzanleitung „Installieren“ in der README für dieses Release. Darin auch: Anmeldung bei ghcr.io, solange die Images privat sind, und `kh/ops/auto_update.sh on` mit dem Lese-Schlüssel (`KH_REGISTRY_USER`, `KH_REGISTRY_TOKEN`) für automatische Updates (D29). Außerdem: die Ordner `data` und `backups` vor dem ersten Start anlegen (Colima unter macOS 12 kann sie nicht selbst anlegen), und Hintergrund-Jobs auf macOS brauchen `/usr/local/bin` im PATH. (31.10.2026: in `docs/kh/README.md` auf Deutsch und Englisch; `kh/ops/install.sh` fragt Backup-Ort (D32) und Adresse, schreibt die `.env`, startet und legt den Backup-Schlüssel an. Auf dem MacBook streng nach Anleitung in einen leeren Ordner installiert: Betriebsdateien aus dem Image, `install.sh`, Backup klappt. Der Test fand einen Fehler, behoben: `up --build backup` baute auch das Mealie-Image. Der Pi-Test folgt (D30).)
- [x] Nicht benötigte Mealie-Teile in Oberfläche und Routen ausblenden (Stufe 1 der Fork-Regeln). (31.10.2026: Teilen-Links standardmäßig aus (`KH_SHARE_LINKS`), Ankündigungen für neue Gruppen aus, Explore-Seiten gesperrt, solange Gruppe und Haushalt privat sind; `tunnel.sh on` geht nur noch mit privaten Gruppen und Haushalten online. Eigener Code in `mealie/kh/` und im Nuxt-Layer `frontend/kh/` (D26). Im Browser auf dem MacBook geprüft: Rezeptmenü ohne „Teilen“, mit `KH_SHARE_LINKS=true` wieder da, Download klappt. Beim Prüfen fiel auf: Gruppe und Haushalt der Familie waren öffentlich, neue Rezepte wären ohne Anmeldung lesbar gewesen. Über Mealies Einstellungen auf privat gestellt, Ankündigungen aus; von außen geprüft: 404.)
- [x] Backup-Container über Mealies Backup-Schnittstelle (erstellen, an den zweiten Ort kopieren; `restore.sh` nutzt Mealies Wiederherstellen): täglich, Aufbewahrung, Push-Meldung an Uptime Kuma, Restore-Test-Skript. Admin-Zugang nur als Platzhalter in `.env.example` (D21). (29.10.2026: `kh/ops/backup/` mit `backup.sh`, `restore.sh`, Zeitplan per cron, Aufbewahrung, Uptime-Kuma-Meldung; Tests in der CI; auf dem Mac Backup und Wiederherstellen eines Testrezepts geprüft. 31.10.2026: Backup vom Mac mini auf dem MacBook wiederhergestellt, Rezepte, Konten und Gruppe stimmen überein; Push-Adressen aus Uptime Kuma dürfen mit der Beispiel-Abfrage eingefügt werden. `kh/ops/restore_test.sh` spielt ein Backup mit `restore.sh` in eine Wegwerf-Installation ein und vergleicht Rezepte und Dateien; auf MacBook und Mac mini bestanden. 31.10.2026: Kopie auf einen USB-Stick mit `kh/ops/backup_copy.sh`, wahlweise mit Passwort verschlüsselt (D32, D33); Tests in der CI, auch Ver- und Entschlüsseln mit echtem age im Backup-Image. Am Mac mini eingerichtet, erste Kopie geprüft. Meldungen an Uptime Kuma auf dem Mac mini eingerichtet und getestet: Backup und Stick-Kopie melden an einen Monitor, das Update an einen zweiten. 23.12.2026: Zeitplan für den Restore-Test (D114).)
- [x] HTTPS und Tunnel für den Zugriff von unterwegs (gratis, ohne offene Ports; D14). Selbstregistrierung bleibt aus (`ALLOW_SIGNUP=false`, Mealie-Standard); der Tunnel-Anbieter steht in „Was geht wohin“ (D22). (30.10.2026: Cloudflare Tunnel als Dienst `tunnel` in `kh/ops/docker-compose.yml`, `kh/ops/tunnel.sh on|off|status` mit Sicherheitsprüfung, Tests in der CI. Auf dem Mac geprüft: Die Sperre greift beim Standard-Konto, ein ungültiger Schlüssel wird abgelehnt, „Beenden“ im Desktop-Skript schaltet den Tunnel mit ab. Tunnel in Cloudflare angelegt, Admin-E-Mail und -Passwort geändert; seit 30.10. läuft Küchenhelfer samt Tunnel auf dem Mac mini (D28), Probe-Backup dort ok. Route in Cloudflare angelegt: `https://kochbuch.example.org` antwortet über den Tunnel (HTTP 200, gültiges Zertifikat). Vom Handy über Mobilfunk erreichbar (30.10.2026). Der Umzug auf den Pi folgt mit der Pi-Aufgabe, D27.)
- [ ] Familienkonten anlegen, Beispielrezepte als Startdaten. (31.10.2026: keine Beispielrezepte, Konten per Einladungslink (D31); Anleitung in `docs/kh/familienkonten.md`. Auf der MacBook-Kopie geprüft: Registrierung per Link klappt trotz `ALLOW_SIGNUP=false`, jeder Link gilt einmal, eingeladene Konten haben keine Admin- oder Verwaltungsrechte. Offen: Konten der Familie anlegen.)
- [x] `THIRD_PARTY_NOTICES.md` und `CHANGELOG.md`. (30.10.2026: `docs/kh/CHANGELOG.md` angelegt, wegen D17 nicht im Hauptordner; `release.sh` verlangt pro Version einen Abschnitt. 31.10.2026: `docs/kh/THIRD_PARTY_NOTICES.md` mit Lizenzen, an der Quelle geprüft: GitHub und Paketangaben in den Images.)
- **Fertig wenn:** Die Familie trägt von unterwegs Rezepte ein, ein Backup ist auf einem zweiten Gerät wiederhergestellt und Release `v0.0` lässt sich nur mit der Kurzanleitung auf einem frischen Pi installieren.

### Phase 2 · Eingang, Prüfen, Duplikate (v0.1)

- [x] Entwürfe in einer eigenen `kh`-Tabelle samt Original; erst die Freigabe legt über Mealies vorhandenen Weg ein normales Rezept an und verknüpft das Original. Mealie selbst muss keine Entwürfe ausfiltern (D18, beantwortet T6). (31.10.2026: Tabelle `kh_drafts` auf eigenem Alembic-Zweig `kh`, Übernehmen über `RecipeService.create_one`, Herkunft über `recipe_id`; Backups stellen Entwürfe vollständig wieder her, 1.11.2026.)
- [x] KI-Anbindung über Mealies KI-Anbieter-Verwaltung (Ollama auf dem Mac oder eigener Key, D6, D25). (1.11.2026: Google Gemini mit Gratis-Schlüssel statt Ollama, D34, D35, D36; Probelauf vom iPhone über Tailscale ok.)
- [ ] Erweiterungspunkte für spätere Phasen: Liste der Prüfungen und Hinweise in der Prüfansicht, Liste der Importwege (Phasen-Regel 4). (Teilweise, Review 1.11.2026: Hinweise sind eine Liste mit `kind`, die Oberfläche zeigt neue Arten ohne Umbau. Prüfungen und Eingänge werden zu Listen, sobald die erste spätere Phase andockt.)
- [x] Eingang: Link (vorhandener Scraper), Text, Foto oder Screenshot, Ergebnis immer als Entwurf. (Mealies Import-Seiten führen auf den Eingang; im Probelauf 1.11.2026 Link, Text, Foto und Screenshot ok.)
- [x] Original mitspeichern: Foto, Beschreibung, Quelle, Autor, Datum, KI-Modell. (Originalfotos, Text oder Link, wer, wann und KI-Modell; am Rezept als Abzeichen mit „Original ansehen“.)
- [x] Prüfansicht wie im Mockup (Screen 2): Original und Ergebnis, Hinweise oben, Speichern, Verwerfen, Bearbeiten. (Am Handy untereinander, ab iPad-Breite nebeneinander; Portionen und Portionsangabe eintragbar.)
- [x] Duplikat-Check: normalisierter Link, Titel- und Zutaten-Ähnlichkeit; nur warnen, nie automatisch löschen. (Gleicher Link, ähnlicher Titel, gleiche Zutaten; beim Übernehmen erneut geprüft.)
- [x] Herkunfts-Badge in der Rezeptansicht.
- [x] Sicherheit beim Abrufen: private Adressbereiche sperren, Größe und Zeit begrenzen, KI-Antworten nur nach festem Schema, Ausgaben escapen. (Mealies sicherer Abruf, KI-Antworten nur nach Schema, Ausgaben maskiert, nur http(s)-Links klickbar.)
- **Fertig wenn:** Ein Foto eines handgeschriebenen Rezepts landet als Entwurf in der Prüfansicht, die Testfälle (ohne Video) ergeben prüfbare Entwürfe, nichts wird ohne Freigabe gespeichert und die Duplikat-Testfälle schlagen an. Danach Release v0.1. (1.11.2026: erfüllt. `v0.1` ist mit beiden Images veröffentlicht, Upgrade-Test von `v0.0.2` und CI auf SQLite und Postgres grün. Am selben Tag folgte `v0.1.1` (Teilen per Kurzbefehl, D37), Upgrade-Test von `v0.1` grün; der Mac mini geht in der Nacht auf den 2.11. von `v0.0.2` direkt auf `v0.1.1`.)
- **Danach** (Wünsche aus dem Probelauf, 1.11.2026):
  - [x] Design und Funktionen durchsehen: Vorschläge mit Mockups zum Abstimmen, bevor Code entsteht; nach `v0.1`, vor Phase 3. (1.11.2026: Look „Salbei“ gewählt, Leiste unten, eigene Rezeptseite; D38.)
  - [x] Oberfläche nach D38 umsetzen: `v0.1.2` Rahmen, `v0.1.3` Rezeptseite. (8.11.2026: beides ausgeliefert mit `v0.2`, ohne eigene Releases.)
  - [x] Rezeptsprache in der App einstellbar (Admin-Einstellung statt `KH_RECIPE_LANGUAGE` in `.env`, D36). (17.12.2026: folgt der Sprache aus dem Einrichtungsassistenten; `KH_RECIPE_LANGUAGE` geht weiter vor, etwa für Französisch.)
  - [x] Fremdsprachige Seiten mit Rezeptdaten übersetzen; kostet eine KI-Anfrage je Link. (18.12.2026: D113, veröffentlicht mit v1.17.)
  - [x] Zweiter KI-Anbieter als Ausweichweg, wenn das Gratis-Kontingent aufgebraucht ist (Spezifikation „Später“). (4.11.2026: durch die Prio-Liste mit beliebig vielen Anbietern und der Glocke, D39.)

### Phase 3 · Mengen (v0.2)

- [x] `parse_ingredient()` für deutsche Angaben (½, 1 1/2, Bereiche, EL, TL, Prise, Bund, Pck., Stück) mit Tests; ersetzt oder ergänzt Mealies Parser.
- [x] Mengen im Schritttext: Der Text bleibt unverändert; eine `kh`-Nebentabelle merkt sich Stelle, Zutat und optionalen Bruchteil, aufbauend auf Mealies `ingredient_references`. `link_quantities()` beim Import; Verknüpfen und Lösen in der Prüfansicht; nach einer Textänderung werden die Stellen neu geprüft (D19).
- [x] Portionsrechner mit drei Wegen (Portionen, „Ich habe nur …“, Backform) und einer einzigen Anzeige-Funktion `format_amount()` für alle Ansichten.
- [x] Zeiten bleiben fest; Hinweis bei Faktor über 2 oder unter 0,5.
- [x] Plausibilitäts-Warnungen in der Prüfansicht: Mengen, Zeiten, Temperaturen, Zutat ohne Schritt, umgerechnete Einheiten (nutzt den Parser).
- **Fertig wenn:** Die Mengen-Testfälle (Abschnitt 7) bestehen und die Plausibilitäts-Testfälle schlagen an.

### Phase 4 · Kochmodus (v0.3)

- [x] Zeiten im Schritttext erkennen und anklickbar machen (auch „20–30 Min.“ und „eine halbe Stunde“).
- [x] Mengen neben Zutaten im Schritttext: Nennt ein Schritt eine Zutat ohne Menge („die Butter schmelzen“), steht ihre Menge passend zum gewählten Faktor dabei, etwa „die Butter (200 g) schmelzen“. Der Text bleibt unverändert; die Darstellung wird vor dem Bau abgestimmt (D41).
- [x] Timer bei gesperrtem Handy nach dem Ergebnis von T1: Kurzbefehl mit echtem Uhr-Timer, Server-Timer mit Push, Bildschirm anlassen.
- [x] Große Tasten und Wischen für Weiter und Zurück (D42).
- [x] Sprachbefehle mit Vosk im Browser als Test-Schalter „Sprachbefehle (Test)“ (Zusatzfunktion `voice`, standardmäßig aus; Modell im Image; Code: `KhCookVoice.vue`, `use-kh-voice.ts`, `lib/voice.ts`); ob es am iPhone klappt, zeigt T2 (D42, D45).
- [x] Offline-Rezepte: die letzten 30 geöffneten (Web-App, dafür ist HTTPS nötig; steht seit Phase 1; D42).
- **Fertig wenn:** Auf dem iPhone klingelt ein Timer bei gesperrtem Handy, und die Tasten führen durch die Schritte; „weiter“ per Sprache folgt mit `v0.3.1`.

### Phase 5 · Familienkochbuch und Teilen (v0.4)

- [x] PDF: Rezeptkarte und Familienkochbuch mit Buch-Editor und Vorschau (Auswahl, Inhaltsverzeichnis, Systemschrift, nur eigene Fotos; D43).
- [x] Kurzbefehl für das Teilen-Menü mit einem widerrufbaren Token pro Gerät. (1.11.2026: vorgezogen in `v0.1.1`, D35, D37.)
- [x] Umzug: Anleitung für Mealies Migrationen, danach Duplikat-Scan.
- [x] Umluft-Umrechner (D43); Menü-Zeitplan später, sobald ihn jemand vermisst.
- **Fertig wenn:** Ein Link über das Teilen-Menü landet als Entwurf in der Prüfansicht und ein Kochbuch mit 10 Rezepten ist als PDF druckbar.

### Phase 6 · Nährwerte und Allergene (v0.5)

- [x] Nährwerte: BLS lokal (nach T5), Open Food Facts optional und später; Zuordnung bestätigen und merken; Standardgewichte; Anzeige „ca.“.
- [x] Allergen-Tags: feste Regeln für die 14 EU-Hauptallergene, KI nur als Vorschlag, Familienprofil als Warnung, Hinweis „ohne Gewähr“.
- [x] Austausch-Regeln: Standardliste plus eigene Regeln; danach Allergen-Check neu; als Variante speichern, nie das Original überschreiben.
- **Fertig wenn:** Jeder Allergen-Tag und Nährwert ist auf eine Zutat rückführbar und die Allergen-Testfälle (Abschnitt 7) bestehen.

### Phase 7 · Video, Bots und schwere KI (v0.6)

- [x] Whisper-Dienst (OpenAI-kompatibel, lokal) nach T3. (8.11.2026: P7.3 im Paket v0.5; Dienst `whisper` im Profil `whisper`, Image `ghcr.io/speaches-ai/speaches:0.8.3-cpu` (MIT, amd64 und arm64); eigene Audio- und Videodateien werden im Hintergrund transkribiert, Tests mit Fake-Transport; Pi-Probelauf steht noch aus.)
- [x] Eingang Video (Teil erledigt, 8.11.2026, P7.2; Rest ist P7.3 Whisper für eigene Dateien): Weg nach T4/D5 ohne Download: Videolinks werden nicht abgerufen, Beschreibung oder Screenshot machen den Entwurf, der Link bleibt Quelle; Mealies yt-dlp ist entfernt (8.11.2026, P7.2; ein Whisper-Weg für eigene Dateien ist P7.3). (Rest erledigt: Whisper für eigene Dateien 8.11.2026, P7.3; Anschluss für einen eigenen Video-Helfer D103.)
- [x] Telegram-Bot (holt Nachrichten selbst ab, nur erlaubte IDs). (8.11.2026: P7.1 im Paket v0.5; Dienst `telegram` im Profil `telegram`, Tests mit aufgezeichnetem HTTP; Pi-Probelauf und Telegram-Probe von Hand stehen noch aus.)
- [x] Profile `leicht`, `normal`, `stark`, `lokal` und Hardware-Test (1 Minute Audio messen, Profil vorschlagen). (8.11.2026: P7.4 im Paket v0.5; `KH_PROFILE` setzt das Whisper-Modell, `kh/ops/hardware_test.sh` misst und schlägt vor; Messung auf dem echten Pi steht noch aus.)
- **Fertig wenn:** Ein Reel-Link über das Teilen-Menü oder Telegram landet als Entwurf in der Prüfansicht und das Profil `leicht` läuft auf dem Pi.

### Phase 8 · Betrieb und Veröffentlichung (v1.0)

- [x] Neuer Name und Logo (nach T7); Mealie-Hinweis, Lizenz und Quellcode-Link in der Oberfläche. (Kochheft/Cookbook, Quellcode-Link unter Mehr → Über, D95.)
- [x] Erststart-Assistent (Hardware-Test, Profil, KI-Anbindung, Backup-Test) und Systemprüfung. (Einrichtung D83 mit KI-Schritt und Seite „Prüfen“; Hardware-Test und Profil mit `kh/ops/hardware_test.sh`, Backup-Test mit `kh/ops/restore_test.sh`.)
- [x] Häkchen „Automatische Updates“ in den Admin-Einstellungen; schaltet `KH_AUTO_UPDATE` (D29). (Seit v0.5 unter Admin → Website-Einstellungen, D45; ab 25.11.2026 auch unter Einstellungen → Familie & Verwaltung.)
- [ ] Nicht benötigte Mealie-Tabellen per Migration entfernen (Stufe 2 der Fork-Regeln).
- [x] README mit „Was geht wohin“ (Abschnitt 8), Installationsanleitung Deutsch und Englisch, Wartungs-Checkliste. (D45; Deutsch und Englisch in `docs/kh/README.md`.)
- [x] Rechts-Checkliste (Abschnitt 9), Lizenz-Scan, Name geprüft. (`docs/kh/RECHT.md`, `kh/ops/license_scan.sh` in der CI, Name geprüft mit T7.)
- [x] Ein gemeinsamer Image-Tag für amd64 und arm64, sobald die CI beide Architekturen selbst baut (öffentliches Repo, D20). Erledigt 25.11.2026: `kh-release.yml` baut beide Architekturen (arm64 auf `ubuntu-24.04-arm`, braucht das öffentliche Repo) und setzt `vX.Y`; `release.sh` baut nichts mehr auf dem Mac.
- [x] Release `v1.0`, Issue-Vorlagen. (25.11.2026; `.github/ISSUE_TEMPLATE/kh-fehler.yml` und `kh-idee.yml`.)
- **Fertig wenn:** Eine fremde Person installiert es nur mit dem README auf einem frischen Raspberry Pi.

**Später:** Wochenplan und Einkaufsliste (in Mealie vorhanden, nur aufräumen) · Notizfeld „Nächstes Mal“ · Desktop-App.

### Wünsche nach v1.2 (gesammelt am 18.11.2026)

Erste Antwort auf „Was muss noch gemacht werden?“. In Arbeit für v1.3:

- [x] Konten ohne E-Mail, eigenes Passwort beim ersten Anmelden, Willkommens- und Bestätigungs-Mail (D53).
- [x] Kommentare unter jedem Rezept (D54).
- [x] Portionen: Überschriften wie „Zutaten für 6 Portionen“ rechnen mit, „2 Eigelbe“ und „2 Eiweiß“ wachsen mit den Eiern.
- [x] Neues Rezept prüfen: in der Vorschau auf Titel, Zutat oder Schritt tippen und gleich dort ändern, ein Knopf „Übernehmen“ (D55).
- [x] Neues Rezept prüfen: gleich fragen, in welche Kategorie und welches Kochbuch es kommt; „Nein“, eines aus der Liste oder unten „+ Neu“ (gehört zu D55).
- [x] Chefkoch-Import: Mengen und Zutaten in den Schritten (z. B. Milch) werden nicht erkannt.
- [x] Kochmodus: nach dem letzten Schritt beginnt er beim nächsten Mal wieder vorn statt am Ende.
- [x] Kochmodus: am Ende „Fertig“ und „Fertig, als gekocht markieren“, statt über das Drei-Punkte-Menü.

Ideen, umgesetzt am 19.11.2026 (D56–D59):

- [x] Einkaufsliste an eine andere App schicken (wie Bring!): wie das geht, ohne Abo und ohne fremde Konten, erst prüfen.
- [x] Teilen-Kurzbefehl „In Kochheft importieren“ aus jeder App (z. B. Notizen): öffnet Kochheft mit dem Text; wer nicht angemeldet ist, meldet sich an und landet danach automatisch beim Import.
- [x] Kurze Einführung beim ersten Anmelden: Der Admin setzt beim Anlegen eines Kontos den Haken „Mit Einführung“; die Person wird dann Schritt für Schritt durch die App geführt, unten links „Überspringen“.
- [x] Eigene Seitenleiste pro Person: unter Mehr bei jeder Funktion ein Haken „in der Seitenleiste“. Standard wie heute; ohne Haken steht die Funktion nur unter Mehr.


### v1.5 (24./25.11.2026)

- [x] Siri mit ganzen Sätzen, mehreren Läden und Zahlwörtern (D89).
- [x] Kochheft komplett auf Englisch als „Cookbook“, auch Serverantworten, Mails, Startdaten und Nährwertwissen (D90).
- [x] Schlagworte mit 24 Start-Schlagworten und Vorschlägen (D91).
- [x] Einstellungsseite, Kontoarten, Frage nach Unverträglichkeiten, Gruppe „Stöbern“ (D92).
- [x] Akzentfarben (D93) und Offline für alle (D94).
- [x] Sicherheits-, KI- und Code-Prüfung, Browser-Test einer frischen Installation auf Deutsch und Englisch; Release v1.5, Mac mini aktualisiert, Backup und Restore-Test bestanden.
- [x] Repo für die Veröffentlichung vorbereitet (D95).
- [x] Repo öffentlich (25.11.2026), Secret Scanning, Push Protection, Dependabot-Warnungen und private Sicherheitsmeldungen an. Das Paket auf ghcr.io bleibt privat: ältere Images enthalten noch persönliche Daten aus der Zeit vor der Bereinigung.
- [x] Englische Kurzbefehle als iCloud-Links in `KH_*_SHORTCUT_URL_EN` eingetragen (25.11.2026; vom Besitzer aus den deutschen dupliziert, ohne Schlüssel und Adresse). Kommt mit dem nächsten Release.

### v1.6 bis v1.8 (25.–29.11.2026)

- [x] v1.6: ein Image für alle Geräte, automatische Updates in den Einstellungen, schnellere Allergen-Hinweise, GitHub-Releases mit „Kurz gesagt“.
- [x] v1.7: Zutaten in zwei Spalten mit Abschnitten, Fotos groß, Einheiten kurz oder lang, Kochbücher (D96), weniger falsche Hinweise, Notizen-Import mit Ordnern und Fotos.
- [x] v1.8: Fehler und Tipps melden, „An die Entwickler“ über GitHub (D97).

### v1.9 (veröffentlicht 29.11.2026; Videolinks kommen in v1.10)

- [x] **Kochbuch-Editor** (D99) nach dem Mock-up v2.3 (https://claude.ai/artifact/3NqTbqSxHuYTWqtpWaYDJi, vom Nutzer übernommen): Format A4/A5/Quadrat/eigene Maße, hoch oder quer; Aufbau als Standard und pro Rezept (Foto links und Rezept rechts, Foto oben, nur Text); eigene Kapitel mit Kapitelseite und eigenem Bild; „+ Rezept hinzufügen“ mit Suche nach dem Titel (das Rezept steht danach auch im Kochbuch); Deckblatt mit Rezeptfoto oder eigenem Bild, Vorwort; Rückseite mit eigenem Bild und Text. Passend für Handy, iPad hoch und quer und Mac. Offen: wofür das Buch vor allem ist (zu Hause drucken, Fotobuch-Dienst, Tablet), davon hängt ab, ob das PDF über den Druckdialog oder millimetergenau erzeugt wird. Baut auf D43 auf.
- [→] **Videolinks**: recherchiert am 30.11.2026, geht in v1.10 (siehe Roadmap).
- [x] **Warten auf KI-Kontingent** (D98, v1.8.1).
- [x] Am 02.12.2026 die Ausnahme `exclude-newer-package` für pypdf aus `pyproject.toml` genommen (pypdf 7.2.0 kam auf Wunsch vor Ablauf der 5-Tage-Wartefrist); authlib 1.9.9 und pypdf 7.2.0 sind drin.
- [x] **PDF vom Server** (D100), **Doppelseite groß ansehen** in der Vorschau, **Alle ohne Hinweise übernehmen** im Eingang.

### Roadmap (Stand 01.12.2026, vom Nutzer übernommen)

**Jetzt, ohne Release**
- [ ] Notizen-Import am MacBook (Nutzer), danach im Eingang „Alle ohne Hinweise übernehmen“.
- [ ] Kochbuch-PDF einmal am iPad herunterladen und ansehen (Nutzer).
- [x] Am 02.12.2026 die pypdf-Ausnahme entfernt (siehe oben).

**Sicherheits-Prüfung nach WEB-STANDARDS (02.12.2026, D101, vom Nutzer freigegeben)**
- [x] 1. `docs/kh/WEB-STANDARDS.md` ohne Namen und Server-Beschreibung auf GitHub, mit Hinweis, was für Kochheft gilt.
- [x] 2. Kurzer Verweis in `.claude/CLAUDE.md` statt Teil A zu kopieren.
- [x] 3. Sicherheits-Header (nosniff, Referrer-Policy, kein Einbetten, Permissions-Policy, HSTS) und „nicht in Suchmaschinen“ (noindex, `robots.txt`); eine strenge CSP später einzeln.
- [x] 4. API-Doku (`/docs`, `/openapi.json`) in Produktion aus.
- [x] 5. Anmeldung: Bremse je Absender-IP für Login und „Passwort vergessen“, Kontosperre 1 statt 24 Stunden.
- [x] 6. Passwort mindestens 8 und höchstens 72 Zeichen, auch beim Zurücksetzen und bei vom Admin angelegten Konten.
- [x] 7. Upload-Grenze 1 GB → 100 MB.
- [x] 8. Test: gespeicherte Fotos ohne GPS-Ort.
- [x] 9. Vorschaubild für Link-Vorschauen nicht mehr von GitHub.
- [x] 10. Frontend-Build-Werkzeuge aktualisieren (cross-spawn, minimatch, ws, terser, node-forge, tar, nuxt nach Prüfung); nur Build, nicht in der App.
- [x] 11. Wartefrist für neue Frontend-Pakete (5 Tage wie Python).
- [x] 12. Workflows: Aktionen per Commit-SHA, Rechte minimal, Test-Images mit fester Version.
- [x] 13. Backup-Image mit festem Digest.
- [x] 14. `kh/ops/.env.pre-update` auf dem MacBook gelöscht (02.12.2026, auf ausdrücklichen Wunsch).
- [x] 15. Umzug des Mac mini auf Ubuntu Server 24.04 LTS (02.12.2026 erledigt, Benutzer `homelab`, Stromausfall-Test bestanden). Befunde: `tunnel.sh on` wartete nicht auf ein bereites Kochheft (behoben in v1.9.1); Host-Jobs lösen `uptime-kuma` in `KH_BACKUP_PUSH_URL` nicht auf (auf dem Mini per `/etc/hosts` gelöst); Ubuntu-Installer: `admin` ist reserviert, Zeitzone steht auf UTC.
- [x] 16. Echter Restore-Test mit dem aktuellen Backup auf dem Mini (02.12.2026 bestanden).
- [x] 17. Entfällt durch den Umzug (02.12.2026). Übergangsweise auf macOS: Firewall an, SSH nur mit Schlüssel (Nutzer, mit Admin-Passwort).
- [x] 18. Port 9091 nur noch lokal (`KH_BIND=127.0.0.1`); alle Geräte nutzen den Tunnel-Link, auch das MacBook. Seit 30.12.2026 auf Wunsch des Nutzers wieder auch im Heimnetz (`KH_BIND=0.0.0.0`), damit es ohne Internet geht; der Tunnel-Link bleibt der normale Weg.
- [x] 19. Docker-Logs begrenzen.
- [x] 20. USB-Backup verschlüsselt (02.12.2026, Passwort beim Nutzer).
- [x] 21. Uptime Kuma: Alarm per E-Mail statt ntfy (02.12.2026, vom Nutzer eingerichtet; Monitor auf den Tunnel-Link).
- [x] 22. Satz „Privates Familien-Kochbuch“ auf der Anmeldeseite, README-Hinweis für Installationen mit Fremden.
- [x] 23. Bot-Schutz: allgemeine Bremse je Absender-IP für alle Anfragen in der App; dazu Cloudflare-Regeln (KI-Crawler sperren, Rate-Limit auf die Anmeldung; kein „Bot Fight Mode“, er bräche die Kurzbefehle) als Schritte für den Nutzer.
- [x] **Entschieden (Nutzer, 05.12.2026): Gemini bleibt wie bisher.** Frühere offene Frage Gemini in der EU: Googles Gemini-Bedingungen (gültig seit 23.03.2026) erlauben für API-Clients mit Nutzern im EWR nur bezahlte Dienste. Wege: weiter wie bisher, Gemini bezahlt (wenige Cent im Monat, bricht „Kosten 0 €“) oder andere freie Anbieter bzw. lokale KI prüfen. Unabhängig davon: Der Hinweis „im Gratis-Angebot darf Google die Daten nutzen“ stimmt für Nutzer im EWR nicht (dort gelten die Datenregeln der bezahlten Dienste) und wird in App und README korrigiert.

**v1.10: Videolinks**
- [x] **Regelbasierter Rezept-Leser für Beschreibungen** (Nutzer 06.12.2026; gebaut 15.12.2026 als D106, nur für sauber gegliederte Texte): Beschreibungen von Videos und geteilter Text werden zuerst ohne KI gelesen (Überschriften, Mengenzeilen mit `mealie/kh/amounts/parse.py`, nummerierte Schritte); nur wenn daraus kein brauchbares Rezept wird, fragt Kochheft die KI.
- [x] **YouTube:** (umgesetzt in v1.14 als D111) Titel und Beschreibung über die offizielle YouTube Data API v3 (`videos.list`, eigener kostenloser Google-Cloud-Schlüssel, 1 Einheit je Abruf, 10.000 am Tag; Daten höchstens 30 Tage zwischenspeichern). Steht das Rezept in der Beschreibung, wird es ein Entwurf.
- [x] **Eigener Video-Helfer (D103):** Anschluss in Kochheft, standardmäßig aus (`KH_VIDEO_HELPER_URL`, `KH_VIDEO_HELPER_TOKEN`); Beschreibung als Text in den Entwurf, ohne Rezept darin und mit Whisper auch der Ton. Der Helfer selbst ist nicht Teil von Kochheft. Gebaut 06.12.2026, veröffentlicht mit v1.10 (06.12.2026); Video-Helfer läuft auf dem Mac mini (privates Repo, Tag v1.0).
- [x] **v1.10.1 und v1.10.2 (06.12.2026, D104):** KI zuerst, Banner ohne Schritte, zurück zum Entwurf, Teilmengen und „alle/restliche Zutaten“ beim Abruf berechnet (auch für selbst geschriebene und geänderte Rezepte), Zeilen mit Zweck, Knöpfe im Editor aus einem Entwurf, Musik läuft weiter. Auf dem Mac mini live. Kleine Reste: Mealies schwebender Speichern-Knopf überdeckt im Editor bei 375 px den Schalter „Bildschirm nicht abschalten“; „Schritte eintragen“ legt einen leeren Schritt an.
- [ ] **TikTok, Instagram, Facebook (ohne eigenen Helfer):** keine erlaubte automatische Quelle (oEmbed liefert keinen Beschreibungstext, Meta erlaubt es nur zum Anzeigen, Auslesen der Seiten verbieten die Bedingungen). Der Entwurf erklärt, wie es geht: Beschreibung kopieren und als Text teilen oder Screenshot; der Link bleibt als Quelle.
- Später möglich: Gemini liest das Gesprochene eines öffentlichen YouTube-Videos (Vorschau-Funktion, nur über Geminis eigene Schnittstelle, 8 Stunden Video am Tag frei); hängt an der Gemini-Entscheidung oben.

**v1.11: Schriftarten** (aus v1.10 verschoben, Nutzer 06.12.2026)
- [x] **Schriftarten im Kochbuch-Editor (D105):** Auswahl aus einigen freien Schriften (OFL oder Apache), mitgeliefert in App und Image, im Browser und im Server-PDF gleich; nie von Google Fonts nachladen. Erledigt 15.12.2026: Modern, Klassisch, Rund, Handschrift.
- [x] **Kochmodus: Einheit ohne Gruppen-Einheit** (Nutzer 15.12.2026): „1 Würfel Hefe“ hieß „Würfel“, darum fehlte die Hefe bei „Die Hefe in der Milch auflösen“ unter „Du brauchst“. Einheitswörter, die Kochheft einer Gruppe hinzufügt, gelten jetzt auch ohne die Einheit in der Gruppe.
- [x] **Backup-Dienst: Sicherheitsupdates des Grundsystems** (Nutzer 15.12.2026): `apk upgrade` beim Bauen, damit das festgelegte Alpine-Abbild seine Paket-Fixes bekommt (OpenSSL, zlib, busybox).

**v1.12: Rezept-Leser ohne KI** (Nutzer 15.12.2026)
- [x] **Regel-Leser zuerst (D106):** sauber gegliederte Texte ohne KI, „Mit KI neu lesen“ auf der Prüfseite.
- [x] **Nächtliche Aufgaben warten aufeinander** (Nutzer 15.12.2026, Rest aus dem Audit 2026-11): gemeinsame Nachtsperre in `kh/ops/nightly_job.sh` für USB-Kopie (3:45), Cloud-Backup (3:50) und Auto-Update (4:00); jede wartet außerdem auf ein laufendes Backup (Markierung `.backup-running` von `backup.sh`). Nach 60 Minuten Warten fällt die Aufgabe diese Nacht aus und meldet es. Allergen-Hinweise: seit v1.6 nur Zutatenzeilen und Regeln je Zeile zwischengespeichert; ein Ergebnis-Cache erst ab etwa 5.000 Rezepten, bewusst nicht gebaut.

**v1.13: KI-Herkunft und lokale KI** (Nutzer 16.12.2026)
- [x] **Wer hat gelesen? und „Lokale KI hinzufügen“ (D107):** Zeile auf der Prüfseite, Abschnitt in den KI-Einstellungen.
**v1.14: Erklären, Kochmodus, Druck, mehrere Rezepte, YouTube** (Nutzer 17.12.2026; eine Version, vor dem Release fragen)
- [x] **Einführung neu, Kurzanleitung, alte Karten weg (D109).**
- [x] **Größere Schrift im Kochmodus** als eigene Einstellung.
- [x] **Druckerei-PDF:** 3 mm Beschnitt und Schnittmarken für Fotobuch- und Druckdienste. Ein Häkchen unter „Als PDF herunterladen“, nur für diesen Download; WeasyPrint setzt Endformat (TrimBox) und Beschnitt (BleedBox).
- [x] **Mehrere Rezepte aus einem Link** (D110).
- [x] **YouTube:** Titel und Beschreibung über die offizielle YouTube Data API v3 (D111).
- [x] **Automatischer Klicktest** der wichtigsten Wege in der CI: Job `e2e` in `kh-ci.yml` baut das Image, startet es frisch und klickt mit Playwright (Chromium) durch `tests/e2e/kh-main-flows.spec.ts`: erste Anmeldung mit Einrichtung, Einführung und Fragen; Text mit zwei Gerichten → zwei Entwürfe → Rezept; Kochmodus; Einkaufsliste; Kochbuch-PDF mit Beschnitt. Fand gleich einen Fehler: Einführung überspringen schickte zwei Anfragen gleichzeitig, eine scheiterte (behoben).

**Nach v1.15** (Nutzer 17.12.2026: „Erst den Rezept-Link, dann die Einfügen-Knöpfe“; veröffentlicht mit v1.16 am 17.12.2026)
- [x] **Rezept-Link aus der Videobeschreibung** (D112).
- [x] **Einfügen-Knöpfe und Aufnahme im Eingang:** „Einfügen“ bei Link und Text, Foto aus der Zwischenablage, bei Audio/Video direkt aufnehmen (Dateien aus der Zwischenablage gibt der Browser nicht her).

**v1.18: Sicherheits- und Fehler-Update** (Nutzer 23.12.2026: „behebe bitte einmal alle Fehler und die Sachen, die du hinzufügen würdest“; eine Version, veröffentlicht am 24.12.2026)
- [x] **Alle Befunde der Prüfung vom 23.12.2026** repariert: Allergene, Mengen, Einkaufsliste, Kochbuch und Planer, Eingang und KI-Liste, Konten und Mitteilungen, Backup-Alarm und Update; Einzelheiten im CHANGELOG.
- [x] **Restore-Test einmal im Monat** (D114), **QR-Code im gedruckten Kochbuch** (D115), **neue Artikel ohne Netz eintippen**, **Namen für alle Symbol-Knöpfe** (VoiceOver).
- [x] **Typprüfung bei jedem Push:** Job „KH type check“; unsere Dateien fehlerfrei, Mealies bekannte Fehler gezählt in `frontend/kh/type-errors.json`.
- [x] **Programmversionen** aktualisiert: Python, Node, pypdf, axios, rclone; Mealies Reparatur #8940 übernommen.

**v1.21: Bilder in den Schritten** (Nutzer 1.1.2027: „Mach das erstmal mit den Bildern, das finde ich eigentlich sehr schön“; D120; veröffentlicht am 1.1.2027)
- [x] **24 eigene Zeichnungen** mit Name und Tipp auf Deutsch und Englisch; passende stehen im Fenster oben.
- [x] **Knopf „Bild hinzufügen“** beim Kochen (sofort gespeichert) und beim Bearbeiten (mit „Speichern“); Fotos werden vorher verkleinert, ohne Aufnahmeort.
- [x] **Über oder unter dem Text** je Gerät einstellbar; auf Papier, im PDF des Kochbuchs, auf geteilten Seiten und ohne Netz dabei.
- [ ] Am echten iPhone ansehen: Foto aufnehmen und an einen Schritt hängen.

**v1.21: Neuigkeiten und Einführung** (Nutzer 1.1.2027: „dass dann halt neue Personen einfach das erst ab dann bekommen“; D121; veröffentlicht am 1.1.2027)
- [x] **Neue Personen** sehen nur, was nach ihrer ersten Anmeldung dazukommt; ein zweiter Haushalt fängt nicht von vorn an.
- [x] **Nach langer Pause** eine Seite mit dem Wichtigsten statt der Karten; unter Mehr → Hilfe → Neuigkeiten eine Liste statt des Durchklickens.
- [x] **Erste Wege geprüft:** Einrichtung einer neuen Installation (neun Schritte), eigenes Passwort, Einladung, Einführung, Fragen danach. Ergänzt: Woche planen und Einstellungen; gekürzt: der Text zu den KI-Anbietern.

**v1.21: Fehler** (Nutzer 1.1.2027: „Hast du auch die Fehler behoben, die du gefunden hast? Dann kannst du das Update veröffentlichen“; veröffentlicht am 1.1.2027)
- [x] **Bearbeiten bei schwachem Empfang** öffnet die neueste Fassung vom Server statt der vom Gerät (D94).
- [x] **Foto am richtigen Schritt**, auch wenn Schritte verschoben werden, während es noch hochlädt.

**v1.21: Thermomix** (Nutzer 1.1.2027: „Mach direkt alles“; D119; veröffentlicht am 1.1.2027)
- [x] **Symbole in den Schritten** mit dem Wort daneben, auch im Kochmodus, auf geteilten Seiten, auf Papier und im PDF des Kochbuchs; Umrechnen lässt die Einstellungen stehen.
- [x] **Umluft:** keine Klammer mehr bei Temperaturen in einer Thermomix-Einstellung, beim Backofen bleibt sie.
- [x] **Links von Rezeptwelt** mit allen Schritten, jeder für sich und ohne KI. Geprüft an 47 echten Seiten (nur lokal, nichts davon im Repo): Bei keiner fehlt noch Text, den die Seite hat.
- [x] **Fotos aus einem Kochbuch:** Die KI schreibt die Zeichen als Wörter und übernimmt Backtemperatur und Backzeit aus der Randspalte. Geprüft mit Fotos aus dem eigenen Buch: von nah alle Einstellungen in jedem Lauf richtig, auf dem Foto einer ganzen Seite ab und zu eine falsch.
- [x] **Repariert:** Mengen und Symbole landen nicht mehr in der Adresse eines Fotos oder Links im Schritt („butter.jpg“); das Foto war dann nicht zu sehen.
- [ ] Am echten iPhone ansehen.

**v1.20: Ideen vom 31.12.2026** (Nutzer: „alle Ideen rausziehen … und das alles dann einbauen und beheben“; veröffentlicht am 31.12.2026)
- [x] **Leiste unten selbst einrichten** (D116), auch mit Favoriten; dafür eine eigene Favoriten-Seite.
- [x] **Wer das Rezept eingestellt hat** in Klammern hinter dem Namen und beim Prüfen; **alle Schlagworte auf den Kärtchen**; **sichtbarer Scrollbalken** in den Auswahllisten (D117).
- [x] **Fotos aus Notizen:** Kochheft merkt, dass eines fehlt, und nimmt es beim Prüfen an (D118).
- [x] **Start ohne Netz** (D94): Im fertigen Image ging Kochheft ohne Verbindung nicht auf, weil Mealies Service Worker abbrach, bevor unsere Regeln galten. Behoben, auch für schwachen Empfang, den ausgeschalteten Server und den ersten Besuch; der Klicktest in der CI prüft es am fertigen Image. Dabei zwei Fehler gefunden, beide am Image v1.19.1 nachgemessen und behoben: Ein Update lud die offene Seite neu, und getippter Text war weg; jetzt wartet die neue Version, bis die App geschlossen wird. Drei neue Geräte hinter einer Adresse sperrten sich gegenseitig aus; die Bremse aus D101 zählt die Dateien der App jetzt getrennt. Geräte, die v1.19.1 schon benutzt haben, übernehmen den neuen Service Worker erst, wenn die App einmal ganz geschlossen wurde. Diese Mealie-Seiten bleiben ohne Netz leer: Zeitstrahl, Rezepte eines Kochbuchs, Gruppe, Haushalt.
- [x] **Fehlersuche 31.12.2026:** Mengen hinter Emojis und (für Besucher) hinter Fotos im Schritt, Schlagwort-Tipp im Kochbuch, abgeschnittene Kärtchen im Zeitstrahl, verlorene Abstände seit Vuetify 4, abgelehnte Bildschirmsperre, zwei Fehlalarme im Protokoll, Anfragen auf der Besucherseite, die eine Anmeldung brauchen. Einzelheiten im CHANGELOG.
- [ ] Am echten iPhone probieren: eine Notiz mit Foto teilen; der Kurzbefehl könnte die Bilder mit „Bilder aus Eingabe abrufen“ zusätzlich mitschicken.

**v1.19: Rezeptseite hinter QR-Code und Teilen-Link** (Nutzer 24.12.2026: „Ja, Rezeptseite“; veröffentlicht am 24.12.2026)
- [x] **Der gedruckte QR-Code öffnet die Rezeptseite** statt eines PDFs (D115); Besucher rechnen um, kochen, drucken und kopieren den Link ohne Anmeldung, Fotos nur mit „Foto ist von uns“.
- [x] **Teilen-Links ohne Angaben aus der Familie**, auch bei Rezepten, die als Zutat dienen; **„PDF herunterladen“ in der Sprache der App**; Restore-Test um 5:15 Uhr (D114).
- [x] **v1.19.1 (30.12.2026):** Ein Backup, in dem von einer Tabelle nur noch Reste gelöschter Dinge übrig sind, lässt sich wiederherstellen (Fehler in Mealies Wiederherstellung); Anleitung „Zu Hause auch ohne Internet“; das alte orjson ganz entfernt (Mealie installiert es ungenutzt neben meteorjson), node-forge 1.4.5 und tar 8.2.1 (Nutzer 30.12.2026: „noch mitmachen“).
- [x] **Bau-Werkzeuge (30.12.2026, Nutzer: „Lieber sofort“):** minimatch 11.0.25, node-forge 1.5.0 und tar 8.2.2 vor dem Ende der 5-Tage-Wartefrist eingetragen. Die Ausnahme gilt nur für genau diese Versionen und für @isaacs/nonrecursive-glob-match 1.1.13, das minimatch verlangt; Herkunft und Quelltext vorher geprüft. Kein Release nötig, sie stecken nicht im fertigen Image. Übrig bleibt Pillow (ImageMath): noch keine reparierte Version, Kochheft nutzt den Teil nicht.
- [x] glob 15.0.15, ws 8.23.4 und js-yaml 4.3.3 (31.12.2026, neun neue Hinweise auf GitHub, Nutzer: „Ja“): nur beim Entwickeln und Bauen gebraucht, die Wartefrist ist eingehalten, kein Release nötig.
- [ ] Ab 2.1.2027: die zwei Einträge unter `minimumReleaseAgeExclude` in `frontend/pnpm-workspace.yaml` wieder herausnehmen.

- [x] **Mealie 3.33 übernehmen (Sicherheitsupdate orjson)** (Nutzer 15.12.2026: „alles einmal patchen“). Erledigt mit v1.10.4 (15.12.2026): orjson über meteorjson ersetzt, dompurify, filelock, lxml-html-clean neu, cloudflared 2026.12.0; yt-dlp bleibt draußen (D5).
- [x] **Nach v1.10.1: Mealie 3.32 übernehmen** (Nutzer 06.12.2026: „als eigenen Schritt“). Erledigt mit v1.10.3 (12.12.2026), yt-dlp bleibt draußen (D5). 143 Änderungen seit 3.31: neue Filter im Rezept-Finder und Essensplan, gemerkte Filter, Favoriten als Filter, Bilder aus der Zwischenablage, Deziliter, Essensplan-Reihenfolge per Ziehen, Import aus PDF/Word (überschneidet sich mit unseren Entwürfen), viele Fehlerbehebungen. Sicherheitsupdates bis auf filelock und vue-i18n waren schon drin; diese zwei kommen mit v1.10.1. Eigener Merge mit Tests und Release.

**Später: mehrere Rezepte aus einem Link** (umgesetzt in v1.14 als D110; Idee vom 06.12.2026, Nutzer: „überleg dir was, machen wir wann anders“). Vorschlag:
- *Abschnitt oder eigenes Gericht?* Ein Rezept mit Abschnitten („Für den Teig“, „Für die Füllung“) hat EINE Zubereitung; ein eigenes Gericht hat einen eigenen Namen, eigene Zutaten UND eigene Schritte. Nur das zweite wird ein eigener Entwurf.
- *Ohne KI:* der Rezept-Leser teilt eine Beschreibung an wiederholten Blöcken „Titel → Zutaten → Zubereitung“ auf.
- *Mit KI:* sie wird gefragt, ob der Text mehrere Gerichte enthält, und liefert dann eine Liste; jedes Gericht wird ein Entwurf (wie beim Einlesen einer Datei mit mehreren Rezepten, D62).
- *Anzeige:* die Entwürfe stehen zusammen im Eingang („2 Rezepte aus diesem Video“), jeder mit demselben Link als Quelle und demselben Bild; jeder wird einzeln geprüft und übernommen.

**Wenn Mealie ein neues Release herausbringt:** Sicherheitsfixes sofort übernehmen, neue Funktionen (z. B. Import aus PDF/Word, KI ergänzt normale Importe) nur nach Absprache.

**Alte offene Punkte:** Pi-Probe T8, sobald ein Pi da ist. Erststart-Assistent und das Entfernen ungenutzter Mealie-Tabellen nicht weiterverfolgen (install.sh deckt den Start ab; das Entfernen bringt Risiko bei wenig Nutzen).

**Ideen für später (Vorschläge, nicht beschlossen)**
- Backup außer Haus: eine dritte, verschlüsselte Kopie außerhalb der Wohnung (Mac mini und USB-Stick stehen am selben Ort).
- Druckerei-PDF mit 3 mm Beschnitt und Schnittmarken für Fotobuch-Dienste.
- Kurzanleitung „So benutzt du Kochheft“ für die Familie, getrennt von der langen Technik-Anleitung.
- Automatischer Klicktest der wichtigsten Wege (PDF, Entwurf übernehmen, Einkaufsliste) in der CI.
- Größere Schrift im Kochmodus als eigene Einstellung.

---

## 6. Mengen: Portionen im Text und Nährwerte

Alle Mengen rechnen sich live mit, in der Zutatenliste und im Schritttext; Zeiten, Temperaturen und Formgrößen bleiben fest.

**Grundidee.** Zutaten stehen strukturiert da (Menge, Einheit, Zutat, Notiz). Mengen im Schritttext sind mit einer Zutat verknüpft, optional mit Bruchteil („die Hälfte davon“). Der Text selbst bleibt unverändert; die Verknüpfung (Stelle, Zutat, Bruchteil) liegt in einer `kh`-Nebentabelle (D19). Kein frei programmierbares Vorlagensystem; das ist einfacher und sicherer.

**Beim Import.** Die KI liefert Zutaten strukturiert und Schritte mit markierten Mengen. `link_quantities()` schlägt eine Verknüpfung vor, wo im Text eine Zutatenmenge ohne Verknüpfung steht („250 g Mehl“). In der Prüfansicht sind verknüpfte Mengen farbig, Antippen verknüpft oder löst. Zahlen ohne Verknüpfung bleiben fest.

| Weg | Eingabe | Faktor |
|---|---|---|
| Portionen | neue Portionszahl | neu ÷ Basis |
| „Ich habe nur …“ | Menge einer Zutat, z. B. 300 g Mehl | 300 ÷ 250 |
| Backform | alter und neuer Durchmesser, bei Rechteck Länge × Breite | Fläche neu ÷ Fläche alt (26 → 20 cm ergibt etwa 0,59) |

**Anzeige in einer Funktion `format_amount()`** (Web, Kochmodus, PDF, Einkaufsliste):

- Brüche statt Dezimalzahlen: ¼, ⅓, ½, ⅔, ¾.
- Stückware (Eier, Zwiebeln) auf halbe Stücke; bei 1½ Eiern der Hinweis „ein Ei verquirlen und die Hälfte nehmen“.
- Einheiten wechseln: 1000 g → 1 kg, 1000 ml → 1 l, 3 TL → 1 EL.
- Gramm ab 100 g auf 5 oder 10 runden.
- Bereiche („2–3 EL“) skalieren an beiden Enden.
- Fest bleiben Prise, „etwas“, „nach Geschmack“ und alle Zutaten mit Skalierungsart „fest“.

**Gespeichert** wird nur die Basis (Portionen oder Ertrag wie „Backform Ø 26 cm“). Der gewählte Faktor ist reine Ansicht und gilt auch für PDF und Einkaufsliste. Nährwerte pro Portion bleiben gleich, die Gesamtsumme ändert sich.

**Nährwerte, einfach erklärt**

1. Jede Zutatenzeile wird einem Eintrag der Nährwert-Datenbank zugeordnet („Mehl“ → „Weizenmehl Type 405“).
2. Die Menge wird in Gramm umgerechnet („2 EL Öl“ etwa 28 g, „1 Ei“ etwa 55 g, „500 ml Milch“ etwa 515 g).
3. Die Datenbank nennt Werte pro 100 g; daraus wird je Zutat gerechnet.
4. Alles wird addiert, durch die Portionen geteilt und als „ca.“ pro Portion angezeigt.

Schritt 1 und 2 brauchen Bestätigung: Die Zuordnung wird einmal in der Prüfansicht bestätigt und gemerkt, dazu kommt eine Tabelle mit Standardgewichten. Start einfach: zuerst nur Zutaten mit Gramm oder Milliliter, der Rest folgt.

---

## 7. Qualität und Tests

- **Testset** (eigener Testordner, Pfad nach dem Code-Rundgang): 20 selbst geschriebene Fälle mit Eingabe und erwartetem Ergebnis. Gemischt aus Webseite (lokale HTML-Datei mit JSON-LD), Text, selbst gemachtem Foto oder Screenshot, Transkript, Duplikat-Paaren (gleicher Link mit Zusatz, gleiches Rezept anders geschrieben), Fehlerfällen (Unsinn-Mengen) und Allergen-Fällen mit versteckten Zutaten (z. B. Worcestersauce enthält Fisch).
- **Mengen-Testfälle:** ½, 1 1/2, Bereiche, Stückware, Löffel, Einheitenwechsel, Platzhalter im Text, Faktor 0,5 / 2 / 3, Backform 26 → 20 cm, „ich habe nur 300 g Mehl“.
- **KI in Tests:** Tests nutzen aufgezeichnete KI-Antworten (selbst erzeugt, frei lizenziert) und prüfen Schema, Prüfansicht und Fehlerfälle; kein KI-Key in der CI. Echte Modellqualität wird getrennt gemessen (D23).
- **Echte Reels und Webseiten** nur privat testen, nie im öffentlichen Repo.
- **CI bei jedem Push:** Mealies Lint und Tests plus unsere Tests; Image-Build für amd64 und arm64.
- **Vor jedem Upstream-Abgleich und Update:** Testset, Backup, kurze Restore-Probe.
- **KI-Qualität (privat):** Anteil richtig erkannter Zutaten und Mengen vor der Prüfung, pro Modell notiert.
- **Pi-Probe:** am Ende jeder Phase auf dem echten Raspberry Pi installieren und durchklicken.

---

## 8. README-Vorlage: Was geht wohin, Profile

Im Profil „lokal“ verlässt nichts das Haus; alle anderen Wege sind einzeln abschaltbar.

| Funktion | Was wird gesendet | An wen | Profil „lokal“ |
|---|---|---|---|
| Link importieren | Seitenadresse | die jeweilige Webseite | gleich |
| Text oder Foto auslesen | Text oder Bild | lokale KI (Standard) oder Cloud-KI, nur mit eingetragenem Key | nur lokale KI |
| Video oder Audio umwandeln | Audio | lokales Whisper (Standard) | nur lokal |
| Zugriff von unterwegs | gesamter Verkehr zur Web-App; Cloudflare kann ihn lesen, weil HTTPS dort endet | Cloudflare (Tunnel `kochbuch.example.org`, D27) | Tunnel aus: nur Heimnetz oder eigenes VPN |
| Automatische Updates | Abruf der Versionsliste und der neuen Images, mit dem Lese-Schlüssel, solange das Repo privat ist; beim Erneuern des Backup-Dienstes das Alpine-Basisimage und Pakete | GitHub (ghcr.io), Docker Hub, Alpine-Paketspiegel (D29) | aus (`KH_AUTO_UPDATE=false`) |
| Teilen per Telegram | Link oder Screenshot | Telegram-Server | aus |
| Teilen per Kurzbefehl | Link | dein Küchenhelfer | gleich |
| Sprachbefehle | Mikrofon-Audio | nirgends, Vosk läuft im Browser | gleich |
| Nährwerte | Zutatennamen | BLS lokal; Open Food Facts online (optional) | nur BLS lokal |
| Backups | Daten | dein zweiter Speicherort, extern nur verschlüsselt | gleich |
| Benachrichtigungen | Kurztext | ntfy, SMTP oder Resend, je nach Wahl | ntfy oder SMTP im eigenen Netz |
| Timer-Push | Timer-Text | Apples Push-Dienst über die Web-App | Kurzbefehl statt Push |

| Profil | Gedacht für | Was läuft | Was nicht |
|---|---|---|---|
| leicht | Raspberry Pi, alter Mini | Text- und Screenshot-Import, Prüfansicht, Kochmodus; Videos nachts in der Warteschlange oder auf einem stärkeren Rechner | große lokale KI |
| normal | aktueller Mini-PC, Mac | zusätzlich kleines Whisper und kleine lokale KI | große Modelle |
| stark | Apple Silicon, Mini-PC mit viel RAM | großes Whisper und lokale KI | – |
| lokal | beliebig, kombinierbar | alles auf eigener Hardware, kein Telegram, keine Cloud-Keys | Cloud-Funktionen |

Der Hardware-Test beim ersten Start misst, wie lange 1 Minute Audio dauert, und schlägt ein Profil vor.

---

## 9. Rechts-Leitplanken

Kein Rechtsrat; vor der Veröffentlichung einmal juristisch prüfen lassen.

1. **Nur private Instanzen.** Keine fremden Rezepte, Texte oder Fotos hosten, öffentlich teilen oder im Repo ablegen; Quelle und Autor immer mitspeichern; Teilen-Links nur bewusst, standardmäßig aus.
2. **Kein Downloader im Repo.** yt-dlp nur als optionales Plug-in, vom Nutzer selbst installiert, standardmäßig aus, mit Warnhinweis. Hintergrund: Instagram [verbietet automatisiertes Sammeln ohne Erlaubnis](https://help.instagram.com/581066165581870) und [schränkt Konten bei Scraping ein](https://help.instagram.com/740480200552298); Apples [App-Store-Regel 5.2.3](https://developer.apple.com/app-store/review/guidelines/) untersagt Apps, die Medien von Drittquellen laden.
3. **Standardweg ohne Download:** Beschreibungstext einfügen oder Screenshot hochladen.
4. **Lizenzen.** Das ganze Projekt steht unter AGPL-3.0; Mealies Hinweise bleiben, der Quellcode-Link steht in der Oberfläche. `THIRD_PARTY_NOTICES.md` für jede Abhängigkeit; Server-Teile mit „source-available“-Lizenz meiden. [Open Food Facts](https://support.openfoodfacts.org/help/en-gb/12-api-data-reuse/94-are-there-conditions-to-use-the-api) verlangt Namensnennung und Share-Alike; die [BLS-Bedingungen](https://heise.de/-11123877) vor dem Einbinden lesen.
5. **Keys.** Nur eigene Keys der Nutzer, nie Keys aus dem Netz; keine Keys im Repo; Secret-Scan aktivieren.
6. **Datenschutz.** Keine Telemetrie; kein zentraler Server, jeder hostet selbst; die Tabelle in Abschnitt 8 nennt alles, was das Haus verlässt.
7. **Namen und Logos.** Kein TikTok, Instagram oder Mealie in Name oder Logo; Projektname auf Konflikte prüfen; Schriften nur mit freier Lizenz.
8. **Gesundheit.** Allergen-Tags und Nährwerte sind Hinweise ohne Gewähr, nie „garantiert frei von“.
9. **Tests und Doku** nur mit selbst geschriebenen oder frei lizenzierten Rezepten.
10. **KI-geschriebener Code.** Abhängigkeiten per Lizenz-Scan prüfen, keine großen Fremdblöcke übernehmen, Quelle im Kommentar nennen.

---

## 10. Kosten-Check

Stand 28.10.2026; Preise und Limits ändern sich, vor der Veröffentlichung neu prüfen.

| Baustein | Kosten | Haken |
|---|---|---|
| Küchenhelfer (Fork), Backup, Uptime Kuma | 0 € | nur Strom und eigene Hardware |
| Lokale KI (Ollama) und Whisper | 0 € | braucht Rechenleistung, darum Profile |
| Gratis-Cloud-KI (optional) | 0 € | Limits, Änderungen, teils Datennutzung; [OpenAIs Gratis-Stufe reicht für Mealie nicht](https://mealie.io/documentation/getting-started/installation/ai-providers/) |
| Benachrichtigungen | 0 € | ntfy und SMTP gratis; [Resend](https://www.resend.com/pricing.md) sendet nur von einer eigenen verifizierten Domain |
| Telegram-Bot | 0 € | Telegram-Konto nötig; der Bot [lädt nur Dateien bis 20 MB](https://core.telegram.org/bots/faq) |
| Nährwerte: BLS 4.0 | 0 € | [seit Dezember 2025 kostenfrei](https://heise.de/-11123877); Bedingungen prüfen |
| iPhone: Web-App und Kurzbefehl | 0 € | [Push nur für zum Home-Bildschirm hinzugefügte Web-Apps](https://firt.dev/notes/pwa-ios/) |
| GitHub (Repo, CI, Images) | 0 € | [arm64-Runner nur für öffentliche Repos kostenlos](https://github.blog/changelog/2025-08-07-arm64-hosted-runners-for-public-repositories-are-now-generally-available/); solange das Repo privat ist, arm64 auf dem Mac bauen (D20) |
| Cloudflare Tunnel | 0 € | Cloudflare sieht den Verkehr (Abschnitt 8) |
| Domain `example.org` (aus dem Toggly-Projekt) | 0 € bis 3.7.2027 (schon bezahlt) | danach Verlängerung (etwa 10 € im Jahr) oder Wechsel auf eine kostenlose Adresse, z. B. Tailscale Funnel |
| Docker Desktop (Mac) | privat 0 € | [in großen Firmen kostenpflichtig](https://docs.docker.com/subscription-billing/desktop-license.md); Podman als freie Alternative |
| iOS-App im Store, signierte Mac-App | 99 USD pro Jahr | [Mitgliedschaft nötig](https://developer.apple.com/support/compare-memberships); nicht geplant |

---

## 11. Risiken und Lösungen

| Risiko | Lösung | Phase |
|---|---|---|
| KI vertut sich (Mengen, erfundene Zutaten) | Prüfansicht mit Original, Plausibilitäts-Warnungen, nichts ungeprüft speichern | 2 |
| Reel-Import bricht (Plattformen ändern oder sperren) | Beschreibung und Screenshot als Standard, Download nur als Plug-in, „experimentell“ | 7 |
| Rezept steht nur im Bild oder Kommentar | Beschreibung und Screenshot zuerst auswerten | 2 |
| Duplikate schwer zu erkennen; [Mealie meldet doppelte Links nicht](https://github.com/mealie-recipes/mealie/discussions/3478) | Link normalisieren, Titel und Zutaten vergleichen, nur warnen | 2 |
| URL-Import: Zugriff aufs Heimnetz, eingeschleuste Anweisungen, Schadcode in der Anzeige | Private Adressbereiche sperren, Schema für KI-Antworten, escapen | 2 |
| [Mealies Parser verhaspelt sich teils, z. B. bei 1/3](https://www.github.com/mealie-recipes/mealie/issues/3318) | Eigener deutscher Parser mit Tests | 3 |
| Nährwerte nur geschätzt | Zuordnung bestätigen und merken, Standardgewichte, „ca.“ | 6 |
| Allergen-Tags falsch | Feste Regeln, KI nur Vorschlag, Bestätigung, „ohne Gewähr“ | 6 |
| [Timer auf einer mobilen Webseite nicht garantierbar](https://github.com/mealie-recipes/mealie/discussions/5356) | Kurzbefehl mit Uhr-Timer, Server-Timer mit Push, Bildschirm an; früh testen (T1) | 4 |
| [Browser-Spracherkennung läuft nicht in installierten Web-Apps](https://mobilexweb.com/ios-14.5/) | Vosk lokal im Browser, Tasten als Rückfall (T2) | 4 |
| Backup fehlt oder lässt sich nicht einspielen | Täglich auf zweiten Ort, Push-Meldung, Restore-Test vor jedem Update | 1 |
| Große fremde Codebasis | Code-Rundgang, Mealies `AGENTS.md`, erst Tests, dann Änderungen | 0 |
| Konflikte beim Upstream-Abgleich | Eigene `kh`-Ordner, `KH:`-Markierung, `cherry-pick`, Abgleich alle drei Monate | laufend |
| Mac und Pi verhalten sich unterschiedlich | Alles in Docker, Pi-Probe am Ende jeder Phase (Abschnitt in `.claude/CLAUDE.md`) | laufend |
| Pi zu langsam | Profile, Hardware-Test, Warteschlange, schwere Builds nur in der CI | 7, 8 |
| Teilen unterwegs braucht Erreichbarkeit und HTTPS | Tunnel oder VPN mit Gratis-Tarif, widerrufbarer Token pro Gerät, Telegram ohne offene Tür | 1, 5, 7 |
| Updates bei anderen gehen schief | `update.sh` mit Backup und Rückweg, Upgrade-Test vor jedem Release, Sicherheits-Hinweise von Mealie verfolgen | 1 |
| Zu viel auf einmal | Familie nutzt ab Phase 1, v0.1 nach Phase 2, Feature-Stopp nach v1.0 | laufend |
| Spätere Phase macht Früheres kaputt | Phasen-Regeln (Abschnitt 5): additiv, Erweiterungspunkte, alte Tests in der CI, Upgrade-Test | laufend |
| KI-geschriebener Code mit unklarer Herkunft | Lizenz-Scan, keine großen Fremdblöcke | laufend |
| Pflege bleibt an einer Person hängen | Wenige Bausteine, automatische Tests, monatlicher Update-Termin, gute Doku | laufend |
| Rechte-Ärger | Abschnitt 9, juristische Prüfung vor dem Release | 8 |

---

## 12. Frühe Tests

- [x] **T1 Timer:** Startet ein Kurzbefehl-Link bei gesperrtem iPhone einen klingelnden Uhr-Timer? Alternativ Server-Timer mit Push. (8.11.2026: ja. Der Link `shortcuts://run-shortcut?name=KH%20Timer&input=text&text=1` aus Safari startet den Uhr-Timer, und er klingelt bei gesperrtem iPhone. Damit kommt „Auf Uhr-Timer legen“ in `v0.3`, Push entfällt; D42.)
- [ ] **T2 Sprache:** Vosk mit deutschem Modell im Browser auf dem iPhone, mit Küchengeräuschen.
- [ ] **T3 Whisper-Tempo:** Wie lange dauert 1 Minute Audio auf MacBook, Raspberry Pi und gegebenenfalls Mini-PC?
- [x] **T4 Instagram-Weg:** Beschreibung und Screenshot gegen Download, mit eigenen Beispielen. (Beantwortet mit D5 und P7.2: kein Download, Beschreibung oder Screenshot.)
- [x] **T5 BLS:** Nutzungsbedingungen lesen und die Einbindung in ein offenes Projekt klären. (8.11.2026: BLS 4.0 vom Max Rubner-Institut ist Open Data unter CC BY 4.0, Download ohne Anmeldung unter blsdb.de, 7.140 Lebensmittel mit deutschen Namen, 138 Nährstoffe je 100 g. Darf mit Namensnennung ins Repo und ins Image; Änderungen an den Daten kennzeichnen. Open Food Facts nur für Markenprodukte, online und mit 10 Suchen pro Minute.)
- [x] **T6 Entwurfs-Stufe:** beantwortet durch D18 (eigene `kh`-Tabelle, Mealies Datenmodell bleibt unverändert).
- [x] **T7 Name:** Projektname auf Marken- und Namenskonflikte prüfen. (9.11.2026: „Kochheft“; grobe Prüfung von Apps, Webseiten, GitHub und Domains ohne Konflikt, DPMAregister mit nationalen, Unions- und internationalen Marken sowie WIPO Global Brand Database ohne Treffer; D49.)
- [ ] **T8 Pi-Probe:** Offizielles Mealie-Image auf dem Raspberry Pi starten und Tempo sowie RAM notieren. Wartet auf den Pi (29.10.2026 nicht erreichbar); bis dahin Ersatzwert vom Mac mit 2 CPUs/2 GB: gesund nach ~33 s, ~222 MB RAM.

---

## 13. Start-Prompt für Claude Code

Im geklonten Fork (mit `PLAN.md` im Hauptordner und `.claude/CLAUDE.md`) einfügen:

```text
Lies .claude/CLAUDE.md und PLAN.md. Wir bauen den Küchenhelfer als Fork von Mealie.
Beginne mit Phase 0 und arbeite in kleinen Schritten:
1) Erkläre kurz, wie du den Fork lokal auf meinem Mac in Docker baust und startest,
   und trage die echten Befehle in .claude/CLAUDE.md unter „Befehle“ ein.
2) Lass Mealies Tests laufen und berichte das Ergebnis.
3) Mach den Code-Rundgang und schreibe docs/code-rundgang.md mit der Liste
   „behalten · entfernen · neu“ und den Pfaden für unsere kh-Ordner.
Ändere in Phase 0 noch keinen Mealie-Code. Frag nach, wenn etwas unklar ist,
und hake Erledigtes in PLAN.md ab.
```
