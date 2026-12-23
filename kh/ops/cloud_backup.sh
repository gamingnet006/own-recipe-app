#!/bin/sh
# KH: weekly encrypted copy of the newest backup to the owner's cloud drive (PLAN.md D102), so a copy
# survives a fire or theft. Only age-encrypted files leave the house, encrypted with the public key of
# the USB copy (D33); rclone runs in a pinned Docker image. Off by default.
# Usage: kh/ops/cloud_backup.sh connect|on [<remote:folder>]|off|status|run [--scheduled]
set -eu

# Loads the helpers of backup_copy.sh (encrypt, valid_key, in_backup, ...), which itself loads update.sh
# (setting, set_env_value), backup.sh (put_guide, prune, push) and nightly_job.sh (schedule, report).
# Loaded first, so the usage, fail, stop_run and main defined below take precedence over theirs.
load_helpers() {
  set -- --lib
  . "$(dirname "$0")/backup_copy.sh"
}
load_helpers

# rclone 1.76.0 (MIT), pinned by digest (release of 2026-11-06)
RCLONE_IMAGE=rclone/rclone:1.76.0@sha256:7cbeec24a44f206067597c0368be4de90ae19a64d5113c7d1938bd737a81e466
CONF_DIR=rclone  # rclone's config (the cloud login), private to this user
REMOTE_NAME=kochheft
DEFAULT_TARGET=$REMOTE_NAME:Kochheft-Backups
WORK=""  # temporary folder of a run, mounted into rclone's container

JOB_SCRIPT=cloud_backup.sh
JOB_LABEL=kuechenhelfer.cloud-backup  # launchd label of the nightly job on macOS
JOB_MARK='# kh-cloud-backup'
JOB_HOUR=3  # after the USB copy at 3:45, before the update at 4:00
JOB_MINUTE=50
JOB_SHELL=/bin/sh  # no removable drive here, so no Full Disk Access (unlike backup_copy.sh)
JOB_PUSH_SETTING=KH_BACKUP_PUSH_URL  # the same Uptime Kuma monitor as the backup
LOG=cloud_backup.log

usage() {
  echo "Aufruf: kh/ops/cloud_backup.sh connect|on [<remote:ordner>]|off|status|run [--scheduled]" >&2
  exit 2
}

# Stops with a clear reason.
fail() {
  echo "Cloud-Backup: $1" >&2
  exit 1
}

# Ends a run with a clear reason, in the log and at Uptime Kuma.
stop_run() {  # message
  report down "Cloud-Backup: $1"
  exit 1
}

# Runs rclone in its pinned image as the current user, with the config folder (and the temporary
# folder of a run, read-only) mounted. Stdin stays closed: rclone must never wait for an answer.
rclone_run() {  # rclone arguments...
  docker run --rm --user "$(id -u):$(id -g)" -v "$(pwd)/$CONF_DIR:/config/rclone" \
    ${WORK:+-v "$WORK:/work:ro"} "$RCLONE_IMAGE" "$@" < /dev/null
}

# True for a whole number of at least 1.
positive_int() {  # value
  case "$1" in "" | *[!0-9]* | 0*) return 1 ;; esac
}

# Prints why a copy cannot leave the house, or nothing: only a real age public key, with the locked
# private key next to the backups, lets files go to the cloud.
key_problem() {  # key source
  valid_key "$1" && [ -f "$2/$KEY_FILE" ] && return 0
  echo "kein verschlüsseltes USB-Backup eingerichtet (KH_BACKUP_COPY_KEY ist kein age-Schlüssel): zuerst kh/ops/backup_copy.sh on <ordner> mit Passwort, damit nichts unverschlüsselt das Haus verlässt"
}

