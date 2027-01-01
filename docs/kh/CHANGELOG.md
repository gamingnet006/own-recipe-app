# Changelog – Kochheft (formerly Küchenhelfer)

Notable changes per release. Every release is a git tag with the app image in GHCR as
`ghcr.io/gamingnet006/own-recipe-app:<version>-arm64` (Raspberry Pi, Apple Silicon) and
`<version>-amd64` (Intel/AMD), published with `kh/ops/release.sh`. That script refuses a version without its own `## [version]` section here.

## [v1.21] - 2027-01-01

**Kurz gesagt:**
- **Neu, Bilder in den Schritten:** An jeden Schritt kannst du ein eigenes Foto oder eine Zeichnung hängen, beim Kochen und beim Bearbeiten. Dafür gibt es 24 Zeichnungen, zum Beispiel Unterheben, Wasserbad und Stäbchenprobe, jede mit einem kurzen Tipp; was zum Schritt passt, steht oben. Ob die Bilder über oder unter dem Text stehen, stellst du unter **Mehr → Einstellungen** ein.
- **Neu, Thermomix:** Einstellungen in den Schritten stehen jetzt mit Symbol und Wort da: Zeit, Temperatur, Stufe, Linkslauf, Sanftrührstufe, Teigstufe, Mixtopf und Varoma. Das gilt im Rezept, im Kochmodus und auf Papier, auch bei Rezepten, die schon da sind. Die Klammer für Umluft steht nicht mehr bei Temperaturen in so einer Einstellung, beim Backofen bleibt sie.
- **Neu, Rezepte von Rezeptwelt:** Ein Link von rezeptwelt.de bringt jetzt alle Schritte mit, jeden für sich und ohne KI. Bisher fehlten oft einige oder alle.
- **Neu, Fotos aus einem Thermomix-Kochbuch:** Die KI schreibt die kleinen Zeichen als Wörter auf. Stehen Backtemperatur und Backzeit neben den Schritten, kommen sie in den Backschritt; das hilft auch bei anderen Kochbüchern.
- **Geändert, Neuigkeiten:** Neue Personen sehen keine alten Neuigkeiten mehr, sondern nur, was nach ihrer ersten Anmeldung dazukommt. Wer mehr als 30 Tage Neues verpasst hat, bekommt statt vieler Karten eine einzige Seite mit dem Wichtigsten. Unter **Mehr → Hilfe → Neuigkeiten** steht jetzt alles als Liste, ohne Durchklicken.
- **Geändert, Einführung:** Sie erklärt jetzt auch den Wochenplan, die Kurzanleitung auch die Einstellungen. Wer einen zweiten Haushalt bekommt, sieht sie dort nicht noch einmal.
- **Repariert, Fotos im Schritt:** Ein eigenes Foto oder ein Link in einem Schritt geht nicht mehr kaputt, wenn der Dateiname eine Zutat nennt, zum Beispiel „butter.jpg“.
- **Repariert, Bearbeiten bei schwachem Empfang:** Zum Bearbeiten öffnet sich jetzt immer die neueste Fassung vom Server. Bisher konnte es eine ältere vom Gerät sein, und das Speichern nahm neuere Änderungen anderer zurück. Ohne Verbindung bleibt das Rezept in der Ansicht, mit dem Hinweis „Geht nur mit Verbindung“.
- **Sicherheit:** Drei Werkzeuge, die nur beim Entwickeln und Bauen gebraucht werden (glob, ws, js-yaml), sind jetzt auf einem Stand ohne bekannte Lücken. Am fertigen Kochheft ändert sich dadurch nichts.

- Pictures in the steps (D120): a button below each step in cook mode, for whoever may edit the recipe, and below its text
  field in the editor opens a window with the camera or photo library and 24 drawings of our own, the fitting ones first.
  A picture stays an image in the step's text, so export, backup and the database are unchanged; the text field shows the
  words only. Each device shows the pictures above or below the words. Drawings also print and show on shared pages; photos
  do so only where the recipe's photos are marked as ours, which the cookbook now respects for the steps too.
- A photo for a step is made smaller in the browser before the upload (1600 pixels, upright, without its place), gets a
  name of its own, and a failed upload says so. A photo taken off a step takes its file along.
- The PDF of the cookbook shows the photos in the steps, which it left out so far, and the time offline keeps them.
- A picture's name or address in a step no longer counts as its words: it links no ingredient, keeps no amount and causes
  no evening reminder, and it stays out of the recipe as text.
- Thermomix settings (D119): the time, temperature, speed, reverse, gentle stir, dough mode, mixing bowl and Varoma in a
  step are found in its text and shown as a symbol with the word, in the recipe, in cook mode, on shared pages, in print
  and in the cookbook with its PDF. Only the display changes, not what is stored, and only in recipes that name a part or
  a setting of the machine. A time in a setting still starts a timer when tapped.
- Recipe links from rezeptwelt.de: the steps come from the page's structured data, divided into its lines, because the
  reader for the page found only steps in a certain markup. The hidden names of the symbols become plain words.
- Photos of recipes: the AI is told which word each sign of a Thermomix recipe stands for, to copy numbers as printed, and
  to write a baking temperature or time from beside the steps into the step that bakes.
- News (D121): what a person has seen starts at the first sign-in instead of the day the account was made, so releases in
  between are no news for somebody new. When the oldest unseen version is more than 30 days old, one page with up to six
  lines replaces the cards; the news never follow right after the introduction. More → Help → What's new is a list by
  version whose lines open with a tap.
- Introduction and news belong to the person: another household account of the same person starts with what they have seen
  and with their answer to the question about intolerances.
- Introduction: a card for planning the week instead of the one for setting up the device, which the start page asks about
  right after it anyway. Short guide: a section on the settings. The setup explains the AI providers in fewer words.
- Repaired: a photo or a link in a step stays whole when its address holds the name of an ingredient ("butter.jpg").
  The amount was written into the address, so the photo did not show.
- Repaired: a picture dropped on a step in the editor lands at that step, also when steps were added or moved while it
  was still loading. It went to whatever step stood in that place by then.
- Repaired: the editor opens with the recipe as the server has it now. When the server took more than 4 seconds, it opened
  with the copy on the device, and saving undid what somebody else had changed since. Without an answer the recipe shows,
  with a message that says why.
- Numbered steps are also recognized as "1.) Mehl" and "1.Mehl" when Cookbook reads a text without AI.
- Build tools, not part of the image: glob 15.0.15, ws 8.23.4 and js-yaml 4.3.3 (nine advisories). The built pages and
  the list of files the app keeps for the time offline are the same as in v1.20.

## [v1.20] - 2026-12-31

**Kurz gesagt:**
- **Neu, eigene Leiste unten:** Unter **Mehr → Einstellungen → Leiste unten** legt jede Person selbst fest, was am Handy unten steht und in welcher Reihenfolge, zum Beispiel Kategorien statt Woche oder die Favoriten. **Mehr** bleibt immer ganz rechts.
- **Neu, wer hat’s eingestellt:** Hinter jedem Rezeptnamen steht in Klammern der Vorname, in der Übersicht und im Rezept. Beim Prüfen eines Entwurfs steht über „Wohin kommt das Rezept?“, wer es eingestellt hat. Besucher mit einem Teilen-Link sehen keine Namen.
- **Neu, Schlagwörter:** In der Übersicht zeigt jedes Rezept alle seine Schlagwörter statt nur zwei. Die Auswahllisten für Kategorien und Schlagwörter haben rechts einen Balken zum Scrollen, der immer zu sehen ist, auch am iPhone.
- **Repariert, Fotos aus Notizen:** Kommt beim Teilen einer Notiz nur der Text an, sagt Kochheft das jetzt und nimmt das Foto beim Prüfen noch an. Bisher fehlte es ohne ein Wort. Bei Entwürfen aus Text ist das Foto, das im Eingang zu sehen war, jetzt auch beim Prüfen zu sehen.
- **Repariert, ohne Netz:** Kochheft geht jetzt auch ohne Empfang auf, mit Rezepten, Woche und Einkaufsliste. So stand es schon in der Anleitung, im fertigen Kochheft klappte es aber nicht. Es hilft auch bei sehr schwachem Empfang und wenn Kochheft selbst gerade aus ist. Favoriten, Kochbücher und gemeldete Fehler sagen ohne Netz jetzt „Geht nur mit Verbindung“, statt so zu tun, als gäbe es keine. Nach diesem Update ist dafür einmal nötig: Kochheft eine Minute offen lassen, ganz schließen, wieder öffnen und noch eine Minute offen lassen.
- **Repariert, Updates und mehrere Handys:** Kam ein Update, während Kochheft offen war, lud die Seite neu, und getippter Text war weg. Jetzt wartet die neue Version, bis du die App ganz schließt. Öffneten drei neue Geräte im selben WLAN Kochheft gleichzeitig, sperrte der Schutz gegen zu viele Anfragen sie bis zu eine Minute lang aus. Auch das ist behoben.
- **Repariert, Kleinigkeiten:** Steht ein Emoji im Schritt, rechnet die Menge dahinter wieder mit. Ein Tipp auf ein Schlagwort in einem Kochbuch zeigt die passenden Rezepte (bisher tat er nichts). Im Zeitstrahl am Handy sind die Rezepte nicht mehr abgeschnitten, und Texte kleben nicht mehr an den Feldern darunter.
- **Sicherheit:** Drei Werkzeuge, die nur beim Bauen gebraucht werden (minimatch, node-forge, tar), sind jetzt auf einem Stand ohne bekannte Lücken. Am fertigen Kochheft ändert sich dadurch nichts.

- The bar at the bottom (D116): four places per person before More, chosen from eleven destinations; an entry chosen twice
  swaps places. Stored with the account (`kh_user_navigation.bar`), so it is the same on every phone, and cached for the
  time offline. Recipes, intake or shopping list are listed under More when they are not in the bar. The favorites have a
  page of their own, `/g/<group>/favoriten`.
- Who added a recipe (D117): `GET /api/kh/recipes/added-by` names whoever handed in the draft, else the recipe's owner,
  by first name, or by full name where two people share it. Only for members of the group.
- Recipe cards show every tag; cards in a sideways row stay equally high.
- A photo missing from a shared text (D118): iOS leaves an empty box (U+FFFC) where a note's photo was. Cookbook takes it
  out of the text, says so in the shortcut's answer and in the review, and takes photos for a draft that is already read:
  `POST /api/kh/drafts/<id>/originals`.
- Scrollbar in the lists for categories, tags and the bar's places, because iOS cannot keep its own visible.
- Start without a network (D94): Mealie names "/" as the page to fall back on but no longer ships it, so the service
  worker stopped before our caching rules: it kept the app's files, but no page and no answer of the server. Now the app
  opens from the device when the server gives no answer, needs more than 4 seconds, or only a gateway's error page
  arrives (Cloudflare while the server is off). What the app asks for at its start is kept as well, already on the first
  visit. Share links are left out. Needed once after this update: open Cookbook, wait a minute, close it completely and
  open it again, because the old service worker stays in charge until then.
- A new version waits until the app is closed. Until now an update reloaded an open page after a second, and what was
  typed there was lost.
- The brake per sender address (D101) counts the app's own files (`/_nuxt/`) on their own, three times
  `KH_RATE_LIMIT_MINUTE`: a device loads about 600 of them at its first visit, and three new phones behind one address
  locked each other out for up to a minute.
- Favorites, cookbooks, reported errors and an empty shopping list say that they need a connection instead of "none
  yet"; the shopping list no longer asks for a first store then. The click test in CI covers a start without a network.
- Repaired: amounts after an emoji or, for visitors, after a photo in a step scale again (the server counts an emoji as
  one character, a browser as two); a tag on a card in a cookbook opens the recipes with it; cards in the timeline are
  not cut off on phones; spacing between texts and the fields below them; a refused screen lock is a hint instead of an
  error in the console.
- Fewer false alarms in the log: "No response returned." when a browser leaves before a file has started, and "Recipe
  Directory not Found" for every renamed recipe. A visitor's page sends no more requests that need a login.
- Database migration kh0023: one new, empty column, `bar`.
- Build tools, not part of the image: minimatch 11.0.25, node-forge 1.5.0 and tar 8.2.2, taken before the end of our
  five-day waiting period. The exception names these versions only.

## [v1.19.1] - 2026-12-30

**Kurz gesagt:**
- **Repariert, Backups:** Ein Backup lässt sich jetzt auch wiederherstellen, wenn in einem Bereich der Datenbank nur noch Reste gelöschter Dinge stehen, zum Beispiel nach dem Löschen eines Haushalts mit eigenen Zusatzfunktionen. Bisher brach das Wiederherstellen dort ab, und Kochheft war danach leer.
- **Sicherheit:** Der alte Baustein orjson mit bekannten Lücken ist jetzt ganz entfernt. Kochheft nutzt schon seit v1.10.4 einen reparierten Ersatz, das alte Paket lag nur noch ungenutzt daneben. Zwei Werkzeuge, die nur beim Bauen gebraucht werden (node-forge, tar), sind auf neuerem Stand.
- **Anleitung:** Neu ist „Zu Hause auch ohne Internet“: wie Kochheft im eigenen WLAN aufgeht, wenn der Tunnel-Link nicht erreichbar ist, und was dort anders ist.

- Restoring a backup: a table whose rows all point at something deleted stays empty. Mealie's restore inserted one blank
  row instead, failed on it and left a database without recipes and accounts.
- Security: orjson 3.13.0 is no longer installed next to meteorjson, the patched fork Cookbook has used since v1.10.4
  (GHSA-8w9h-qcf8-jg86, GHSA-gxwc-9pfr-x84p, GHSA-xx49-6mph-j9xm, GHSA-x24x-6cph-g679). A test keeps it out.
- Build tools, not part of the image: node-forge 1.4.5 and tar 8.2.1. Their newest fixes and the one for minimatch
  follow once they are past our five-day waiting period for new packages.
- Guide: opening Cookbook at home without the internet, next to the tunnel (`KH_BIND`).
- No database migration, no new settings.

## [v1.19] - 2026-12-24

**Kurz gesagt:**
- **Neu, QR-Code und Teilen-Links:** Wer einen gedruckten Code scannt, bekommt jetzt die Rezeptseite statt einer PDF-Datei. Ohne Anmeldung geht dort lesen, umrechnen, mit Timern kochen, drucken und den Link kopieren. Angemeldete landen in ihrem normalen Rezept. Schon gedruckte Codes bleiben gültig.
- **Geändert, Fotos:** Über Teilen-Links und Codes erscheinen Fotos nur noch, wenn beim Rezept **Foto ist von uns** an ist (Rezept → **⋯** → **Drucken**). Bisher zeigten Teilen-Links jedes Foto.
- **Repariert, PDF:** „PDF herunterladen“ kommt jetzt in der Sprache der App. Überschriften wie „Zutaten“ standen dort immer auf Englisch.
- **Sicherheit:** Teilen-Links schicken jetzt wirklich keine Kommentare und Namen aus der Familie mehr mit. v1.18 hatte das schon versprochen, es galt aber nur für das Rezept selbst: Die Kommentare eines Rezepts, das darin als Zutat steckt, kamen noch an, ebenso die Haushalte bei Lebensmitteln und Küchengeräten.
- **Betrieb:** Der monatliche Restore-Test läuft um 5:15 Uhr statt um 5 Uhr, wenn manche Server für Systemupdates neu starten. Ist er bei dir schon an, übernimmt `kh/ops/restore_test.sh on` die neue Zeit.

- QR codes and share links (D115): `GET /api/kh/print/r/<token>` leads a visitor to `/g/<group>/shared/r/<token>` and a
  member of the group to the recipe itself; with share links off it still asks for the login, and a deleted link says
  so. The PDF made for the code is gone.
