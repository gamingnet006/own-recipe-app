# Fehler melden (D97) – Entwurf

Stand 29.11.2026, vom Nutzer freigegeben („das von jetzt gerade mit reinpacken“, nach dem Vorschlag im Chat).

## Wozu

Jemand aus der Familie stößt auf einen Fehler und meldet ihn mit zwei Tipps. Der Admin erfährt sofort davon und hat
alles beisammen, um ihn zu beheben (selbst oder mit Claude).

- **Ziel:** melden ohne Vorwissen; der Admin bekommt Text, Seite, Version, Gerät, Zeit, Person und optional ein Foto.
- **Nicht-Ziel:** automatisches Mitschneiden von Fehlern, Rückfragen im Chat, Meldungen an die Mealie-Entwickler.
- **Darf nicht:** Meldungen von selbst nach außen tragen (das Repo ist öffentlich; kein Mailserver). Weiterleiten nur auf Wunsch, siehe Nachtrag.

## Wege

| Weg | Für | Gegen |
|---|---|---|
| **In Kochheft** (gewählt) | nutzt Glocke (D39), Push (D75), Bildprüfung der Entwürfe; bleibt im Haus | eine Tabelle mehr |
| GitHub-Issues direkt | Entwickler-Werkzeug | öffentliches Repo, Familiendaten würden öffentlich; ein Schlüssel in der App wäre auslesbar |
| Weiterleiten per ausgefülltem Issue-Link (zusätzlich gewählt) | erreicht die Entwickler auch von fremden Installationen, kein Schlüssel | braucht ein GitHub-Konto; nur nach Warnhinweis, Vorschau und Häkchen |
| E-Mail | vertraut | braucht Mailserver und Zugangsdaten |

## So läuft es

- **Melden:** Mehr → Hilfe → „Fehler melden“ für jedes Konto. Dazu: Jede Fehlermeldung von Kochheft (der rote
  Hinweis oben) hat einen Knopf „Melden“, der das Formular mit dem Fehlertext und der Seite vorbefüllt.
- **Formular:** „Was ist passiert?“ (Pflicht, höchstens 2000 Zeichen), ein Foto oder Bildschirmfoto (optional, wie
  Entwurfsfotos geprüft, als WebP gespeichert). Mitgeschickt: Seite, Kochheft-Version (`kh_version`), Gerät
  (User-Agent, gekürzt), Name der Person.
- **Admin:** Push „Anna hat einen Fehler gemeldet“ an die Admins der Gruppe (nicht an die meldende Person), ein Eintrag
  in der Glocke (Art `bug_report`), die Liste Mehr → Einstellungen → „Gemeldete Fehler“: neueste zuerst, „Erledigt“,
  „Löschen“ (mit Foto), „Als Text kopieren“.
- **Daten:** Tabelle `kh_bug_reports` (Migration kh0019, nur neu), Fotos in `<Daten>/kh/reports/<id>.webp`, also in
  jedem Backup. Eine gelöschte Person lässt ihre Meldungen stehen (Name bleibt als Text).
- **API:** `POST /api/kh/reports` (jedes Konto, Formular `text`, `page`, `file`), Admin unter `/api/kh/admin/reports`:
  Liste, `PATCH {id}` (erledigt), `DELETE {id}`, `GET {id}/photo`.

## Nachtrag: Tipps und „An die Entwickler“

- Art `bug` oder `idea` (Formular, Liste, Glocke `bug_report`/`idea_report`, Push „Neuer Tipp“).
- „An die Entwickler“: Admins aus der Liste, alle unter Mehr → Über Kochheft. Ein Dialog zeigt Text, Version und Gerät
  zum Ändern, warnt, dass es öffentlich wird, und öffnet nach dem Häkchen die GitHub-Vorlage `kh-fehler` bzw. `kh-idee`
  von `KH_SOURCE_URL`, ausgefüllt über die Feld-IDs. Kein Name, keine Seite, kein Foto.
- Offene Issues sieht Claude über einen globalen SessionStart-Hook (`~/.claude/hooks/github-issues.sh`, nur Titel).

## Dem Bauenden überlassen

Feldnamen, Aufteilung der Dateien, Wortlaut der Texte (Deutsch und Englisch).