# Prints "$1" without its [kochheft] section: a new login replaces the old one, other remotes stay.
conf_without_remote() {  # conf_file
  awk -v header="[$REMOTE_NAME]" '
    /^\[/ { skip = ($0 == header) }
    !skip { print }' "$1"
}

# The token JSON from what rclone authorize printed: older versions print it as is ({...}), 1.7x wraps
# it base64url-encoded as {"token":"<escaped JSON>"} (eyJ...). Prints nothing for anything else.
token_json() {  # answer
  case "$1" in
    "{"*) printf '%s\n' "$1" ;;
    eyJ*)
      b64=$(printf '%s' "$1" | tr '_-' '/+')
      while [ $(( ${#b64} % 4 )) -ne 0 ]; do b64="$b64="; done
      printf '%s' "$b64" | base64 -d 2>/dev/null | sed -e 's/^{"token":"//' -e 's/"}$//' -e 's/\\"/"/g' ;;
  esac
}

# One-time login: asks for the Google client, shows the command that logs in on a computer with a
# browser (the server has none: rclone's remote authorization), takes the answer and writes the remote.
connect_cmd() {
  mkdir -p "$CONF_DIR" && chmod 700 "$CONF_DIR" || fail "$(pwd)/$CONF_DIR ließ sich nicht anlegen"
  echo "Verbindung zu Google Drive einrichten. Kochheft sieht danach nur Dateien, die es selbst anlegt."
  echo "Vorher einmal bei Google eine eigene OAuth-Client-ID anlegen (docs/kh/README.md, Backup in der Cloud)."
  printf "Client-ID: "; read -r client_id || client_id=""
  printf "Client-Geheimnis: "; read -r client_secret || client_secret=""
  case "$client_id$client_secret" in *[!A-Za-z0-9._-]*) fail "Client-ID und -Geheimnis erwartet (nur Buchstaben, Ziffern und ._-)" ;; esac
  [ -n "$client_id" ] && [ -n "$client_secret" ] || fail "Client-ID und -Geheimnis erwartet"
  blob=$(printf '{"client_id":"%s","client_secret":"%s","scope":"drive.file"}' "$client_id" "$client_secret" \
    | base64 | tr '+/' '-_' | tr -d '=\n')
  echo
  echo "Jetzt auf einem Computer mit Browser (z. B. dem MacBook; dort einmal: brew install rclone) ausführen:"
  echo
  echo "  rclone authorize \"drive\" \"$blob\""
  echo
  echo "Der Browser öffnet sich, bei Google anmelden und zustimmen. Dann gibt rclone eine lange Zeile aus"
  echo "(zwischen ---> und <---End paste, sie beginnt mit eyJ oder {). Sie hier einfügen:"
  printf "Antwort: "
  # a copied answer often starts with the line break before it: skip empty or other lines (at most 5)
  answer=""; lines=0
  while [ -z "$answer" ] && [ "$lines" -lt 5 ] && read -r line; do
    lines=$((lines + 1))
    answer=$(printf '%s\n' "$line" | grep -oE 'eyJ[A-Za-z0-9_-]+|[{].*access_token.*[}]' | head -n 1)
  done
  token=$(token_json "$answer")
  case "$token" in "{"*access_token*"}") ;; *) fail "keine Antwort von rclone authorize (die lange Zeile nach --->)" ;; esac
  current=""
  [ ! -f "$CONF_DIR/rclone.conf" ] || current=$(conf_without_remote "$CONF_DIR/rclone.conf")
  (umask 077; {
    [ -z "$current" ] || printf '%s\n' "$current"
    printf '[%s]\ntype = drive\nclient_id = %s\nclient_secret = %s\nscope = drive.file\ntoken = %s\nteam_drive =\n' \
      "$REMOTE_NAME" "$client_id" "$client_secret" "$token"
  } > "$CONF_DIR/rclone.conf.new") && mv "$CONF_DIR/rclone.conf.new" "$CONF_DIR/rclone.conf" \
    && chmod 600 "$CONF_DIR/rclone.conf" || fail "$CONF_DIR/rclone.conf ließ sich nicht schreiben"
  rclone_run lsd "$REMOTE_NAME:" > /dev/null \
    || fail "Google hat die Anmeldung nicht angenommen (Antwort vollständig kopiert? Dann noch einmal: kh/ops/cloud_backup.sh connect)"
  echo "Verbunden. Weiter: kh/ops/cloud_backup.sh on"
}

# Prints the names of the *.zip.age copies in the cloud target, one per line; extra rclone options go first.
cloud_copies() {  # [rclone option...]
  rclone_run lsf --files-only --include '*.zip.age' "$@" "$target"
}