- The page behind a link, for readers without a login: ranges such as "2-3" and the amounts in the steps (`GET
  /api/kh/amounts/shared/<token>`), "Print" and "Copy link" in the menu, the timer bar (a timer tapped there was neither
  shown nor rang), no back arrow, and no links from ingredients and timers to pages that ask for the login.
- Photos for visitors (D43): the main photo, the attachments and pictures in the texts show with the mark "The photo is
  ours"; a recipe used as an ingredient goes by its own mark. Without it the answer holds another recipe id, because
  Mealie serves photos by id without a login, and the preview in messengers shows Kochheft's icon.
- Share links and their zip hold no comments, extras, households or owner's id any more, nested recipes, foods and
  tools included.
- "Download PDF" asks for the language of the app; before, the browser's list of languages matched none the server
  knows, so it fell back to English.
- Restore test (D114) at 5:15; `restore_test.sh on` moves a job that is already set up.
- No database migration. Two "Neu in Kochheft" cards, `NEWS_VERSION` 1.19.

## [v1.18] - 2026-12-24

**Kurz gesagt:**
- **Repariert, Allergene:** Ein Wort wie „vegan“ oder „Pflanzenmargarine“ gab bisher die ganze Zeile frei: „200 g Butter oder Pflanzenmargarine“ galt als milchfrei. Jetzt zählt es nur für sein eigenes Lebensmittel. Kochheft liest auch die Notiz hinter einer Zutat und Rezepte, die als Zutat dienen, und kennt rund 200 Wörter mehr (Croissant, Nutella, Gambas, Maggi …).
- **Neu, Kochbuch:** Mit einem Schalter im Kochbuch-Editor bekommt jedes gedruckte Rezept einen QR-Code. Er öffnet den neuesten Stand des Rezepts, nach der Anmeldung in Kochheft oder ohne Anmeldung als PDF, wenn die Teilen-Links an sind.
- **Neu, Einkaufsliste:** Neue Artikel lassen sich auch ohne Netz eintippen. Abgehaktes geht nicht mehr verloren, wenn Kochheft gerade nicht erreichbar ist, und aus „Eis“ wird nicht mehr „Ei“.
- **Neu, Backup-Test:** Nach `kh/ops/restore_test.sh on` spielt der Server etwa einmal im Monat nachts das neueste Backup zur Probe ein und meldet, ob alles da ist.
- **Neu, Bedienungshilfen:** VoiceOver und andere Vorleser nennen jeden Symbol-Knopf beim Namen und lesen die Seite in der richtigen Sprache.
- **Repariert, Eingang:** Ein falscher Gemini-Schlüssel hält die anderen KI-Anbieter nicht mehr auf. Der Link zur Quelle bleibt immer am Rezept, und beim Prüfen geht keine getippte Zeile mehr verloren.
- **Repariert, Mengen und Kochbuch:** „500 ml“ von „1 l Milch“ wird bei doppelter Menge zu „1 l“, nicht mehr zu „1 ml“. Der Umluft-Wert steht wieder im gedruckten Buch, und die Einstellungen eines Rezepts im Buch überstehen das Umbenennen.
- **Sicherheit:** Wer ein verknüpftes Konto trennt oder sein Passwort ändert, beendet damit auch die Anmeldungen dort; entzogene Rechte gelten sofort. Wer nur einen Teilen-Link hat, bekommt keine Kommentare und Namen aus der Familie mehr mitgeschickt. Ein gescheitertes Backup bleibt gemeldet, und ein Stromausfall mitten im Update lässt Kochheft nicht mehr ausgeschaltet zurück. Aktualisiert sind Python 3.14.11, Node 26.15.1, pypdf 7.4.2, axios 1.22.0 und rclone 1.76.1.

- Allergens: a line is parted into its foods first, so a word like "vegan" or "gluten-free" cancels only the food it
  stands with; food name and note are both read; a recipe used as an ingredient is searched with its own corrections;
  about 200 more words in both languages. The tag suggestions had the same faults with meat.
- QR codes (D115): the switch "QR-Code bei jedem Rezept" in the cookbook editor and on the recipe card, off at first.
  Each code holds a lasting share token of the recipe, so deleting it in the share dialog revokes it. `GET
  /api/kh/print/r/<token>` answers with the PDF while share links are on (`KH_SHARE_LINKS` and the add-on), else it
  leads to the recipe page and its login.
- Share links: the zip behind one needs share links or a login too, and a visitor no longer receives the comments with
  the names and user names of the family (the page never showed them, but its data and the zip held them).
- Shopping list: every change goes through one queue and stays on the device until the server has answered it; 502 to
  504 and Cloudflare's 520 to 530 count as "not reachable". Two quick changes of an item both stay, leaving the page
  while it is still sending sends nothing twice, a line typed offline is read by the server when it is sent, and shared
  lists contain what was changed offline. In the detail sheet a chip's word such as "klein" stays in the note while
  typing goes on, and closing it no longer writes an old note over another person's new one.
- Amounts: an amount in another unit than its line scales in its own; a lone number no longer jumps to another number
  after an edit; "1 Springform" is no pan of 1 cm.
- Cookbook and planner: the fan-oven value is printed again; when the recipe list cannot be read the book shows an error
  instead of losing its settings; settings follow a renamed recipe; a page size outside 80 to 420 mm is explained at the
  field; a device stuck in the hidden day view of the planner leaves it.
- Intake: Gemini's 400 for an unknown key moves on to the next provider; the source link stays after waiting for the AI,
  for further dishes and for a text shared with a link; Facebook links keep the parameters that name the post; own
  recordings are transcribed in the language of the person who made them; a cut-off photo is refused with the normal
  message; a running recording survives a tap on another source; a failed change stops the approval; "Add steps" leaves
  no empty step.
- Accounts and notices: dissolving a link or deleting the main person signs the linked account out everywhere, a new
  password ends the sessions in linked accounts, a right taken away is gone there at once; moving the evening reminder
  to an earlier time no longer sends it twice; "today" in wishes and the week suggestion follows the clock on the wall;
  two quick taps on the add-ons or notifications page both stay; more refusals in the reader's language.
- Operation (D114): `kh/ops/restore_test.sh on|off|status`; the USB and cloud copies no longer report "up" to the
  monitor when the newest backup is old; `update.sh` names the new version last, so an update cut off by a power failure
  heals itself; a slow first start is no failure for 10 minutes; the release workflow names both architectures only when
  both passed; `install.sh` reads "~/..." as the home folder.
- Screen readers: about 60 icon buttons of Mealie's pages have a name, also those that lose their text on a phone;
  `<html lang>` follows the language on the screen; a test names every icon button without a name.
- Type check at every push (job "KH type check"): none of our files may have an error, Mealie's files no new one
  (`frontend/kh/type-errors.json`). It found 38 errors in our files, among them a shopping list shared as "null".
- AI providers: what Google may do with the texts is stated per region (EEA, Switzerland and the UK: not to improve its
  products, on the free tier either).
- Dependencies: python 3.14.11, node 26.15.1, pypdf 7.4.2 (memory limits for crafted PDFs), axios 1.22.0
  (GHSA-26pv-57r2-4g6r), rclone 1.76.1; Mealie's fix for the parse dialog (#8940).
- No database migration. Four "Neu in Kochheft" cards, `NEWS_VERSION` 1.18.

## [v1.17] - 2026-12-18

**Kurz gesagt:**
- **Neu:** Ist eine Rezeptseite in einer anderen Sprache (etwa Englisch), übersetzt die KI das Rezept gleich in die Rezeptsprache. Das kostet eine KI-Anfrage; deutsche Seiten brauchen weiter keine.
- **Sicherheit:** Der Tunnel für den Zugang von unterwegs ist auf cloudflared 2026.12.2 aktualisiert (Sicherheitsfixes in der TLS-Verbindung).

- Recipe pages in other languages (D113): a page with recipe data whose `<html lang>` names another language than the
  recipe language is translated by Mealie's own translate step, one AI request; picture and source stay. Also for the
  recipe page from a video's description (D112). Pages in the recipe language, pages without a language and installs
  without a recipe language need no AI as before; without AI or an answer the recipe stays untranslated.
- "Neu in Kochheft" card for it, NEWS_VERSION 1.17.
- cloudflared 2026.12.0 → 2026.12.2 (Go 1.27.5 with a crypto/tls patch, TLS 1.3 minimum to the edge).

## [v1.16] - 2026-12-17

**Kurz gesagt:**
- **Neu:** Steht in der Beschreibung eines Videos ein Link zum Rezept („Hier geht's zum Rezept: …“), liest Kochheft das Rezept von dieser Seite, mit den Mengen des Originals und in Sekunden statt nach minutenlangem Abhören. Das Video bleibt als Notiz im Rezept.
- **Neu:** Im Eingang holt „Einfügen“ einen Link oder Text aus der Zwischenablage, „Aus Zwischenablage“ ein kopiertes Bild. Bei Audio/Video lässt sich direkt aufnehmen (bis 10 Minuten), eine Datei geht weiter.

- Recipe link in a video's description (D112): with the video helper or the YouTube key, a link labelled "Rezept"/"recipe"
  (singular), else the only link off the helper's platforms, is read with Mealie's structured-data reader before the
  description and the sound. With recipe data the draft becomes a link draft to that page, the post a note "Video";
  without, or when the page cannot be read, everything goes on as before. No AI reads the page.
- Intake: paste buttons for link (the address out of a short share message) and text (added below), a copied picture
  for photos, and recording in the browser for audio (MediaRecorder, only over https, stops at 10 minutes). Copied
  files never reach a web page, so files keep the file choice only.
- Tour for new people: whether it comes is asked of every unseen version, not only the two newest shown (with 1.16 the
  1.14 tour fell out and a new person got cards instead).
- Three "Neu in Kochheft" cards (paste, recording for those with Whisper, the recipe link for admins), `NEWS_VERSION` 1.16.

## [v1.15] - 2026-12-17

**Kurz gesagt:**
- **Repariert:** Der YouTube-Schlüssel und die Höchstzahl an Gerichten pro Quelle aus der `.env` kommen jetzt bei Kochheft an. In v1.14 fehlten sie in `kh/ops/docker-compose.yml`.
- **Neu:** Ohne Eintrag in der `.env` kommen Rezepte, die die KI liest, in der Sprache an, die im Einrichtungsassistenten gewählt ist.
- **Repariert:** Wird ein Release-Lauf wiederholt, lädt er jetzt sein eigenes, frisch gebautes Image hoch. Bei v1.13 kam noch das Image des ersten, abgebrochenen Laufs an.

- `KH_YOUTUBE_API_KEY` and `KH_DRAFT_MAX_DISHES` are passed on in `kh/ops/docker-compose.yml`; a test checks that every
  setting Kochheft reads from `.env.example` is passed on.
- Recipe language (D36): with `KH_RECIPE_LANGUAGE` empty, what the AI reads comes out in the installation's language
  from the setup wizard (German or English), Whisper is told it too; `KH_RECIPE_LANGUAGE` still wins.
  A "Neu in Kochheft" card tells admins (`NEWS_VERSION` 1.15).
- `kh-release.yml` builds under the local name `localhost/kh-release-candidate:<arch>` and tags the release name only
  for the push: `update.sh` in the upgrade test pulls the image it gets, and under the release name a repeated run
  pulled the first run's image over its own build. So `v1.13-amd64` and `v1.13-arm64` are the builds of 64b74bd77
  (backup image still from Docker Hub); v1.14 was built once and is not affected.

## [v1.14] - 2026-12-17
**Kurz gesagt:**
- **Kurzanleitung:** Unter Mehr → Hilfe steht jetzt eine Kurzanleitung: wie man Rezepte hinzufügt, findet, kocht, einkauft, die Woche plant, Kochbücher druckt und teilt. Zum Nachlesen und Ausdrucken.
- **Neue Einführung:** Die Karten zum Durchklicken zeigen Kochheft so, wie es heute ist. Nach dem Update sieht sie jede Person einmal.
- **Aufgeräumt:** Die alten „Neu in Kochheft“-Karten bis 1.12 sind aus der App verschwunden; sie stehen weiter hier im Changelog.
- **Größere Schrift beim Kochen:** Unter Einstellungen → Schrift im Kochmodus wählst du für jedes Gerät Normal, Groß oder Sehr groß.
- **Kochbuch für die Druckerei:** Im Kochbuch-Editor macht das Häkchen „Für die Druckerei“ das PDF mit 3 mm Beschnitt und Schnittmarken.
- **Mehrere Rezepte aus einem Link:** Zeigt ein Video oder Text mehrere Gerichte, wird jedes ein eigener Entwurf.
- **Repariert:** „Für 1 Portion“ und „für 1 Person“ werden jetzt als Portionen erkannt.
- **Hinweis ohne KI:** Ist keine KI eingerichtet, sagt der Eingang jetzt richtig, dass Links und gut gegliederte Texte gehen, nur Fotos nicht.
- **YouTube-Links:** Mit einem eigenen, kostenlosen Google-Schlüssel liest Kochheft Titel und Beschreibung eines YouTube-Videos und macht daraus einen Entwurf, auch ohne Video-Helfer. Einrichtung in der Anleitung unter „YouTube-Links mit eigenem Schlüssel“.
- **Geprüft bei jedem Update:** Ein automatischer Klicktest geht die wichtigsten Wege durch, bevor eine Version erscheint.

- Introduction and short guide (D109): the tour (D59) has eight new cards (welcome, intake, recipes, cook, shopping, cookbooks, phone, guide);
  `share` and `more` are gone, the last card opens the new page `/g/<group>/anleitung` (More → Help, first entry). The guide
  lists eight sections from `frontend/kh/app/lib/guide.ts` (shopping, week and cookbooks only with their add-ons), texts
  under `kh.guide.*` with one line per line break, and a Print button (the bars already hide in print).
- News (D109): a `WHATS_NEW` entry with `tour: true` brings the tour as its news; who has not seen that version gets the
  tour once instead of the cards, and finishing it marks the version seen. 1.14 is such a version (`NEWS_VERSION = "1.14"`).
  The cards 1.3 to 1.12 and their texts are removed; with them the card buttons (`action`) and `kh.wizard.open`.
- Cook mode type size: `frontend/kh/app/lib/cook-size.ts` keeps Normal, Large or Very large per device (localStorage
  `kh-cook-size`); `KhCookStep` scales the step text, its title and the "Du brauchst" line by 1, 1.3 or 1.6 through
  `--kh-cook-scale`. The choice sits under Settings → On this device.
- Print-shop PDF: a checkbox under "Als PDF herunterladen" adds `bleed: 3mm; marks: crop` to the book's `@page` rule
  (`pageRule(settings, printShop)` in `book-pages.ts`); WeasyPrint keeps the trim size and puts the bleed and the
  crop marks around it. Not stored; the print dialog never gets it.
- Several dishes from one source (D110): `mealie/kh/drafts/dishes.py` splits a text draft at repeated "title,
  ingredient heading, step heading" blocks, else asks the AI (fixed schema `DishList`) when the text goes to the AI
  anyway. The draft keeps the first dish; the others become new working drafts with the same link, owner and cover,
  recognized one after the other. All carry the note `several_dishes` (kept on "read again", counted as a note in
  "save all"); their duplicate check leaves the shared link out. New setting `KH_DRAFT_MAX_DISHES` (default 6).
- Fix: the caption reader's servings pattern missed the singular "1 Portion" and "1 Person".
- YouTube links (D111): with `KH_YOUTUBE_API_KEY` a YouTube link alone becomes a text draft of the video's title and
  description from the YouTube Data API v3 (`mealie/kh/drafts/youtube.py`; only `items(snippet(title,description))`,
  key in the `x-goog-api-key` header). The intake accepts YouTube links then (`youtube` in `/api/kh/features`). A
  failing API leaves the draft as without a key; with the video helper and Whisper and no full recipe in the
  description the helper still reads it. Off in the profile "lokal". YouTube's policies (30 days, no derived data) do
  not fit a kept recipe; the user chose it anyway, see the README.
- Click test in CI (job `e2e` in `kh-ci.yml`): builds the production image, starts it with a fresh database and runs
  `tests/e2e/kh-main-flows.spec.ts` with Playwright in Chromium: first sign-in (setup, tour, intolerances, device
  question), a text with two dishes becoming two drafts and a recipe, cook mode, shopping list, cookbook PDF with
  bleed. A failing step uploads its screenshot.
- Fix (found by the click test): skipping the tour also marks the news as seen (D109), two requests at once; for a
  person without an onboarding row both created it and one failed with 500, so the tour came back. Writes to the row
  now try again once on the winner's row (`_save_row` in `mealie/kh/onboarding/service.py`).
- The intake's hint without AI (or with an unreachable one) said only links work; since D106 well structured texts
  work too.

## [v1.13] - 2026-12-16
**Kurz gesagt:**
- **Wer hat gelesen?** Auf der Prüfseite steht bei jedem Entwurf, welche KI ihn gelesen hat und ob sie im Heimnetz oder im Internet lief.
- **Lokale KI:** In den KI-Einstellungen gibt es „Lokale KI hinzufügen (z. B. Ollama)“: Adresse, Verbindung prüfen, Modell wählen. Sie wird zuerst gefragt, die anderen bleiben Reserve. Mit echter lokaler KI noch nicht ausprobiert.

- Drafts (D107): new column `kh_drafts.ai_local` (migration kh0022, nullable). Set when an AI read the draft: true when
  every provider that answered resolves only to addresses Mealie's fetcher blocks (private, loopback, link-local,
  CGNAT), false for an internet address or none (OpenAI), empty when a name does not resolve. `DraftOut.aiLocal`; the
  review page shows "Gelesen von KI im Heimnetz / aus dem Internet: <model>".