# Uploads what a run puts into the cloud: the locked key (never replacing a different one: the copies
# made with it could no longer be opened), the restore guide when changed, then the copy itself.
upload() {  # copy_name
  rclone_run copyto --checksum --immutable "/work/$KEY_FILE" "$target/$KEY_FILE" \
    || stop_run "der Schlüssel ließ sich nicht hochladen (liegt in der Cloud ein anderer? Dann einen neuen Ordner nehmen: on <remote:ordner>)"
  rclone_run copy --checksum --include LIESMICH.txt --include CLAUDE.md /work "$target" \
    || stop_run "die Anleitung ließ sich nicht hochladen"
  rclone_run copyto "/work/$1" "$target/$1" || stop_run "$1 ließ sich nicht hochladen"
}

# Deletes the oldest copies in the cloud beyond KEEP; only *.zip.age files there are touched, and a
# failed delete only warns: the new copy is safe already.
prune_cloud() {  # keep
  all=$(cloud_copies) || return 0
  printf '%s\n' "$all" | sort -r | tail -n +"$(($1 + 1))" | while read -r old; do
    [ -z "$old" ] || rclone_run deletefile "$target/$old" || echo "Warnung: $old ließ sich in der Cloud nicht löschen" >&2
  done
}

# One run (daily, but it uploads only when the newest copy in the cloud is older than
# KH_CLOUD_EVERY_DAYS or missing, so a missed day is caught up): encrypts the newest backup for the
# USB-copy key, uploads it with key and guide, keeps the newest KH_CLOUD_KEEP copies there.
run_cmd() {  # [--scheduled]
  case "${1:-}" in "") ;; --scheduled) SCHEDULED=1 ;; *) usage ;; esac
  target=$(setting KH_CLOUD_REMOTE "")
  if [ -z "$target" ]; then
    [ "$SCHEDULED" = 1 ] || echo "Cloud-Backup ist aus. Einschalten: kh/ops/cloud_backup.sh on"
    return 0
  fi
  src=$(setting KH_BACKUP_DIR ./backups)
  problem=$(key_problem "$(setting KH_BACKUP_COPY_KEY "")" "$src")
  [ -z "$problem" ] || stop_run "$problem"
  trap 'night_release' EXIT
  [ "$SCHEDULED" = 0 ] || night_turn "$src" || stop_run "wartet seit $((NIGHT_WAIT / 60)) Minuten auf das Backup oder eine andere nächtliche Aufgabe, heute ausgelassen"
  every=$(setting KH_CLOUD_EVERY_DAYS 7)
  keep=$(setting KH_CLOUD_KEEP 8)
  positive_int "$every" && positive_int "$keep" || stop_run "KH_CLOUD_EVERY_DAYS und KH_CLOUD_KEEP brauchen Zahlen ab 1"
  zip=$(newest_zip "$src")
  [ -n "$zip" ] || stop_run "kein Backup in $src"
  copy_name="$(basename "$zip").age"
  rclone_run mkdir "$target" \
    || stop_run "Cloud $target nicht erreichbar (Anmeldung abgelaufen? Neu: kh/ops/cloud_backup.sh connect)"
  have=$(cloud_copies) || stop_run "Cloud $target ließ sich nicht lesen"
  if printf '%s\n' "$have" | grep -qxF "$copy_name"; then
    report_shared "$src" "Cloud-Backup OK: $copy_name liegt schon in der Cloud"; return 0
  fi
  recent=$(cloud_copies --max-age "${every}d") \
    || stop_run "Cloud $target ließ sich nicht lesen"
  if [ -n "$recent" ]; then
    report_shared "$src" "Cloud-Backup OK: übersprungen, die letzte Kopie ist jünger als $every Tage"; return 0
  fi
  WORK=$(mktemp -d "$(pwd)/.cloud_backup.XXXXXX") || stop_run "Arbeitsordner fehlt"
  trap 'rm -rf "$WORK"; night_release' EXIT
  encrypt "$(setting KH_BACKUP_COPY_KEY "")" < "$zip" > "$WORK/$copy_name" && is_age_file "$WORK/$copy_name" \
    || stop_run "$(basename "$zip") ließ sich nicht verschlüsseln (Backup beschädigt? Fehlt age im Backup-Image: docker compose build backup)"
  touch -r "$zip" "$WORK/$copy_name"  # the cloud shows the backup's time, which "older than" counts from
  cp "$src/$KEY_FILE" "$WORK/$KEY_FILE" && put_guide "$WORK" backup || stop_run "Arbeitsordner nicht beschreibbar"
  upload "$copy_name"
  prune_cloud "$keep"
  report_shared "$src" "Cloud-Backup OK: $copy_name hochgeladen, $(cloud_copies | grep -c .) in der Cloud"
}

# Switches the cloud copy on: only with a real age key, and only when the cloud answers; enters the
# target in .env and the nightly job, then makes the first copy.
turn_on() {  # remote:folder
  [ -f "$ENV_FILE" ] || fail "$(pwd)/$ENV_FILE fehlt (Vorlage: .env.example)"
  case "$1" in ?*:*) ;; *) fail "Ziel muss <remote>:<ordner> heißen, z. B. $DEFAULT_TARGET" ;; esac
  problem=$(key_problem "$(setting KH_BACKUP_COPY_KEY "")" "$(setting KH_BACKUP_DIR ./backups)")
  [ -z "$problem" ] || fail "$problem"
  [ -f "$CONF_DIR/rclone.conf" ] || fail "noch keine Anmeldung: zuerst kh/ops/cloud_backup.sh connect"
  rclone_run mkdir "$1" || fail "Cloud $1 nicht erreichbar (Anmeldung abgelaufen? Neu: kh/ops/cloud_backup.sh connect)"
  set_env_value "$ENV_FILE" KH_CLOUD_REMOTE "$1" || fail "$ENV_FILE ließ sich nicht schreiben"
  schedule_job "$(pwd)" || fail "der nächtliche Job ließ sich nicht eintragen"
  echo "Cloud-Backup an: wöchentlich nach $1 (der Job prüft jede Nacht um $JOB_HOUR:$JOB_MINUTE Uhr)."
  run_cmd
}

# Switches the cloud copy off; the login, the setting values and the copies in the cloud stay.
turn_off() {
  set_env_value "$ENV_FILE" KH_CLOUD_REMOTE "" || fail "$ENV_FILE ließ sich nicht schreiben"
  unschedule_job || fail "der nächtliche Job ließ sich nicht austragen"
  echo "Cloud-Backup aus. Wieder an: kh/ops/cloud_backup.sh on"
}

# Shows on/off, target, login, nightly job and the last log entries; it does not ask the cloud.
show_status() {
  target=$(setting KH_CLOUD_REMOTE "")
  if [ -n "$target" ]; then echo "Cloud-Backup: an, Ziel $target"; else echo "Cloud-Backup: aus (kh/ops/cloud_backup.sh on)"; fi
  if [ -f "$CONF_DIR/rclone.conf" ]; then echo "Anmeldung: eingerichtet"; else echo "Anmeldung: fehlt (kh/ops/cloud_backup.sh connect)"; fi
  echo "Alle $(setting KH_CLOUD_EVERY_DAYS 7) Tage, die neuesten $(setting KH_CLOUD_KEEP 8) Kopien bleiben in der Cloud"
  if job_scheduled; then echo "Nächtlicher Job: eingetragen ($JOB_HOUR:$JOB_MINUTE Uhr)"; else echo "Nächtlicher Job: nicht eingetragen"; fi
  [ ! -f "$LOG" ] || { echo "Letzte Einträge im Log:"; tail -n 5 "$LOG"; }
}

main() {
  # cron, launchd and SSH on macOS do not find docker otherwise; appended, so the caller's PATH still wins
  PATH="$PATH:/usr/local/bin:/opt/homebrew/bin"
  export PATH
  [ $# -ge 1 ] || usage
  cd "$(dirname "$0")"
  case "$1" in
    connect) [ $# -eq 1 ] || usage; connect_cmd ;;
    on) [ $# -le 2 ] || usage; turn_on "${2:-$DEFAULT_TARGET}" ;;
    off) [ $# -eq 1 ] || usage; turn_off ;;
    status) [ $# -eq 1 ] || usage; show_status ;;
    run) [ $# -le 2 ] || usage; shift; run_cmd "$@" ;;
    *) usage ;;
  esac
}

[ "${1:-}" = "--lib" ] || main "$@"