- AI settings (D107): section "Lokale KI hinzufügen" under the Gemini guide. `POST /api/kh/ai/local-models {baseUrl}`
  (group managers) lists the model names at an OpenAI-like address (at most 200, 10 s, 502 with the code `unreachable`
  and no message, so no second toast, without passing on the other side's text). The chosen model is created through
  Mealie's provider route with the key `local`, moved to the top of the priority list and tested like the Gemini preset.
  The old hint "Lokale KI geht grundsätzlich auch" in the list moved into the section.
- "Neu in Kochheft" 1.13: a card on the review page's reader line for everyone and one on the local AI for admins.
- Build and CI (D108): base and test images (node, python, alpine, postgres, test-openldap) come from mirror.gcr.io,
  Google's copy of Docker Hub, with the same sha256 digests; `setup-buildx` uses the runner's Docker
  (`driver: docker`) instead of pulling BuildKit. On release day Docker Hub refused GitHub's shared runners (429).
  On a server, the backup service's Alpine base image now also comes from mirror.gcr.io.

## [v1.12] - 2026-12-16
**Kurz gesagt:**
- **Rezepte ohne KI:** Gut gegliederte Texte und Video-Beschreibungen (Überschriften, Mengen, kurze Schritte) liest Kochheft jetzt selbst. Das geht schneller und spart das Gemini-Kontingent. Auf der Prüfseite steht dann „Ohne KI gelesen“; „Mit KI neu lesen“ lässt die KI noch einmal ran.
- **Nachts:** Kopie auf den Stick, Cloud-Backup und automatisches Update warten auf das Backup und aufeinander.

- Recognition (D106): a text draft the caption reader reads cleanly (an ingredient heading, nothing with an amount before
  it, ingredient lines with an amount, a section title or at most 6 words, no step over 60 words, the recipe language,
  no video transcript) is read without asking the AI; the intro after the title becomes the description. Anything less
  clean goes to the AI first as before, with the reader as the fallback without one. With an AI set up, such drafts get
  the note `read_without_ai`; `POST /api/kh/drafts/{id}/retry?with_ai=true` lets the AI read them again. "Alle ohne
  Hinweise übernehmen" still takes them.
- Ops: the nightly backup copy, cloud backup and automatic update share a night lock in `kh/ops/nightly_job.sh` and wait
  while `backup.sh` writes a backup; after an hour of waiting a job skips the night and reports it.

## [v1.11] - 2026-12-15
**Kurz gesagt:**
- **Schriften im Kochbuch:** Im Kochbuch-Editor wählst du die Schrift: Modern, Klassisch, Rund oder Handschrift. Vorschau und PDF sehen auf jedem Gerät gleich aus.
- **Kochmodus:** „1 Würfel Hefe“ steht jetzt beim Schritt „Die Hefe in der Milch auflösen“ unter „Du brauchst“.
- **Backup-Dienst:** Sein Grundsystem bekommt beim Bauen die aktuellen Sicherheitsupdates (unter anderem OpenSSL).

- Book fonts (D105): Roboto, Lora, Nunito and Kalam (OFL-1.1, Fontsource 5.3.1, Latin subset, regular and bold) in
  mealie/kh/books/fonts. The preview loads them from GET /api/kh/print/fonts/{name}; the server's PDF reads the same
  files through WeasyPrint's fetcher. New print setting `font` (default "roboto", JSON, no migration), also on the
  recipe card. Debian's fonts-roboto-unhinted left the image; DejaVu stays for signs the fonts lack.
- Steps link "1 Würfel Hefe" and "2 EL Öl" by their name when the group lacks the unit: unit_words() now also knows
  the units Kochheft adds to a group (Würfel, Msp., Blatt, ...).
- Backup image: `apk upgrade` on build, so the digest-pinned alpine:3.22 gets Alpine's package fixes (libssl3
  3.5.10, zlib 1.4, busybox 1.37.0-r21); update.sh rebuilds it on the next update.

## [v1.10.4] - 2026-12-15
**Kurz gesagt:**
- **Sicherheitsupdate:** Kochheft baut jetzt auf Mealie 3.33 auf. Der Baustein orjson mit bekannten Lücken ist durch eine reparierte Fassung ersetzt, dazu kommen neuere Fassungen von DOMPurify, filelock und lxml-html-clean.
- **Rezept-Finder:** Ohne ausgewählte Zutat oder Gerät sucht er mit den Lebensmitteln, die als vorrätig markiert sind.
- **Zugang von unterwegs:** neuere Version des Cloudflare-Tunnels.

- Based on Mealie v3.33.0 (was v3.32.0). Mealie's own security update: orjson 3.13.0 is redirected to meteorjson, a
  patched fork, through the meteorjson-orjson import hook (GHSA-8w9h-qcf8-jg86, GHSA-gxwc-9pfr-x84p, GHSA-xx49-6mph-j9xm,
  GHSA-x24x-6cph-g679). Also dompurify 3.5.0 (GHSA-hrxw-jjj6-2g2j), filelock 4.3.0, lxml-html-clean 0.4.7, authlib
  1.9.11, pypdf 7.3.0 (now a Mealie dependency as well). Closes the open Dependabot alerts of 2026-12-03 and 2026-12-12.
- Kept out on purpose: Mealie's yt-dlp dependency and its downloader fixes (D5).
- "Als gekocht markieren" keeps opening from the recipe menu (D38). Mealie's new edit of the last-made date lives in
  the part Kochheft's recipe header hides, so it does not show; only its API (PATCH /api/recipes/{slug}/last-made) is new.
- Tunnel image cloudflare/cloudflared 2026.10.1 -> 2026.12.0. pnpm 12.27.0 as pinned by Mealie.

## [v1.10.3] - 2026-12-12
**Kurz gesagt:**
- Kochheft baut jetzt auf der neuen Mealie-Version 3.32 auf, mit vielen Fehlerbehebungen.
- **Rezept-Finder:** Filter stehen als kleine Felder über den Rezepten und lassen sich antippen, ändern und entfernen; die Favoriten sind jetzt ein Filter im Finder. In der einfachen Ansicht bleibt es beim Suchfeld.
- **Bild einfügen:** Ein kopiertes Bild lässt sich in ein Rezept einfügen und wird zum Titelbild.
- **Essensplan:** Mehrere Gerichte an einem Tag lassen sich in eine Reihenfolge bringen.
- **Für Admins:** In den KI-Einstellungen kann die KI auch normal importierte Rezepte ergänzen (aus, bis man es einschaltet).
- **Sicherheit:** neuere Bibliotheken für die Übersetzungen der App und für Hilfsprogramme.

- Based on Mealie v3.32.0 (was v3.31.0). No new Mealie security advisories since 3.31; its pypdf fix was already in.
  Two Mealie migrations (meal plan position, "enrich non-AI imports") run on Mealie's head beside Kochheft's (D24).
- Kept out on purpose: Mealie's yt-dlp dependency (D5, the guardrail test still checks it). Mealie's document import
  (PDF, Word, ODT, RTF via AI) comes along with python-docx, odfpy and striprtf.
- AI settings keep Kochheft's provider priority list (D39) and gain Mealie's opt-in "enrich non-AI imports" checkbox;
  the side menu keeps opening by screen width (D38); the simple finder view still hides the new filter chips (D79).
- Frontend security overrides: vue-i18n and @intlify/* 11.4.26 (sanitizer bypasses), cross-spawn 7.1.2 (Windows-only
  command injection), minimatch 11.0.10. Dependabot alerts of 2026-12-06.

## [v1.10.2] - 2026-12-06

**Kurz gesagt:**
- **Musik läuft weiter:** Kochheft hält den Ton für die Küchen-Timer bereit, ohne Musik aus anderen Apps anzuhalten; nur ein klingelnder Timer übertönt sie kurz (auch bei stummgeschaltetem iPhone).
- **Zeiten auf der Prüfseite:** Erkannte Zeiten („Gesamtzeit 15 Min.“) stehen jetzt auch auf der Prüfseite, nicht erst im Rezept.
- **„Alle Zutaten“ nach dem Bearbeiten:** Ändert man einen Schritt eines gespeicherten Rezepts zu „Alle Zutaten zu einem Teig verrühren“ (oder „die restlichen Zutaten …“), zeigen Kochmodus, Druckansicht und „Du brauchst:“ jetzt die passenden Zutaten.
- **Zutaten mit Zweck:** Zeilen wie „Öl zum Anbraten“ oder „Puderzucker zum Bestäuben“ gehören nicht mehr zu „alle Zutaten“ oder „die restlichen Zutaten“; ein Schritt, der sie nennt („Öl in der Pfanne erhitzen“), bekommt sie weiter.
- **Prüfseite:** Das Feld neben der Portionenzahl zeigt „Portionen“ und darunter einen Hinweis („z. B. 4 Portionen oder 12 Muffins“).
- **Zutaten ohne Menge:** „Butter zum Anbraten“ oder „Öl zum Einfetten“ ohne Zahl gelten nicht mehr als unlesbare Menge und werden beim Umrechnen nicht verändert.
- **Keine Anleitung gefunden:** „Schritte eintragen“ übernimmt den Entwurf und öffnet den Rezept-Editor gleich bei den Schritten (mit einem leeren ersten Schritt).
- **Editor aus einem Entwurf:** Unten stehen „Zurück zur Prüfung“ (ohne Speichern zurück zum Entwurf, mit Rückfrage bei Änderungen) und „Speichern und fertig“.
- **Schritte und Zutaten genauer:** Steht im Schritt eine Menge in einer anderen Einheit („500 ml Milch“ bei „1 l Milch“, „250 g“ bei „1 kg“), zählt sie als Teil der Zeile, und „die restlichen Zutaten“ zeigen den Rest. Zusammengesetzte Namen finden zueinander („Lachs“ und „Lachsfilets“, „Spinat“ und „Rahmspinat“), ohne dass „Butter“ die „Buttermilch“ trifft oder „schlagen“ die „Schlagsahne“. „Frische Petersilie“ wird über „Petersilie“ gefunden. „Die restliche Milch“ oder „den Rest der Milch“ nimmt, was frühere Schritte übrig ließen. Eine im Editor als Text getippte Zeile („1 l Milch“) zeigt im Schritt ihren Anteil („½ l Milch“). „Alle Zutaten für die Soße“ meint nur den Abschnitt „Für die Soße“. Im Editor als Text getippte Zeilen („1 l Milch“) werden dafür gelesen. Der Hinweis „nicht verwendet“ meldet jetzt auch ungenutzte Eier.

- `GET /api/kh/amounts/{id}` also returns `stepLinks` (step place, referenceId): the lines an "all ingredients" or
  "remaining ingredients" step uses beyond its own links, worked out on read and not stored (D104). One helper
  (`khStepRefIds`, `khStepLines` in `frontend/kh/app/lib/amounts-store.ts`) merges them with the step's own links for
  cook mode (Mealie's and Kochheft's), the print view, the recipe page and "Du brauchst:".
- The all/remaining rule skips purpose lines (`PURPOSE_LINE`: "zum Anbraten/Braten/Einfetten/…/Servieren", "für die
  Pfanne/Form", "Beilage", "for frying/greasing/serving/garnish/dusting/decorating", "to serve") by food, note or original
  text; they are not counted as taken for shares.
- Review page: the yield text field has the placeholder "servings" and a hint below; an empty text still means servings.
- A line without an amount that says its purpose is fixed (`IngredientExtra.fixed`) like "etwas", so it gets no
  `amount_unparsed` warning; `PURPOSE_LINE` lives in `mealie/kh/amounts/parse.py`.
- No-steps banner: "Add steps" runs the "Save and edit" approval (duplicate check, revert on leaving) with `&khFocus=steps`;
  the editor (`useKhEditorFocus`) scrolls to the steps and, without steps, adds an empty one and focuses it.
- Editor opened from a draft (`?khDraft`): `KhDraftEditBar` under the notes with "Back to review" (Mealie's close,
  discard dialog when edited, then the revert) and "Save and finish" (Mealie's save).
- Steps and lines (`mealie/kh/amounts/steps.py`): an amount in a step converts to the line's unit by Mealie's standard
  units (`unit_factor`, Mealie's `UnitConverter`), so "500 ml" of "1 l" is half. Names match by stem, else for a
  capitalized step word as a compound part either way (`lines_named`; the exact name wins, verbs never compound); a
  note's name skips lowercase words before a capitalized one. "All/remaining ingredients for the X" keeps to the
  section whose title has X (`section_lines`). On read, text-only lines are parsed on the copy first (`steps_on_read`,
  `parse_text_lines` in `service.py`). "die restliche/übrige Milch", "der Rest der Milch", "the remaining/rest of the milk" take what earlier
  steps left (part word `LEFT` in `PART_SHARES`). `stepShares[].amount` (start, end, text, quantity, unit) says where a
  text-only line's amount stands; `khShareNote` (amounts-store) writes the share into the note with `scaleStepText`,
  for the step's lines and "Du brauchst:". `unused_ingredients` uses the same name rule; its filler words compare before
  stemming, since "eine" stems to "ei" and hid unused eggs. Scenario table in `tests/kh/amounts/test_kh_amounts_scenarios.py`.

- Timer sound: the Web Audio context waits on the iOS "ambient" audio session, which mixes with other apps' music; only a
  ringing alarm switches to "playback" (through the mute switch) and back.
- Review page: times come from the seconds fields (what recognition fills) like on the recipe page, via `recipeTimes`.

- Cook mode: "Du brauchst:" also on a direct load or reload of a cook step (the text parser is made in the
  component's setup instead of inside a computed, which ran without Vuetify's locale).

## [v1.10.1] - 2026-12-06

**Kurz gesagt:**
- **Ton von Videos:** Whisper bekommt jetzt die Sprache (die der Beschreibung, sonst die Rezeptsprache, sonst Deutsch) und verwirft Erfindungen bei reiner Musik („Thanks for watching“); so landen keine erfundenen Sätze mehr im Rezept.
- **Titel von Video-Links:** Platzhalter wie „Video by …“ oder der abgeschnittene Anfang der Beschreibung (TikTok) werden nicht mehr als Titel genommen; die erste Zeile der Beschreibung benennt das Rezept.
- **Reihenfolge beim Lesen:** Ist eine KI eingerichtet, liest sie auch gut gegliederte Texte (sie teilt Fließtext in Schritte). Ohne KI, oder wenn ihr Kontingent aufgebraucht ist, liest Kochheft selbst.
- **Portionen:** Fehlen Portionen und Ergebnis, nimmt Kochheft 4 an (damit die Nährwerte rechnen und man auf 1 herunterrechnen kann) und weist im Entwurf darauf hin.
- **Keine Schritte:** Hat ein erkanntes Rezept keine Schritte, zeigt der Entwurf einen Hinweis.
- **Prüfseite:** Die Quelle steht als anklickbarer Link („Quelle: …“) über dem Entwurf, auch bei Videos; Zutaten-Abschnitte erscheinen als kleine Überschrift; fehlen Schritte, hilft „Schritt hinzufügen“.
- **Zutatenliste:** Der erste Abschnitt bekommt die Überschrift „Zutaten“, sobald ein späterer einen Titel hat; kein zusätzlicher Strich unter Überschriften; Text sitzt mittig zwischen den Linien.
- **Übernehmen und bearbeiten:** Verlässt man den Editor ohne zu speichern, ist es wieder ein Entwurf (das Rezept wird gelöscht), solange es nicht geändert wurde.
- **Herkunft:** Rezepte aus Videos nennen ihre Quelle („Aus einem YouTube-Video“, „Von Pinterest“ …) und verlinken sie.
- **Portionen:** Herunter- und hochrechnen ohne Grenze: ab 1 in Halbierungen (1 → ½ → ¼), nach oben beliebig.
- **Teilmengen in Schritten:** Nimmt ein Schritt nur einen Teil einer Zutat („die Hälfte der Milch“, „250 ml Milch“ von 500 ml), zeigen seine Zutaten im Kochmodus und beim Drucken diesen Teil, und „die restlichen Zutaten“ zeigen den Rest (250 ml statt 500 ml).

- Video sound goes to Whisper with a language: the caption's headings, else `KH_RECIPE_LANGUAGE`, else German. A transcript
  under 5 words or a well-known Whisper silence phrase ("Thank you", "Thanks for watching", ZDF subtitle credit, ...) counts as empty.
- The helper's title is left out of the text when it is a stand-in ("Video/Photo/Post/Reel by ...", "... von ...") or the
  description starts with it (TikTok, cut with "..."); the caption's first line names the recipe.
- Text drafts: Kochheft's own format first, then the AI; the rule-based caption reader is the fallback when no AI is set up
  or it is unavailable or out of quota (a structured caption is then finished instead of waiting).
- A recognized recipe without servings and yield gets 4 (`DEFAULT_SERVINGS`) and the draft warning `servings_guessed`;
  one without steps gets the warning `no_steps`.
- Review page: the source is a clickable link above the draft (also for videos); ingredient sections show as small headings;
  "Add step" appends a step (PATCH `step.index` equal to the number of steps appends).
- Ingredient list: the first group gets the heading "Ingredients" once a later one has a title; no divider under headings;
  row text is centred between its lines.
- "Save and edit" opens the recipe with `?edit=true&khDraft=<id>`; leaving the editor unsaved calls
  `POST /api/kh/drafts/{id}/revert` (deletes the recipe, the draft is ready again; 409 `recipe_changed` once it was
  changed, `approved_at` is the recipe's last change after approval).
- Origin: a recipe from a video link says its site (YouTube, TikTok, Instagram, Facebook, Pinterest) and links to it.
- Servings scaler: halves below one serving (1 → ½ → ¼) and no upper limit.
- Step shares: `GET /api/kh/amounts/{id}` also returns `stepShares` (step place, referenceId, fraction), worked out from the
  steps as they are now: a part word before the name (half, third, quarter, "zwei Drittel"; vague ones like "etwas" give
  none) or a linked step amount, and in a "remaining ingredients" step what earlier steps left. Cook mode's linked
  ingredients, the print view and "Du brauchst:" show that share; a range keeps its whole amount.

## [v1.10] - 2026-12-06

**Kurz gesagt:**
- **Video-Links:** Wer einen eigenen Video-Helfer betreibt (nicht Teil von Kochheft), kann TikTok-, Instagram- und YouTube-Links teilen: Beschreibung, bei Bedarf auch der Ton (mit Whisper), wird zum Entwurf; der Link bleibt die Quelle. Auch Pinterest-Links gehen dann über den Helfer: Verweist ein Pin auf eine Rezeptseite, wird diese Originalseite gelesen und ist die Quelle. Den Ton versteht Whisper auf Deutsch und Englisch. Standardmäßig aus, Einstellung und Schnittstelle in der README.
- **Whisper:** Der Spracherkennungs-Dienst braucht weniger Speicher (Standardgrenze 1,5 GB statt 2 GB, nach dem Entladen des Modells etwa 170 statt 860 MB).
- **Zutaten:** Mehr Platz in der Zutatenliste: Menge und Einheit rechtsbündig in einer festen Spalte, die Zutat daneben, Hinweise klein darunter, dünne Linien zwischen den Zeilen.
- **Einheiten:** Wer nichts eingestellt hat, sieht jetzt Kürzel (ml statt Milliliter, EL statt Esslöffel), auch auf der Einkaufsliste und im Druck. „Lang“ unter Einstellungen bleibt lang; die Wahl „Wie hinterlegt“ entfällt.
- **Saubere Quelle:** Geteilte Links verlieren Tracking-Anhängsel (`?utm_source=…`, `?igsh=…`, `?si=…`), damit die Quelle des Rezepts kurz bleibt; bei Pins steht der Pin-Link zusätzlich als Notiz „Gefunden auf Pinterest“ im Rezept.
- **Titelbild vom Video-Helfer:** Bietet der Helfer das Titelbild des Beitrags an, wird es das Bild des Rezepts (ohne Bild bleibt der Entwurf wie bisher).
- **Fortschrittsbalken:** Beim Erkennen eines Entwurfs zeigt ein Balken den Schritt und, beim Umwandeln von Ton in Text, die ungefähre Restzeit (`KH_WHISPER_SECONDS_PER_MINUTE`, Standard 45).
- **Ohne KI lesen:** Gut gegliederte Texte (Überschriften wie „Zutaten“ und „Zubereitung“, Zutaten mit Mengen, nummerierte Schritte) liest Kochheft jetzt selbst, auch Beschreibungen von Videos und Pins; die KI liest nur, was nicht passt.

- Rule-based caption reader (`mealie/kh/drafts/caption.py`): a text draft that has a title, at least 2 ingredient lines and
  1 step (German or English headings, amount lines, numbered steps) is read without AI, after Kochheft's own format and
  before the AI; the video helper's "full recipe" check uses the same reader, so such captions need no sound either. With `KH_RECIPE_LANGUAGE` set, a caption whose
  headings are in another language (or don't tell) still goes to the AI, so it is translated as before.
- Shared links are stored without tracking parameters (`clean_link`): helper hosts keep only the post (YouTube and Facebook
  watch links their `v`), other sites lose `utm_*`, `fbclid`, `gclid`, `igsh`, `igshid`, `si`, `share_id` and the like.
  A pin read from its recipe page gets the recipe note "Gefunden auf Pinterest" / "Found on Pinterest" with the pin link.
- The helper's answer may carry `image_url` (`/api/image/...` only, no `..`, `image/*`, up to 5 MB); it is stored as the
  draft's first original, so approving makes it the recipe image (a pin page's own picture wins). A failing image never
  fails the draft.
- Drafts being recognized report `stage`, `stageSince` and `stageUntil` (migration kh0021, also in the backup's datetime
  list), cleared when they finish: fetching, sound, transcribing, recipe. The list and the review page show a progress bar;
  during transcribing of video sound the end is `duration` times the new `KH_WHISPER_SECONDS_PER_MINUTE` (default 45).
- With the video helper, Pinterest links are read through it too: a pin that links to a recipe page is imported from that original page, which becomes the source; other pins use their description.
- Optional video helper (D103): `KH_VIDEO_HELPER_URL` and `KH_VIDEO_HELPER_TOKEN` (both empty = off). A video link alone
  becomes a link draft; recognizing asks only that address for title and description (Bearer token, 150 s/330 s
  limits), turns them into the text, and with no recipe in it (fewer than two ingredient lines) and Whisper set up
  downloads the one-time audio path (`/api/audio/...` only) and appends the transcript. The link stays the recipe's
  `orgURL`. New draft errors `video_helper_unreachable` and `video_helper_failed`, features answer `videoHelper`,
  system check row "videoHelper". The helper itself is not part of Cookbook; interface in the README.
- Whisper service in the compose file: `cpus: 2`, `MALLOC_ARENA_MAX=2`, `MALLOC_TRIM_THRESHOLD_=131072` (measured on an
  Intel i5: about 860 MB kept after unloading the model without them, about 170 MB with them) and the memory limit
  default 1536m (model small peaks around 1.1 GB).
- Recipe page ingredients: fixed 6.5rem amount column (right-aligned), 1rem gap, 12px row padding and a thin divider
  line in the theme's border colour between rows; cook mode uses the same component.
- Unit style: nothing chosen now means short (abbreviation), Mealie's per-unit "use abbreviation" flag no longer decides
  the display; the settings row has two choices (short, long). Stored choices are kept, no migration.

## [v1.9.3] - 2026-12-03

**Kurz gesagt:**
- **Sicherheit:** Updates für zwei Bausteine, die Rezepttexte aus dem Netz säubern (lxml-html-clean, DOMPurify); an der Bedienung ändert sich nichts.

- lxml-html-clean 0.4.6 -> 0.4.7 (backend) and DOMPurify 3.4.17 -> 3.5.0 (frontend, `^3.4.18`) close the Dependabot
  alerts; both sanitise HTML from imported recipes.

## [v1.9.2] - 2026-12-03

**Kurz gesagt:**
- **Cloud-Backup:** Die Einrichtung nimmt die Antwort von rclone jetzt so an, wie rclone 1.76 sie ausgibt, auch mit einem Zeilenumbruch davor.
- **Einrichtungs-Assistent:** Der Schritt „Prüfen“ zeigt jetzt auch das freiwillige Backup in der Cloud, mit dem Befehl zum Einrichten in dein eigenes Cloud-Laufwerk.
- **Sicherheit:** Updates für Werkzeuge, die nur beim Bauen der App gebraucht werden; an der App ändert sich dadurch nichts.

- `kh/ops/cloud_backup.sh connect` accepts the base64-wrapped answer of `rclone authorize` 1.7x (`eyJ…`) as well as the
  plain token JSON, also after an empty line or the "--->" line; anything else is still refused.
- Setup wizard, step "Prüfen": a hint row for the optional cloud backup (`cloudBackup`, set up on the host with
  `kh/ops/cloud_backup.sh connect` and `on`).
- Overrides for cross-spawn and tar close the Dependabot alerts; build tooling only.

## [v1.9.1] - 2026-12-02

**Kurz gesagt:**
- **Schutz gegen Bots:** Kochheft bremst jede Absender-Adresse, die zu viele Anfragen schickt, und lässt nur 5 Anmeldeversuche pro Minute zu. Nach 5 falschen Passwörtern ist ein Konto 1 Stunde gesperrt statt 24 Stunden.
- **Sicherer im Browser:** Sicherheits-Header bei jeder Antwort, keine Suchmaschinen, die API-Beschreibung ist für Fremde aus.
- **Passwörter:** überall 8 bis 72 Zeichen, auch beim Zurücksetzen.
- **Weniger nach außen:** Das Vorschaubild für Links kommt aus der App statt von GitHub; Fotos werden nachweislich ohne GPS-Ort gespeichert.
- **Betrieb:** Uploads höchstens 100 MB, Logs begrenzt, der Port lässt sich aus dem WLAN nehmen (`KH_BIND`); `tunnel.sh on` wartet, bis Kochheft bereit ist.
- **Backup in der Cloud:** Auf Wunsch geht einmal pro Woche das neueste Backup verschlüsselt in dein Google Drive (`kh/ops/cloud_backup.sh`, ausgeschaltet, bis du es einrichtest; Kochheft sieht dort nur seine eigenen Dateien).

- Security (D101, after a check against `docs/kh/WEB-STANDARDS.md`): a guard at the web entrance (`mealie/kh/guard.py`) adds
  nosniff, a same-origin referrer policy, no framing by other sites, a permissions policy and noindex to every answer
  (HSTS on HTTPS) and answers 429 after 1,200 requests a minute per sender address (Cloudflare's CF-Connecting-IP behind
  the tunnel) and after 5 tries a minute at login and password reset (`KH_RATE_LIMIT_MINUTE`, `KH_LOGIN_LIMIT_MINUTE`,
  0 = off). `robots.txt` disallows everything. Compose: `API_DOCS=false` (also hides `/redoc` and `/openapi.json`),
  `MAX_UPLOAD_SIZE_MB=100`, `SECURITY_USER_LOCKOUT_TIME=1`, log rotation (3 × 10 MB) for every service, `KH_BIND` for the
  published port. Passwords need 8 to 72 characters when reset or created by an admin too (bcrypt ignores bytes after 72).
- Link previews use the app's own `icon.png`; a test proves draft photos and recipe images are stored without EXIF/GPS.
  A quiet "private family cookbook" note under the login form.
- Supply chain: 5-day `minimumReleaseAge` for pnpm (like `exclude-newer` for Python); build-tool overrides for minimatch,
  ws, terser and node-forge (cross-spawn 7.1 and tar 8 follow once past the cooling window); third-party actions pinned to
  commit SHAs, `contents: read` by default and `packages: write` only for the jobs that push; CI service images and the
  backup image pinned by digest.
- Weekly encrypted cloud backup (D102, opt-in): `kh/ops/cloud_backup.sh connect|on|off|status|run` uploads the newest backup, age-encrypted
  with the USB copy's public key (it refuses without one, so nothing leaves unencrypted), plus the locked key and the restore guide, to a
  rclone remote (Google Drive with scope `drive.file` by default, `kochheft:Kochheft-Backups`). The nightly job at 3:50 uploads only when the
  newest cloud copy is older than `KH_CLOUD_EVERY_DAYS` (7) and keeps the newest `KH_CLOUD_KEEP` (8). rclone 1.76.0 runs from an image pinned
  by digest; the login lies in `kh/ops/rclone/` (not in the repo). `connect` uses rclone's remote authorization (the browser step runs on
  another computer) and needs an own Google client ID, as rclone's shared one is being retired.
- `kh/ops/tunnel.sh on` waits until Mealie is healthy instead of stopping right after `docker compose up`.
- README: notes for Ubuntu Server (user name `admin` refused, set the time zone) and for an Uptime Kuma that runs in Docker
  on `127.0.0.1` only.

## [v1.9] - 2026-11-29

**Kurz gesagt:**
- **Kochbuch gestalten:** Im Kochbuch unter ⋮ → PDF wählst du Format (A4, A5, Quadrat, eigene Maße, hoch oder quer) und wie die Rezepte stehen: Foto links und Rezept rechts, Foto oben oder nur Text – für das ganze Buch und pro Rezept.
- **Kapitel:** eigene Kapitel mit Bild, Rezepte verschieben und mit einer Suche nach dem Titel neue Rezepte dazuholen.
- **Deckblatt und Rückseite** mit eigenen Bildern, dazu ein Vorwort. Die Vorschau zeigt Doppelseiten und passt auf Handy, iPad und Mac.
- **PDF für alle:** „Als PDF herunterladen“ macht das Buch auf eurem Server genau in der gewählten Größe – auch am iPad und in Safari.
- **Groß ansehen:** Eine Doppelseite in der Vorschau antippen und blättern.
- **KI-Schlüssel-Liste geprüft (Stand 29.11.):** Mistral fällt raus (die Schnittstelle gibt es dort nicht mehr kostenlos), die Hinweise zu Groq, OpenRouter, SambaNova, Cloudflare und NVIDIA sind aktualisiert.
- **Alle ohne Hinweise übernehmen:** Im Eingang speichert ein Knopf alle fertigen Entwürfe ohne Hinweis auf einmal, praktisch nach einem großen Notizen-Import.

- Book designer (D99, spec `docs/kh/specs/2026-11-29-kochbuch-editor-design.md`): the print settings gain `format`
  (a4/a5/square/custom with `widthMm`/`heightMm` 80–420), `landscape`, `layout` (spread/top/text, default `top` as
  before), `foreword`, `cover` (null, "own" or a recipe slug whose photo is ours), `backText`, `backImage`, `chapters`
  (null = one per first category) and per recipe `layout`. Own pictures for cover, back and chapters:
  `PUT/GET/DELETE /api/kh/cookbooks/{id}/print/images/{cover|back|chapter-<id>}` (checked like draft photos, WebP
  under `<data>/kh/books/<id>/`, removed with the cookbook). "+ Add recipe" gives a recipe the cookbook's category
  (one-category cookbooks). The preview shows spreads; the print uses the same pages with `@page size` of the format.
  "Neu in Kochheft" 1.9.
- Server PDF (D100): `POST /api/kh/print/pdf` takes the book's HTML document (preview pages, `kh-print.css`, `@page`
  rule; at most 5 MB) and returns the PDF made by WeasyPrint 70. Its fetcher reads only recipe photos and the own
  pictures of cookbooks the user may see, straight from the data folder; nothing else is fetched. One PDF at a time.
  The image gains Pango, HarfBuzz-subset, Roboto and DejaVu (about 15 MB). The print CSS has a `display: block`
  fallback for spreads, fixed picture shares on cover and back and the back text placed at the foot, so browser print
  and server PDF match. "Print directly" stays.
- Spread zoom: tapping a spread in the preview shows it large in a full-screen dialog with paging (buttons, arrow keys).
- Security (upstream check, no new Mealie release after 3.31.0): authlib 1.9.5 → 1.9.9 (JOSE and OAuth advisories of
  14.–17.11.), pypdf 7.1.0 → 7.2.0 (memory use of crafted PDFs, advisories of 18. and 26.11.; taken ahead of the five-day
  `exclude-newer` cooling window with an exception for pypdf only, to be removed from 02.12.).
- Free AI keys checked on 2026-11-29 on the providers' own pages: Mistral removed (its free mode has no API access any
  more), notes updated for Groq (photos only the preview model), OpenRouter (20 a minute), SambaNova (two free models),
  Cloudflare (fixed answer form only some text models) and NVIDIA (no credits any more). Checked and not added:
  Cerebras (needs a card), GitHub Models (retired), Hugging Face (credits must be bought), OVHcloud (free only without
  a key, which Mealie requires), Alibaba (90 days, no free vision).
- Intake: "Save all without hints" approves every ready draft without warnings one after the other, with the AI's and
  the Notes folder's categories, without force (new possible doubles stay).

## [v1.8.1] - 2026-11-29

**Kurz gesagt:**
- Ist das KI-Kontingent aufgebraucht, schlagen Entwürfe nicht mehr fehl: Sie warten („Wartet auf KI – Kochheft macht morgen ab 9:00 von selbst weiter“) und laufen dann von allein weiter. Ein großer Import kann so einfach über mehrere Tage gehen.

- Drafts wait for AI quota (D98): a used-up quota or no reachable provider (`quota_exceeded`, `ai_unavailable`) sets
  the new status `waiting` with `retryAt` (the earliest end of a provider's pause, else `KH_DRAFT_RETRY_MINUTES`,
  default 30) instead of `failed`. A scheduler job (every 5 minutes) claims due drafts and recognizes them one after
  the other per person; retry ("Try now") and discard work for waiting drafts. New column `retry_at` on `kh_drafts`
  (migration kh0020, also in the backup's datetime list). The inbox badge leaves waiting drafts out.

## [v1.8] - 2026-11-29

**Kurz gesagt:**
- Neu: **Fehler melden**. Unter Mehr → Hilfe oder direkt an einer roten Fehlermeldung schreibst du, was nicht klappt, gern mit Bildschirmfoto. Die Admins bekommen eine Mitteilung und finden alles unter Einstellungen → Gemeldete Fehler.
- Auch **Tipps und Ideen** lassen sich so schicken.
- **An die Entwickler:** Ein Fehler oder Tipp kann öffentlich auf GitHub landen. Kochheft zeigt vorher genau, was gesendet wird, warnt, dass es öffentlich wird, und schickt selbst nichts – du sendest es auf GitHub mit deinem eigenen Konto ab.

- Problem reports (D97): `POST /api/kh/reports` (form `text` up to 2000 characters, `page`, optional `file` checked like
  draft photos) for every account; page, release (`kh_version`), User-Agent and the reporter's name go along. The
  group's admins get a push (D75) and a bell entry (kind `bug_report`) and list, tick off and delete reports under
  `/api/kh/admin/reports` (photo at `/{id}/photo`). New table `kh_bug_reports` (migration kh0019), photos in
  `<data>/kh/reports/`. More → Help → "Report a problem", Settings → "Reported problems" for admins, and a "Report"
  button on red error messages. "Neu in Kochheft" 1.8.
- Reports have a kind, `bug` or `idea` (form field `kind`, bell kinds `bug_report`/`idea_report`, push title "Neuer
  Tipp"/"New idea"). "To the developers" (admins' list, and More → About for everyone) opens GitHub's new-issue page
  of `KH_SOURCE_URL` with the `kh-fehler`/`kh-idee` issue form prefilled (`what`/`idea`, `version`, `device`) after a
  public-visibility warning and a tick; nothing is sent by Kochheft. The issue forms got the warning, and their
  "steps" and "problem" fields are optional now.

## [v1.7] - 2026-11-29

**Kurz gesagt:**
- Sicherheitsupdates für Werkzeuge, mit denen das Frontend gebaut und getestet wird.
- Weniger falsche Hinweise beim Prüfen: „Lachs“ im Schritt passt jetzt zu „Lachsfilets TK“, „Spinat“ zu „Rahmspinat“.
- Alte Schreibweisen wie „Eßl“, „Teel.“ und „Pckg.“ werden als Einheit erkannt.
- Gewürze ohne Menge („Pfeffer“, „Salz, Pfeffer“) gelten nicht mehr als „Menge nicht erkannt“.
- Einheiten nach Wunsch: Jede Person wählt unter Einstellungen, ob Einheiten kurz (EL, g), ausgeschrieben (Esslöffel, Gramm) oder wie hinterlegt stehen (Migration kh0017).
- Rezeptfoto antippen oder anklicken zeigt es groß; Pfeile, Pfeiltasten oder Wischen blättern durch alle Fotos, „×“ oder Esc schließt.
- Zutaten in zwei Spalten wie bei Chefkoch: links Menge und Einheit, rechts Zutat und Hinweis. Zeilen wie „Für den Boden:“ oder „Teig:“ werden beim Einlesen zur Überschrift der nächsten Zutat und stehen fett zwischen den Gruppen.
- Sammlungen: „Mehr → Sammlungen“ zeigt jetzt eine Liste deiner Sammlungen (zum Beispiel „Auflauf“); Antippen öffnet die Rezepte der Sammlung. Dort bearbeitest oder löschst du sie über das Menü ⋮. Die alte Verwaltungsseite (zum Sortieren) ist im ⋮-Menü der Liste unter „Sammlungen verwalten“.
- Ordner aus Notizen importieren: Ein neuer Kurzbefehl (Anleitung in der README) schickt jede Notiz eines Ordners als eigenen Entwurf; beim Prüfen ist die Kategorie mit dem Namen des Ordners vorgewählt (oder neu vorgeschlagen).
- Bei „Ausgeschrieben“ stehen auch kg und l ausgeschrieben („Kilogramm“, „Liter“).
- Auch Fotos in den Schritten öffnen sich groß.
- Teilst du Text und Fotos zusammen, wird daraus ein Entwurf mit beidem; mehrere Freigaben hintereinander werden höchstens zwei auf einmal gelesen (`KH_DRAFT_MAX_PARALLEL`), die übrigen warten.
- „Sammlungen“ heißen jetzt **Kochbücher**, so wie in Mealie. Ein Kochbuch zeigt alle Rezepte einer Kategorie; ein Rezept kann in mehreren stehen.
- Beim Prüfen stehen jetzt auch die Kategorien, die die KI aus deinen vorhandenen gewählt hat; die Kategorie des Notizen-Ordners kommt dazu, statt sie zu ersetzen.

- Review hints: "ingredient not used" also matches compound words either way ("Lachs" in a step, "Lachsfilets TK" in
  the list; "Spinat" and "Rahmspinat"), parts of 4 letters or more.
- Old unit spellings ("Eßl", "Essl.", "Teel.", "Pckg.") are read as Esslöffel, Teelöffel and Packung, without new
  aliases in the database.
- Review hints: a line without amount of at most two words and no digit ("Pfeffer", "Salz, Pfeffer") means "to
  taste" and no longer counts as an unread amount.
- Tapping or clicking the recipe photo opens it large; arrows, arrow keys or swiping go through all photos, × or Esc
  closes it (Mealie's lightbox, now also on Kochheft's recipe page).
- Unit style per person: Settings → Units chooses short (EL, g), spelled out (Esslöffel, Gramm) or as stored per unit
  (new column `units` on `kh_user_navigation`, migration kh0017).
- Ingredients in two columns like Chefkoch (amount and unit on the right-aligned left, food and note on the right),
  `RecipeIngredientListItem` has a `columns` prop. Heading lines ("Für den Boden:", "For the base:", "Teig:") become
  the `title` of the next line when the amounts are read (`merge_section_titles`) and show bold between the groups.
- Security: Dependabot alerts fixed through pnpm `overrides` in `frontend/pnpm-workspace.yaml` (tinypool 2.2.0,
  glob 14.0.6, minimatch 11.0.5, uuid 11.1.1; all transitive build and test tooling). Secret scanning's three AWS
  findings are Mealie's scraped test pages and are closed as "used in tests".
- Collections: More → Collections opens a list of the collections (page `/g/<group>/sammlungen`); tapping one opens its recipes. The collection page has a ⋮ menu with Edit and Delete (people who organize). Mealie's management page (`/cookbooks`, for reordering) moved to "Manage collections" in the list's ⋮ menu; `/cookbooks?new=1` opens the create dialog.
- Notes folder import: `POST /api/kh/drafts/share` takes an optional form field `folder` (trimmed, at most 100
  characters) stored on the draft (new column `folder` on `kh_drafts`, migration kh0018). The review preselects the
  category of that name (any case) or proposes a new one, made when the recipe is approved (the approve body accepts a
  category with a name only). A shortcut for a whole folder is described in the README.
- Photos inside the steps (recipe page and cook mode) open large too; tapping one opens it in the lightbox.
- Unit style "Long" now spells out kg and l as Kilogramm/Liter (English: kilogram(s), liter(s)).
- Share shortcut: text and photos of one share become one draft (the photos are the recipe photos, the first one the
  main photo); `KH_DRAFT_MAX_PARALLEL` (default 2) limits how many drafts are recognized at the same time, the others wait
  as working drafts and are not taken for interrupted.
- "Collections" are called cookbooks again (German "Kochbücher"), as in Mealie; the address `/sammlungen` stays.
- Review: the categories start as the ones the recognition chose from the group's existing categories (Mealie's
  organizer step; before, they were saved but not shown), and a Notes folder's category is added to them once instead
  of replacing them.

## [v1.6] - 2026-11-25

**Kurz gesagt:**
- Auf GitHub steht jetzt zu jeder Version, was neu ist, mit einer deutschen Kurzfassung.
- Die Warnzeichen für Unverträglichkeiten auf den Rezeptkarten laden schneller.
- Admins finden „Automatische Updates“ jetzt auch unter Einstellungen → Familie & Verwaltung.
- Ein Image-Name für alle Geräte (Raspberry Pi, Mac, PC).
- Die fertigen Kurzbefehle gibt es jetzt auch auf Englisch: „Import to Cookbook“, „Add to shopping list“ und „Cookbook timer“.

- One image name for every machine: CI now builds amd64 and arm64 itself (arm64 on GitHub's arm64 runner, with its own
  upgrade test) and joins them under the plain tag `vX.Y`. `vX.Y-amd64` and `vX.Y-arm64` still exist, installs on
  them update as before; an install on the plain tag updates along plain tags. `release.sh` no longer builds anything
  on the Mac, it sets the tag, waits for CI and checks the three tags.
- Release notes on GitHub: every changelog section starts with a short German summary ("Kurz gesagt"), and
  `release.sh` creates the GitHub release with that section as its notes. The releases from v0.0-rc.1 to v1.5 were
  added afterwards.
- Settings: admins find the "Automatic updates" checkbox under Family & administration as well (it stays in the
  admin site settings).
- Ready-made English shortcuts: "Import to Cookbook", "Add to shopping list" and "Cookbook timer" are built in as
  the `KH_*_SHORTCUT_URL_EN` defaults, so English people get "Add shortcut" instead of the manual steps.
- The allergen marks on the recipe cards load faster: only the ingredient lines are read, not whole recipes, and each
  ingredient text is checked once.

## [v1.5] - 2026-11-25

**Kurz gesagt:**
- Kochheft gibt es jetzt auf Deutsch und Englisch; die Sprache wählt jede Person selbst und sie gilt auf allen Geräten.
- Alle Einstellungen stehen auf einer Seite („Mehr“ → Einstellungen), dazu zehn Farben: eine gilt für die ganze Installation, und jede Person kann sich eine eigene aussuchen.
- Neu: Schlagworte für Rezepte – beim Hinzufügen werden passende vorgeschlagen, und „Schlagworte vorschlagen“ ordnet schon vorhandene Rezepte zu.
- Siri versteht ganze Sätze („zweimal Butter auf die Aldi-Liste und Tampons auf die dm-Liste“), auf Deutsch und Englisch.
- Ohne Verbindung zum Server bleiben alle Rezepte, der Wochenplan und die Wünsche lesbar; Änderungen an der Einkaufsliste werden später nachgeschickt.
- Außerdem: Fotos beim Rezept-Import lassen sich umsortieren, die Einkaufsliste lässt sich umbenennen, und es gibt viele kleine Korrekturen an Texten und Anzeigen.

Kochheft in German and English (in English: Cookbook), one settings page, own colours, tags, Siri with whole
sentences and use without a connection. Checked with a security, an AI-usage and a code review and on a fresh install
in both languages.

- English shopping and ingredient lines: "2 slices of cheese" and "2 cups of flour" read the food without the "of".
- Browser-check fixes: the first setup starts with the language, then the colour; the long "already set up" button wraps
  at phone width; the setup summary shows language and colour; menu paths in texts and the README match the current
  menus; the dialogs of the start page follow one another at once (tour, then the intolerance question); the settings
  page lists "Suggest tags" for people who organize and keeps the appearance label readable on phones; More calls its
  group "Browse" (was "Collection"); Siri: a list named in the sentence ("Aldi list", "at Aldi") that does not exist is
  answered with "no such list" instead of using the default list.
- Fewer AI requests: a link page without recipe data is read by the AI once (not twice, and never as an empty stub),
  a long recognition no longer counts as interrupted and cannot be retried while it runs, tag suggestions survive
  an unusable answer or a used-up quota and remember in your browser which recipes were asked ("Ask again" clears
  the list), a too-long or malformed request is not sent on to the next provider, and no provider retries on its own.

- English food knowledge: nutrition aliases and piece/density weights know English food names and units (tbsp, tsp,
  cup, oz, lb, clove, ...), the season calendar has English names, and amount reading understands "about", "to" and
  "some" next to the German words.

- Settings: one page (More → Settings, also from your name and the Settings entry of the side menu) with the parts
  Me, On this device, Family & administration and Advanced. Language, design and the simple view moved there from More;
  Mealie's profile hub is only linked for admins. Four texts of Mealie's profile hub that were English or named Mealie
  are now Kochheft's own, in German and English.
- Account types: Family (default, incl. collections, categories, tags), Administration and Admin replace the tick
  list when an admin creates or edits a person and in the setup assistant's family step; single ticks stay under
  "Set individually", other mixes show "Custom selection". People who join through an invite link are Family accounts
  (they can organize categories and tags). In the simple view, Settings is shown directly under More.
- "Is there anything you cannot eat?" is asked once per account (with the add-on Allergens) after the tour and before
  the news; the setup assistant can fill it in for each new person.
- Colour: ten accent colours (Sage, Forest green, Teal, Blue, Indigo, Purple, Berry, Tomato red, Terracotta, Mustard), each
  readable in light and dark. The first setup picks the installation's colour (also used on the sign-in page); every
  person can choose their own under Settings → Colour, kept on their account for all devices. The logo follows the
  colour; the home-screen icon keeps the installation's, and so does the manifest's theme colour.
- Tags: 24 starter tags (German or English, by the installation's language) are made once per family; own and deleted
  tags are respected. Adding a recipe suggests tags from the existing ones (rules without AI: quick, vegetarian,
  vegan, with meat, with fish), shown as removable chips in the review. New button "Suggest tags" on the tags page
  proposes tags for recipes without any (rules, and on request the AI, 10 recipes at a time); only what is ticked is
  saved. The allergen rules and substitution hints now know English ingredient words too (so English recipes are not
  called vegan with eggs or fish).
- Everything the server says (Siri and share-shortcut answers, push messages, "switched off" refusals, the first shopping
  list's name) comes in the person's language: account choice, then browser language, then the installation's, then German.
  Siri in English: "Milk and butter are on your Aldi list." The ready-made shortcut links are per language
  (`KH_IMPORT_SHORTCUT_URL_EN`, `KH_SIRI_SHORTCUT_URL_EN`, `KH_CLOCK_SHORTCUT_URL_EN`; none for English yet, the setup page
  shows the manual English steps). Shopping tiles know English food words.
- Language: only Deutsch and English. A person's choice is saved on their account and follows them to every device;
  without a choice the browser's German or English is used (else English). The first setup starts with the choice of the
  language for the installation, which also names the home-screen app. In English the app is called "Cookbook".
- Mealie's "Kochbücher" / "Cookbooks" are called "Sammlungen" / "Collections" in menu, page and buttons.
- Calendar subscription: the calendar is named "Kochheft - <household>" and the meal types in the entries follow the
  language of the link (German "Abendessen: ...", English "Dinner: ..."; German when the link carries none). The dialog
  now says to create or copy the link while Kochheft is open under its public address.
- About Kochheft: a "Neuigkeiten" button and a short "What leaves the house?" section from the README table "What goes
  where".
- Shopping list: a tap on the list name (or "Rename" in the lists sheet) renames it; needs a connection.
- Adding recipes from several photos: arrows move a photo earlier or later, in the intake form and in the draft review;
  the first photo becomes the recipe photo.
- Third-party notices: the QR code library `uqr` (MIT) was missing and is listed now.
- Sub-pages (settings and everything linked from More, the planner's own pages, the admin area) get a back arrow at the top:
  back in the history, or to More / the tab's page when opened directly, because the Dock and home-screen app has no
  back button.
- The side menu ends with "Customize" (pencil) which opens the same ticks as Settings > Side menu.
- The hint under "Our oven" no longer overdraws itself; hints under inputs get a normal line height.
- The clock timer now also works on the Mac (Shortcuts app, Safari and the Dock app, Chrome too), with its own set-up steps.
- Appearance: System / Light / Dark per device instead of one toggle (More > Account and Settings); "System" follows the
  device live. Earlier choices carry over.
- Offline for everyone (the add-on "Offline recipes" stays, on by default, as an opt-out): all recipes of the household
  (text, amounts and the one main photo in the small size, about 20 MB at most, oldest dropped first), the recipe lists,
  the week and the wishes stay readable without a connection. They load quietly in the background after sign-in and
  whenever the server is back.
- A banner "No connection to the server - changes will be sent later" shows while the server is not reachable. The app
  checks every 25 seconds while the page is visible (and at once when the device goes online/offline); when the server
  answers again the banner goes, queued shopping changes are sent and the shopping list, the week and the recipes refresh.
- Without a connection "Create" and the intake form are disabled ("Needs a connection") instead of failing.
- "Hey Siri, Add to the shopping list" understands whole sentences in German and English: amounts said as words
  ("zweimal Butter", "one liter", "3-mal", "3x"), a leading "Setz/Schreib/put/add ..." and a trailing "drauf/on it",
  "-Einkaufsliste" and "shopping list", and several stores in one sentence ("Butter auf die Aldi-Liste und Tampons auf
  die dm-Liste"). Siri answers with one sentence per list.

## [v1.4.4] - 2026-11-23

**Kurz gesagt:**
- Fehlerbehebung: Teilt man eine Notiz mit mehreren Fotos und Text (z. B. aus der Notizen-App) in Kochheft, kommt jetzt alles zusammen an und das Rezept wird richtig erkannt. Vorher kam nur das erste Foto an.

- Share shortcut: a note shared with its photos (e.g. from the Notes app) becomes one draft with all its photos (up
  to `KH_DRAFT_MAX_IMAGES`, more are named as skipped) and its text, which the AI reads together with the photos.
  Before, only the first photo arrived and the text was dropped, so the AI found no recipe.

## [v1.4.3] - 2026-11-20

**Kurz gesagt:**
- Fehlerbehebung: Die erste Einrichtung wurde auf einer frischen Installation durchgespielt; Einführung und Texte der Einrichtung sind stimmiger.
- Siri: Beim ersten „Auf die Einkaufsliste“ einer neuen Familie wird die Liste „Einkaufsliste“ einfach angelegt.
- Auf Android wird nicht mehr der Apple-Kurzbefehl zum Teilen angezeigt, weil Kochheft dort direkt im Teilen-Menü steht.

- First run checked on a fresh install: the admin gets the tour after the setup wizard instead of the "New in
  Kochheft" cards; the wizard says Kochheft instead of Mealie and keeps its short header up to 1280 px.
- Siri: the first "Auf die Einkaufsliste" of a new family makes the list "Einkaufsliste" instead of answering
  "Es gibt noch keine Einkaufsliste"; a list asked for by name still has to exist.
- Phone setup: Android no longer shows the Apple share shortcut (Kochheft is in Android's own share menu), and the
  key step names the button as it is labelled ("Schlüssel erstellen").

## [v1.4.2] - 2026-11-20

**Kurz gesagt:**
- Die Kurzbefehle zum Importieren und für Siri lassen sich auf jeder Installation direkt hinzufügen; Adresse und Schlüssel dafür kann man auf der Einrichtungsseite kopieren.
- Siri und der Import antworten immer mit einem gesprochenen deutschen Satz, auch bei Fehlern.
- Mit Siri genügt „Milch und Butter bei Rewe“: Die Artikel landen auf der richtigen Einkaufsliste, ein einziger Kurzbefehl reicht für alle Listen.

- The share-import and Siri shortcuts are built in like the clock timer: "Add shortcut" works on every install;
  both ask for address and key when added.

- Shortcuts read errors (D88): the Siri shopping route and the share route always answer with a spoken German
  `message` at the top level, also on errors (no list, unknown list, nothing understood, add-on off, video link, file
  too large); `detail` and the status codes are unchanged. The share route also says "Ist im Eingang: 3 Entwürfe".
- Siri shopping list (D87): say the store ("Milch und Butter bei Rewe") and the article lands on that list, so one
  shortcut serves all lists; without a store the list changed last is used, a `list` field still wins.
- Phone setup (D86): under "Add shortcut" the address and the key the shortcut asks for are copy boxes (the key is
  created there with one click; several keys are possible, named "(2)" and so on); also shown when no ready-made
  link is set.

## [v1.4.1] - 2026-11-20

**Kurz gesagt:**
- Ändert sich die Adresse von Kochheft, bekommt die Familie einmal einen Hinweis und der Admin eine Warnung.
- Ein einziger Kurzbefehl „In Kochheft importieren“ nimmt Fotos, PDFs, ZIP-Dateien, Textdateien, Links und Texte an und erkennt selbst, was es ist.
- PDFs mit Text oder gescannte PDFs werden zu Rezeptentwürfen.

- Address change (D85): Kochheft notices a new `BASE_URL`; the system check warns the admin for 60 days, everyone gets
  a "New address" card once (and a push message) pointing to the phone setup page, which now names the address the
  shortcuts ask for.
- One share endpoint (D84): `POST /api/kh/drafts/share` takes `file`, `text` and `url` in one request and decides
  itself (photo, PDF, ZIP or text file, one link, text), so the iOS shortcut needs no branches; the README now
  describes one recommended shortcut, "In Kochheft importieren".
- PDFs (D84): a PDF with text becomes a text draft, a scanned one a photo draft from its embedded page images; also in
  the file import and inside ZIPs (new library pypdf 7.1.0, BSD-3-Clause; `KH_PDF_MAX_PAGES`, default 20).

## [v1.4] - 2026-11-19

**Kurz gesagt:**
- Einfache Ansicht: Für jede Person gibt es größere Schrift, eine kurze Leiste und ein kurzes Menü (Rezepte, Einkaufsliste, Woche, Mehr).
- Neu (als Zusatzfunktion): „Saison“ zeigt auf der Startseite, was gerade Saison hat, samt passenden Rezepten.
- Die Einkaufsliste lässt sich über einen QR-Code oder einen NFC-Sticker öffnen.
- „Unsere Notiz“: zu jedem Rezept kann der Haushalt eine eigene Notiz schreiben, auch im Kochmodus.
- Die erste Einrichtung kennt jetzt Kochheft: Zusatzfunktionen, Familienmitglieder und eine kurze Systemprüfung.

- Simple view (D79): per person (More > Account, or the admin on the user page) larger text, a short bar and side menu
  (Recipes, Shopping list, Week, More), no filters on the start page, More with Show more; new column `simple`
  (migration kh0014), `PUT /api/kh/admin/navigation/{user_id}`.
- Season (D80): add-on `season` (off) with a start page row of what is in season in Germany and matching recipes
  (`GET /api/kh/recipes/season`).
- Shopping list by QR code and NFC (D81): on the setup page a printable QR code of `/einkauf`, writing NFC stickers in
  Chrome on Android, steps for iPhone.
- Our note on a recipe (D82): one note per recipe and household under the recipe head and in cook mode, in the text
  export ("Unsere Notiz:") and the import; new table `kh_recipe_notes` (migration kh0015); handed to the heir on
  account deletion. The 1.4 news has four cards.
- First-time setup knows Kochheft (D83): three new steps (add-ons as big preset cards, family with temporary
  passwords, a compact system check), German seed data only where the group has none, a summary of the Kochheft
  choices, buttons for the device setup and notifications on the last page; More > Settings > Setup assistant (admins)
  opens it again without touching what is set. News cards can be for admins only (`admin: true`).

## [v1.3] - 2026-11-19

**Kurz gesagt:**
- Neue Einkaufsliste mit Kacheln, eine Liste pro Laden; sie funktioniert auch ohne Netz, Änderungen werden später gesendet. Mit „Immer im Haus“ merkt sich Kochheft, was immer da ist.
- „Hey Siri, setz Milch auf die Einkaufsliste“ und ein Kurzbefehl zum Importieren aus jeder App über das Teilen-Menü.
- Wochenplan: „Woche vorschlagen“, Wunschliste („Das wünsche ich mir“) und Teilen der Woche als Text.
- Mitteilungen aufs Handy: Wochenplan, Erinnerung am Abend (z. B. Auftauen), Einkaufsliste, Wünsche.
- Neues Einrichten für jedes Gerät, „Neuigkeiten“ nach einem Update, Einführung für neue Personen und viele Vereinfachungen bei Kochmodus, Menü und Rezeptprüfung.
- Rezepte lassen sich als Text teilen und exportieren, Konten ohne E-Mail sind möglich, und beim Löschen eines Kontos bleiben die Rezepte der Familie erhalten.

- Flows simplified (D76): the bar at the bottom gets a "Week" tab (meal plan, only with the add-on), cook mode uses
  the whole screen, the inbox lists waiting drafts first and folds the add form, no-AI drafts offer "Type it yourself",
  failed drafts leave the inbox count, the draft review keeps "Accept" at the bottom and has one "Makes 12 muffins" row,
  More is sorted into Plan, Collection, Settings (own page), Help and Account, the meal plan starts on Monday and has a
  button "All to shopping list", the week suggestion fits a phone, and the 1.3 news has six cards instead of eleven.
- Delete account (D78): deleting an account (by an admin or by yourself under More > Account) keeps the person's recipes,
  lists, meal-plan entries, comments and cooked entries in the household, handed to another person who is shown in the
  dialog; favorites, ratings and settings go. Refused for the last admin and the last person of a household.
- Set up Kochheft (D68): a page under More (`/aufs-handy`) with short steps per device (iPhone, iPad, Android, Mac,
  other computers) for the home screen or Dock, the shopping list as its own icon, a key for shortcuts, the import and
  Siri shortcuts and the Clock timer; a question on each new device after sign-in; the introduction got steps for
  sharing and setup. New settings `KH_IMPORT_SHORTCUT_URL` and `KH_SIRI_SHORTCUT_URL`, in `/api/kh/features` as
  `importShortcutUrl` and `siriShortcutUrl`.
- "What's new" (D69): cards with the news after an update, under More → What's new for all versions; new column
  `news_seen` (migration kh0011); new people see the introduction instead.
- Notifications (D75): per person and household, push messages for the meal plan, an evening reminder with
  thaw and prepare hints, the shopping list, wishes, the inbox and news; More → Notifications. New tables
  `kh_push_subscriptions` and `kh_notification_settings` (migration kh0013), new dependency pywebpush (MPL-2.0).
- "What do I cook this week?" (D70): in the meal planner "Suggest a week" proposes a dinner for each free day from
  what you cook often, what you have not cooked for long, wishes and favorites; swap single ones, then apply.
- Phones stay upright (D71): a phone held sideways shows "Please turn your phone upright" over the app (iPads and
  computers are not affected); an installed Android app also asks the system to lock portrait.
- Wish list (D72): "I wish for this" on a recipe; the planner lists the household's wishes, a tap on a day plans one
  as dinner and ends the wish. New table `kh_recipe_wishes` (migration kh0012).
- Share the week (D73): "Share the week" in the planner sends the planned days as text.
- Cook mode on a landscape iPad or a computer (D74): ingredients on the left with the current step's ones
  highlighted, the step on the right; phones and portrait unchanged.
- Shopping and cooking made simpler (D77): recipe ingredients without a linked food show their unit under the name and
  join the matching tile; "2 milk" keeps the unit already on the list and only shows a short note instead of opening
  the sheet; 2 to 5 stores are chips under the title; "Add to shopping list" lists the store used last first. In cook
  mode "You need" writes the amount first, the last step has one "Done - cooked" button (and "Just close"), and
  timers are named "Step 3 · 20 Min".
- Shopping list without network (D63): `/einkauf` opens from the last loaded state when there is no signal; ticking
  off, adding, amounts, properties, urgency and notes work and are sent in order when the network is back (a banner
  says so). Needs the add-on "Offline recipes"; switching it off or signing out removes the stored lists.
- "Always in the house" (D65): a switch in the shopping detail sheet, or long-press on a tile, marks a food as
  always in stock for the household (new `POST /api/kh/shopping/on-hand`, also for members who may not organize);
  such tiles show a small house and sit at the end of their department, and "Add to shopping list" on a recipe
  leaves those ingredients unticked.
- "Hey Siri, add milk to the shopping list" (D64): a Shortcut sends what you say to `POST /api/kh/shopping/add`
  (with your API token); "milk and 2 butter" become two items on the list you name or the one used last, and Siri
  reads back what stands on which list.
- Whole week onto the shopping list (D66): described in the README; Mealie's meal planner already adds the shown
  days with their servings to a store list of your choice and leaves out what is always in the house.
- Start page rows "Often cooked" and "Not cooked for a while" (D67), from the recipes you marked as cooked.
- Recipes as text (D61): "Share as text" in the recipe menu (share, copy or save as `.txt`, for the servings you choose)
  and "Export as text files" in the cookbook view (ZIP with one text per recipe, photos optional).
- File import (D62): the intake takes `.txt`, `.md` and ZIP files (texts and photos, up to 100 drafts and 50 MB
  unpacked); texts exported by Kochheft are read without AI.
- Shopping list with tiles (D60): own page `/einkauf` with one list per store, red tiles for what is missing, details
  (amount, properties, urgency) when writing down, own home-screen icon and an Android shortcut; Mealie's page stays
  as the classic view (`?klassisch=1`).
- Accounts without e-mail (D53): the admin can leave the e-mail empty; the person signs in with the user name.
  Everyone the admin creates chooses their own password at the first sign-in. "Reset password" on the sign-in page
  shows only with mail sending set up, otherwise "ask the admin". With mail sending (new `KH_SMTP_*` settings):
  a welcome mail with a link to choose the password, and the admin switch "e-mail address required" with a confirm link.
- Comments are back under every recipe (D54); Mealie's household and recipe switches still turn them off.
- Servings: a section title like "Zutaten für 6 Portionen" follows the chosen servings; "2 Eigelbe" and
  "2 Eiweiß" in a step grow with the eggs.
- Pages read without AI, like Chefkoch: a first step "Für 12 Muffins." becomes the yield, steps are linked to the
  ingredients they name (the amount shows behind "Milch" again), and "Birne(n)", "Ei(er)", "Prise(n) Salz" are read
  right. Recipes imported before stay as they are; import them again to get this.
- Reviewing a new recipe (D55): tap the title, an ingredient or a step in the preview and change it right there; below
  it, "Wohin kommt das Rezept?" sets categories and a cookbook, or makes a new one.
- Share the shopping list (D56): "Teilen" sends the open items, one per line, to WhatsApp, Notes, Reminders or
  Bring! through the phone's share sheet; without one the list is copied.
- Import from any app's share sheet (D57): `/r/create/url?recipe_import_text=…` puts the text into the intake, also
  through the sign-in; a link, or a short app message with one link (as Chefkoch or Rezeptwelt share), is read as a
  link. The README shows the iOS shortcut.
- Own sidebar (D58): under More each person ticks what their side menu shows; saved per account.
- First-sign-in tour (D59): the admin ticks "Mit Einführung" when creating an account; six short cards after the first
  steps, "Überspringen" bottom left, and "Einführung ansehen" under More.
- Drafts and the first-steps pages no longer show Mealie's extra English "request failed with status 409" message next
  to their own (e.g. next to the duplicates warning).
- Cook mode starts at the first step again after it was finished, and the last step offers "Fertig und als gekocht
  markieren".

## [v1.2.1] - 2026-11-18

**Kurz gesagt:**
- Fehlerbehebung: Nach einem Update werden alte Programmdateien gelöscht, damit der Speicher nicht vollläuft.
- Vor einem Update wird geprüft, ob genug Platz frei ist; sonst wird nichts verändert und es wird in der nächsten Nacht erneut versucht.

- An update now deletes the older Kochheft images and keeps only the new one and the fallback. Every release is
  about 1.5 GB and they used to pile up until Docker's disk was full; on the Mac mini that stopped the restore test.
- Before an update Kochheft checks that Docker has at least 4 GB free (`KH_UPDATE_MIN_FREE_GB`). With less it
  stops before changing anything and says so; automatic updates report it and try again the next night.

## [v1.2] - 2026-11-17

**Kurz gesagt:**
- Der Kurzbefehl für den Uhr-Timer heißt jetzt „Kochheft Timer“ und lässt sich ohne Einstellungen hinzufügen (nur iPhone und iPad).
- Haushalt wechseln: Eine Person kann mehreren Haushalten angehören und ohne neues Passwort zwischen ihnen wechseln.
- Anleitung für den KI-Anbieter Gemini Schritt für Schritt; die Anmeldeseite heißt jetzt „Kochheft“.

- The clock timer shortcut is now called "Kochheft Timer" (was "KH Timer"), so it is clear in the Shortcuts app what
  it belongs to. A device that already uses "KH Timer" keeps its stored name.
- Kochheft comes with the ready-made "Kochheft Timer" shortcut: More → Timer shows "Add shortcut" without any setting;
  `KH_CLOCK_SHORTCUT_URL` can still name another one.
- Switch household (D52): the admin can give a person further households, also in other groups, under More →
  Household access; the person switches under More → Switch household without a password. Each household gets its
  own linked account, so what someone adds belongs to the household they are in. Linked accounts always have the main
  account's rights; unlinking takes them.
- The AI provider page has a step-by-step Gemini guide, open while no provider exists: its button opens the provider
  window already filled in and also makes the "Gemini Reserve" (same key, second free model), so only the key is left
  to paste; both are tested on their own. Free places and providers carry "(free)" or "(trial
  credits)" in bold.
- The sign-in page says "Kochheft" and links only to Kochheft's own source (`KH_SOURCE_URL`); Mealie's sponsor link
  and all "Docs" buttons to Mealie's documentation are gone.
- More → Timer offers the clock timer on iPhone and iPad only; Android and computers see a short note instead, since
  they have no Shortcuts app.

## [v1.1] - 2026-11-15

**Kurz gesagt:**
- Kochheft baut auf der neueren Mealie-Version 3.31 auf, mit 23 veröffentlichten Sicherheitskorrekturen und neuen Funktionen wie Zubereitungsdauern bei Schritten.
- Viele Fehlerbehebungen nach einer gründlichen Prüfung: Zeiten und Mengen werden richtig gelesen, Allergene werden genauer erkannt, und große Fotos bremsen kleine Server nicht mehr.
- Das Menü „Mehr“ ist auch auf dem iPad quer und am Computer erreichbar; Tasten und Beschriftungen sind größer und besser lesbar.
- Updates und Backups auf USB-Stick sind robuster.

- Based on Mealie v3.31.0 (was v3.29.0): 23 published security fixes, newer libraries (Pillow 13, SQLAlchemy 2.1 and
  others with known vulnerabilities fixed), instruction durations and weekly meal plans. Mealie's migrations run beside
  Kochheft's own as a second head (D24); the unused `cook_time` column moves into the cook time Mealie shows.
- Mealie's new sanitizer keeps Kochheft's step marks (tap a time, amounts in brackets); printed ingredient lines and
  the recipe header go through Mealie's safe inline HTML.
- Fixed after a full audit: timers read "1/2 Stunde" and "1 1/2 Stunden"; ingredient lines read "1.000 g" and
  "ca. 200 g"; allergen words fill gaps (Cheddar, Rührei, Eiweiss, Pizzateig, Langusten) and drop false alarms
  (Tamarinde, Insekten, Milcheiweiß as egg); compounds weigh like their last part (Weizenmehl like Mehl); a 48 MP
  photo no longer stops a small server; video links inside text and links without https are recognized; a stored
  add-on switch from a newer version is ignored instead of breaking pages.
- From 840 px the side menu ends with "More", so add-ons, system check and the oven, nutrition and clock settings are
  reachable on iPad landscape and computers (D51). "I don't tolerate" never shows empty boxes after a failed load.
  Saved recipes answer after 4 s on weak Wi-Fi; the alarm sound unlocks on the end of a tap; Enter cannot send a
  draft twice.
- Second audit round: approving a draft whose follow-up step fails no longer leaves a duplicate recipe, and a double
  tap on "retry" starts one recognition; an update interrupted after the switch (closed terminal, signal) rolls back,
  and a nightly update stopped by a signal is tried again instead of being skipped; a full USB stick makes room
  first and says "Laufwerk voll"; voice commands stop when the app goes to the background; allergen marks retry
  after a failed load; a failed add-on load no longer slows every page change; larger buttons and labels for
  touch and screen readers; manual nutrition values read "1.200" as 1200.
- Operations: a failed or damaged backup copy never keeps a backup's name; a keep count of 0 or a typo deletes
  nothing; .env values may contain & and |; relative recordings in the hardware test; the release gate fails when no
  older image can be loaded instead of skipping the upgrade test.

## [v1.0.1] - 2026-11-10

**Kurz gesagt:**
- Kleine Verbesserungen bei den KI-Einstellungen: ein kurzer Hinweis erklärt, wie man einen Anbieter hinzufügt, und die Liste der kostenlosen Schlüssel zeigt an, was schon eingerichtet ist.

- AI settings: Mealie's audio provider select is gone (it only served Mealie's video import, which Kochheft refuses);
  instead a short note explains how to add a provider with a key, that the top provider of the list does text and the
  top one that reads images does photos and screenshots, and that recordings go to the local Whisper add-on.
- The list of free key places ticks itself off: a place shows "set up" when one of your providers uses its address,
  and says that one provider is enough, more are a reserve. The provider list now also carries the address (never
  the key).

## [v1.0] - 2026-11-09

**Kurz gesagt:**
- Aus Küchenhelfer wird Kochheft, mit neuem Logo und neuen App-Symbolen.
- Nährwerte pro Portion stehen auf der Rezeptseite.
- Allergene werden aus den Zutaten erkannt („wahrscheinlich, ohne Gewähr“); jede Person kann angeben, was sie nicht verträgt, und bekommt eine Warnung. Dazu Austauschvorschläge.
- Zusatzfunktionen lassen sich einzeln ein- und ausschalten, z. B. Einkaufsliste und Wochenplan.
- Neu: optionaler Telegram-Bot, Sprachbefehle im Kochmodus (Test), Rezepte aus Audio- und Videodateien über Whisper; Videolinks von Instagram, TikTok & Co. werden nie heruntergeladen.
- Unter „Mehr“ gibt es eine Systemprüfung und die Einstellung für automatische Updates.

The big update (D45 to D49): phase 6 plus everything of phases 7 and 8 that needs no decision, under the new name.

Renamed to Kochheft (formerly Küchenhelfer, D49), with a new logo and app icons. Only what users see changed; the `kh` folders, `KH_*` variables,
container names and image name stay, so running installs and updates keep working.

Nutrition and allergens (Phase 6, D44):

- Recipe page: block "Nährwerte pro Portion (ca.)" from the BLS 4.0 table (Max Rubner-Institut, CC BY 4.0, shipped in the
  image). It counts lines with an amount and a matched food, shows "from n of m ingredients" and "without: ...", and says
  "estimated" until the matching is confirmed. Values entered by hand in Mealie win. More -> "Show nutrition" hides it.
- More -> Nutrition: confirm the matching once per ingredient and set a piece weight; it applies to all recipes.
- Allergens: the 14 EU groups are detected from the ingredients by fixed rules, always "probably, without guarantee".
  They can be corrected per recipe ("not correct", "Add an allergen").
- More -> "I do not tolerate" per account: the recipe page warns with the names, recipe cards show a mark.
- Substitution hints from a standard list plus the household's own rules; "Save as variant" makes a copy "(ohne ...)"
  and leaves the original unchanged.
- New additive migration `kh0005`. The table can be rebuilt with `uv run python -m mealie.kh.nutrition.build_bls`.

Add-ons (D46, D48):

- More -> Add-ons (admins change, per household): the big areas shopping list and meal planner can be switched off,
  with the presets "Only recipes", "Recipes and shopping list" and "Everything with meal planner"; without the shopping
  list the bottom bar has three places. Family cookbook, duplicates, fan-oven brackets, nutrition, allergens,
  substitutions, offline recipes, clock timer, share links, Telegram, Whisper and voice commands can be switched too.
  Switched-off features leave the interface; their data stays. Migration `kh0007`.

Sharing, video and voice (Phase 7, D45):

- Telegram bot (optional, off): links, texts and photos from allowed chats become drafts; polls by itself, no open port.
- Video links (Instagram, TikTok, YouTube, Facebook) are never fetched (D5): the description or a screenshot makes the
  draft, the link stays its source. Mealie's video downloader yt-dlp is removed.
- Own audio and video files become drafts through an optional local Whisper service (speaches); migration `kh0006`.
- Profiles leicht, normal, stark, lokal and `kh/ops/hardware_test.sh`, which proposes one.
- Voice commands in cook mode as a test switch ("weiter", "zurück", "Timer", "stopp"); recognition runs in the browser
  with Vosk, the German model is served by the app itself.
- Local AI (for example Ollama) only as an untested guide, `docs/kh/LOKALE-KI.md`.

Operation and publishing (Phase 8, D45):

- More -> About: version, Mealie notice, AGPL-3.0, source link and the third-party list.
- Checkbox "Automatic updates" in the admin settings, read by `auto_update.sh` (which now keeps its nightly job when
  switched off) and a status line in the app.
- More -> System check for admins: a traffic light per point and a first-start list.
- README: what you need (measured), what goes where, maintenance checklist; legal checklist `docs/kh/RECHT.md`;
  issue templates.
- CI: licence scan of all Python and npm packages, secret scan of the whole history with gitleaks, CI on every push.

## [v0.4] - 2026-11-08

**Kurz gesagt:**
- Familienkochbuch: „Als Buch drucken“ mit Vorschau, Titelseite, Inhaltsverzeichnis und eigenen Einstellungen; Einzelrezepte lassen sich als Rezeptkarte drucken.
- Fotos kommen nur ins Buch, wenn „Das Foto ist von uns“ angehakt ist.
- Bei Backofen-Temperaturen steht automatisch die Umluft-Temperatur in Klammern.
- „Doppelte Rezepte“ zeigt mögliche Doppelungen, etwa nach einem Umzug aus einer anderen App.

Family cookbook and moving house (Phase 5, D43):

- "Print as book" on a Mealie cookbook opens an editor with a live preview: title, subtitle, title page, contents with
  recipe numbers, order, description, notes, fan-oven brackets and, per recipe, in the book / with photo / servings.
  Print or "Save as PDF" on the Mac and the iPhone (Share -> Print). Settings are saved per cookbook for every
  device; only the own household can change them, others can print.
- Single recipes print as a recipe card (recipe menu -> Print).
- Photos enter the book only with "The photo is ours" (photos you took yourselves).
- Fan-oven brackets: "180 °C (Umluft 160 °C)" after each oven temperature in the steps, following the oven chosen
  under More -> Our oven. The difference is 20 °C; nothing below 100 °C is converted; the stored text never changes.
- More -> "Duplicate recipes" lists possible duplicates (optionally only recipes with an import tag) so you can keep
  both or delete one after a migration from another app.
- New additive migration `kh0004` for the book settings and duplicate decisions.
- Docs: how to move from another app with Mealie's migrations.

## [v0.3] - 2026-11-08

**Kurz gesagt:**
- Kochmodus: ein Schritt nach dem anderen in großer Schrift, mit den Zutaten des Schritts, und der Bildschirm bleibt an.
- Mengen stehen direkt bei den Zutaten im Schritt und passen sich der gewählten Portionszahl an.
- Zeiten in den Schritten lassen sich antippen und starten einen Timer; mehrere Timer laufen gleichzeitig und klingeln.
- Optional kann ein Timer an die Uhr-App des iPhones übergeben werden.
- Die zuletzt geöffneten 30 Rezepte sind auch ohne Verbindung lesbar.

Cook mode (Phase 4, D41, D42):

- Cook mode shows one step at a time in large type with big Back and Next buttons, swipe and arrow keys, a bar of
  segments (up to 12 steps) and the ingredients of the step ("You need:"). "All steps" shows Mealie's list; the screen
  stays on while you cook.
- Amounts stand next to ingredient names in the steps ("melt the butter (200 g)"), following the chosen factor; the
  stored text never changes.
- Times in the steps ("10 Min.", "1,5 Stunden", "20-30 Min.", "eine halbe Stunde") can be tapped and start a timer.
  Several timers run at once and survive sleep, reloads and page changes; a thin bar shows them on every page, and a
  timer that runs out rings and vibrates until "Off" (2 minutes at most). A range rings at the lower end and offers
  "more min." up to the upper end.
- Where a step uses only part of an ingredient, the share stands in brackets ("half of the flour (125 g)", "the
  rest of the flour (125 g)").
- Optional "Put on the clock" button hands a timer to the iPhone's Clock app through a Shortcut named "KH Timer"
  (More -> Timer), so it rings on a locked phone, too. The switch explains the setup; with `KH_CLOCK_SHORTCUT_URL`
  set, it links straight to the shared Shortcut.
- The last 30 recipes you opened and their photos open offline, with a hint; signing out deletes them.

## [v0.2] - 2026-11-08

**Kurz gesagt:**
- Neue, ruhige Oberfläche in Grün und eine übersichtlichere Rezeptseite mit Foto, Zeiten und Portionen zum Anpassen.
- Unten gibt es eine Leiste: Rezepte, Eingang, Einkaufsliste, Mehr.
- Rezepte hinzufügen und Entwürfe prüfen ist jetzt eine einzige Seite („Eingang“).
- Mengen werden ohne KI richtig gelesen und schön angezeigt; „Skalieren“ rechnet auch für Backformen und „Ich habe nur …“.
- Mehrere KI-Anbieter lassen sich in einer Reihenfolge einstellen; bei einer Störung geht es mit dem nächsten weiter, und eine Glocke meldet es.
- Backups erklären sich selbst, und der Ort der Sicherungskopie lässt sich später ändern.

The new interface (D38): everyday use first, in the look "Salbei", with a calm recipe page.

- A calm green instead of Mealie's orange, the device's own font (San Francisco on iPhone and iPad), a light
  header and the name Küchenhelfer; hints, warnings and errors in tones that stay readable. Browsers fetch the new
  colors right after the update.
- On phones and upright iPads a bar at the bottom: Recipes, Intake with the number of waiting drafts, Shopping list
  and More, which holds everything the side menu had. From 840 px (iPad landscape, computer) the side menu stays,
  with the same destinations, also after an iPad is turned; "What can I cook?" is Mealie's recipe finder.
- The shopping list tab opens the household's list directly when there is only one, for everyone in it.
- Adding a recipe and the drafts are one page now, the intake; the old addresses lead there.
- The start page says when drafts wait for a review; recipe cards show no stars.
- The recipe page: the photo with back, favorite and a menu ⋯ (edit, mark as cooked, view original, meal plan, print, delete),
  title and origin, the times as tiles and the amount with − and +, which scales ingredients and steps of recipes
  with parsed ingredients. "Add to shopping list" sits under the ingredients, "Start cooking" at the bottom. No stars,
  comments, "last made", category and tag chips or unit switch; editing, cook mode and printing stay Mealie's.

Amounts (Phase 3, D39):

- Importing reads German amounts without AI: fractions, decimals with a comma, ranges, EL, TL, Prise, Pck., Msp.,
  Stück and more; missing German units are added once, unknown foods stay text.
- Amounts in the step text are linked to their ingredient; the review shows them tinted and taps unlink them, and
  they follow later edits of the text.
- The recipe page scales the step text too, in cook mode and print; "Scale" offers servings, "I only have …" and
  baking pans, with a hint when times may change.
- One display for all amounts: fractions, rounded grams, kg and l from 1000, halves of pieces with a tip for half an
  egg, 3 TL as 1 EL, ranges at both ends, pinches that stay.
- The review warns about unrecognized or unusual amounts, times over a day, odd temperatures, unused ingredients and
  amounts converted from American units.

AI priority list and bell (D39):

- Any number of AI providers in an order set with ▲▼; a request moves on to the next when a quota is used up, a key is
  invalid, a model is gone or a provider is down, and a failing one is skipped for a while. Each provider shows its
  state, e.g. "quota used up until 9:00", and whether it reads images; Küchenhelfer sets Mealie's default and image
  provider from the list in every group, and photos go only to providers whose test read an image, or untested ones.
- After the update the list starts where requests went so far: the default provider first, the image provider next;
  a new provider joins at the end.
- A bell next to the search for everyone who manages AI providers, with messages such as "Gemini: quota used up until
  9:00. Now using Groq." and one message when no AI is reachable, until one answers again; the intake tells the family
  when no provider is free or none is set up. A draft no provider could read says "No AI reachable", and a draft names
  every provider that read it.
- Under the AI providers, ten places to get free keys, with the date they were checked.

Backups explain themselves, and their copy can move:

- Next to the backups, on the USB stick and in the backup folder, lie `LIESMICH.txt`, a step-by-step guide to
  get the recipes back (reinstall, decrypt, restore, check), and `CLAUDE.md`, the same for Claude Code started
  in that folder. Both are renewed when they change; the short guide on sticks set up earlier is replaced.
- Changing where the copies go, later too: on a Mac a double-click on `kh/ops/backup-ort-aendern.command`, elsewhere
  `kh/ops/backup_copy.sh on` without a folder. It shows the place now, how to prepare a stick or disk and the
  plugged-in drives; the first copy, guides included, goes there right away, and on a Mac the result shows. The old
  place keeps its copies. On purpose only on the machine itself, not on the website.

## [v0.1.1] - 2026-11-01

**Kurz gesagt:**
- Rezepte lassen sich über einen Kurzbefehl im Teilen-Menü von iPhone und iPad direkt an Kochheft schicken.
- Ohne Verbindung wird jetzt klar gesagt, dass keine Verbindung besteht, statt „keine Entwürfe“ zu zeigen.
- Gewählte Fotos erscheinen als kleine Vorschau und lassen sich wieder entfernen.

Recipes from the share menu, and clearer messages when the connection drops.

- Share shortcut for iPhone and iPad (D37): links, texts and photos from the share menu go straight to the
  drafts, with a revocable API token per device; the guide shows how to build it and share it with the family.
- Without a connection, the drafts list and the review say so and try again by themselves, instead of
  "no drafts" or "not found".
- Chosen photos show as small previews on the intake page and can be removed again.

## [v0.1] - 2026-11-01

**Kurz gesagt:**
- Neue Rezepte werden vor dem Speichern geprüft: Kochheft liest Link, Text oder Fotos im Hintergrund, und man vergleicht das Original mit dem Ergebnis und speichert, bearbeitet oder verwirft.
- Mögliche doppelte Rezepte werden angezeigt, nie automatisch gelöscht.
- Gespeicherte Rezepte zeigen, woher sie stammen, mit Weg zurück zum Original.
- Rezepte können automatisch ins Deutsche übersetzt werden.
- Backups bringen Entwürfe auch auf einer neuen Installation vollständig zurück.

Phase 2: every new recipe gets a review before it is saved (D35).

- **Add recipe** takes a link, a text or photos; Mealie's import pages lead there too. The recipe is
  recognized in the background and waits as a draft under "Drafts (n)" for anyone in the household.
- The review shows the original next to the result (one below the other on a phone, side by side on an
  iPad), with Save, Save and edit, Discard and Try again.
- Possible duplicates (same link, similar title, the same ingredients) are pointed out, never deleted.
- A saved recipe shows where it came from, with a way back to its original.
- AI: Google Gemini with a free key, entered in Mealie's group settings; the guide explains how and
  lists what goes where.
- The review shows the picture a link brought and the yield with its amount ("4 personen"), and takes
  servings and yield before saving, e.g. 1 and "Springform Ø 26 cm".
- Recipe language (D36): with `KH_RECIPE_LANGUAGE=German` whatever the AI reads is translated into German;
  recipes already in it cost no extra request.
- Backups restore drafts intact, also into a new install: Mealie's restore now keeps JSON columns and the
  approval date, builds every migration branch and, on Postgres, resets every id counter (marked `KH:`).
- New optional settings `KH_DRAFT_*`, `KH_DUPLICATE_*` and `KH_RECIPE_LANGUAGE`, see `kh/ops/.env.example`.

## [v0.0.2] - 2026-10-31

**Kurz gesagt:**
- Die Sicherungskopie auf den USB-Stick geht jetzt auch ohne Passwort; bei der Einrichtung wird einmal gefragt.

The copy to a USB stick also works without a password (D33).

- `backup_copy.sh on` asks once whether the copies get a password (j/n). Without one they are
  normal Mealie backups (`KH_BACKUP_COPY_KEY=none`), copied as they are and compared with the original.
- The guide says what to do when a stick without a password gets lost.

## [v0.0.1] - 2026-10-31

**Kurz gesagt:**
- Neu: nächtliche, verschlüsselte Kopie der Backups auf einen USB-Stick oder ein anderes Laufwerk, damit die Rezepte auch bei einem Defekt des Rechners erhalten bleiben.

Second backup location on a removable drive (D32, D33).

- Encrypted copy of the backups on a USB stick or another drive (`kh/ops/backup_copy.sh on|off|status|run|decrypt`):
  every night at 3:45 am, encrypted with age, the newest `KH_BACKUP_KEEP` copies stay. The private key lies on
  the drive, locked with a password that is stored nowhere. Without the drive, or when the folder lies on this
  machine's own disk, the job writes nothing and reports it. Encrypted, because a Mealie backup holds the backup
  service's API key in plain text.
- `backup_copy.sh decrypt` checks a copy: while the same backup is still on this machine, it compares
  the decrypted copy with it instead of replacing it.
- On macOS the copy runs as a LaunchAgent with `/bin/dash`, which needs Full Disk Access once: macOS locks
  removable drives for background jobs and SSH.
- The backup image now contains age (BSD-3-Clause).
- Release images carry `kh/ops/nightly_job.sh` (scheduling shared by the nightly update and the copy) and
  `kh/ops/backup_copy.sh`; `check_bundle.sh` refuses an image without them.

## [v0.0] - 2026-10-31

**Kurz gesagt:**
- Erste Version für die Familie: läuft auf dem Mac mini, auch von unterwegs erreichbar, mit täglichen Backups und automatischen Updates.
- Anmeldungen bleiben 30 Tage gültig, ohne dass man die App öffnen muss.
- Rezepte werden nicht über öffentliche Links geteilt, solange das nicht eingeschaltet ist; Familienkonten werden per Einladungslink angelegt.
- Mit einem Installationsskript lässt sich Kochheft neu einrichten.

First release for the family (phase 1, PLAN.md section 5). It runs on the Mac mini with access from
outside, daily backups and automatic updates; new installs follow the guide in `docs/kh/README.md`.
The install test on a fresh Raspberry Pi follows later (D30).

- Access from outside through a Cloudflare Tunnel (`kh/ops/tunnel.sh on|off|status`); it only starts
  if self sign-up is off and no account still uses Mealie's default e-mail.
- Logins stay valid for 30 days without opening the app (`KH_TOKEN_TIME`; Mealie's default is 48 hours).
- `tunnel.sh` rejects a pasted install command right away and asks for the key alone.
- Mealie's RAM is capped (`KH_MEMORY_LIMIT`, default 2 GB), so it can share a machine with other services.
- Automatic updates to stable releases (`kh/ops/auto_update.sh on|off|status|check|run`): on by default,
  nightly at 4 am, always through `update.sh`. Release images carry the ops files (`/app/kh-bundle`).
- `update.sh` also refreshes the backup service and a running tunnel after a successful switch.
- `update.sh` exits with 4 (was 1) when it stops before changing anything, so the nightly update
  tries the same version again instead of skipping it.
- On macOS the nightly update is a LaunchAgent instead of a cron job: macOS lets `crontab` write
  only with Full Disk Access, which SSH sessions lack.
- Uptime Kuma push URLs work when pasted with the example query Uptime Kuma shows
  (`?status=up&msg=OK&ping=`); before, every report counted as down.
- The backup service reaches Uptime Kuma on the same machine as `host.docker.internal`, also on Linux.
- Restore test (`kh/ops/restore_test.sh [backup.zip]`): restores the newest or the given backup with
  `restore.sh` into a throwaway install running the same image and checks that every recipe and file is back.
- Share links are off by default (`KH_SHARE_LINKS=false`): the recipe menu shows no "Share", and public
  recipe pages by token answer 404. Recipe downloads keep working.
- New groups show no Mealie announcements (links to Mealie's docs); the switch in the group settings stays.
- Küchenhelfer's own code starts: backend in `mealie/kh/`, frontend as the Nuxt layer `frontend/kh/` (D26);
  `GET /api/kh/features` tells the frontend which switches are on.
- `tunnel.sh on` also refuses to go online while a group or household is public, so recipes never
  become readable without login by accident.
- New installs: `kh/ops/install.sh <image>` asks where the backups go (D32) and under which address the
  app opens, writes `.env`, starts everything and creates the backup key. Release images carry it.
- Install guide in German and English in `docs/kh/README.md`; family accounts by invite link in
  `docs/kh/familienkonten.md` (D31).

## [v0.0-rc.2] - 2026-10-30

**Kurz gesagt:**
- Vorabversion zum Ausprobieren des Update-Tests; noch nicht für die Familie gedacht.

Second release candidate, to try out the upgrade test in CI. Not meant for the family yet.

- Upgrade test (D23): the release workflow installs the previous release with self-made test
  recipes and a test image, updates with `update.sh` and compares; only then the amd64 image is
  pushed. Also runs by hand: `kh/ops/upgrade_test.sh <old-image> <new-image>`.
- `update.sh`: the rollback image is named after the compose project, so a test install never
  replaces the rollback image of the real one.

## [v0.0-rc.1] - 2026-10-30

**Kurz gesagt:**
- Vorabversion zum Ausprobieren der Veröffentlichung; noch nicht für die Familie gedacht.

First release candidate, to try out the release pipeline. Not meant for the family yet:
phase 1 is not finished (no tunnel, no install guide, not tried on the Pi).

- Base: Mealie v3.29.0, brought in through the `upstream` remote; Mealie's code is unchanged.
- `kh/ops`: one compose setup for Mac and Pi; `.env.example` holds placeholders only.
- Backup service: daily backup through Mealie's backup API, copy to a second location,
  retention, restore, optional Uptime Kuma notification.
- `update.sh`: update to another image with backup, database snapshot, health and recipe
  checks, and automatic rollback.
- CI: Mealie's backend and frontend tests plus tests of the ops scripts; release images for
  amd64 (CI) and arm64 (Mac).
