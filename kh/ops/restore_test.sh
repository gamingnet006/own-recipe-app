#!/bin/sh
# KH: restore test (PLAN.md phase 1, D21). Restores a backup with restore.sh into a throwaway install
# that runs the same image as this one, then checks that every recipe and file of the backup is back.
# "on" lets it test the newest backup by itself about once a month (D114).
# Usage: kh/ops/restore_test.sh [backup.zip]|on|off|status|run [--scheduled]   (alone: the newest backup)
set -eu

# Loads the helpers of upgrade_test.sh (prepare_install, cleanup, and update.sh's setting,
# wait_healthy, image_id, create_token), backup.sh (newest_zip, push) and nightly_job.sh (schedule, report).
# Loaded first, so the usage, fail and main defined below take precedence.
load_helpers() {
  set -- --lib
  . "$(dirname "$0")/upgrade_test.sh"
  . "$(dirname "$0")/backup/backup.sh"
  . "$(dirname "$0")/nightly_job.sh"
}
load_helpers
TEST_PROJECT=kh-restore-test

JOB_SCRIPT=restore_test.sh
JOB_LABEL=kuechenhelfer.restore-test  # launchd label of the nightly job on macOS
JOB_MARK='# kh-restore-test'
JOB_HOUR=5  # after the update at 4:00; most nights the job only sees that no test is due
JOB_MINUTE=15  # not on the hour, when a server may restart itself for its system updates and cut the test off
JOB_PUSH_SETTING=KH_BACKUP_PUSH_URL  # the same Uptime Kuma monitor as the backup
LOG=restore_test.log
PASSED=.restore_test.passed  # an empty file with the time of the last passed test

usage() {
  echo "Aufruf: kh/ops/restore_test.sh [backup.zip]|on|off|status|run [--scheduled]" >&2
  exit 2
}

# Stops the test with a clear reason; the throwaway install is removed on exit.
fail() {
  echo "Restore-Test FEHLGESCHLAGEN: $1" >&2
  exit 1
}

# Absolute path of a file, so it stays valid after changing the folder.
abs_path() {
  echo "$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
}

# Slugs of the recipes in a Mealie backup, sorted, one per line; fails without database.json.
backup_recipes() {  # zip
  python3 -c '
import json, sys, zipfile
tables = json.loads(zipfile.ZipFile(sys.argv[1]).read("database.json"))
print("\n".join(sorted(r["slug"] for r in tables["recipes"])))' "$1"
}

# Slugs of the recipes in a restored database, sorted, one per line; opened read-only.
restored_recipes() {  # mealie.db
  python3 -c '
import pathlib, sqlite3, sys
db = sqlite3.connect(pathlib.Path(sys.argv[1]).absolute().as_uri() + "?mode=ro", uri=True)
print("\n".join(sorted(slug for (slug,) in db.execute("select slug from recipes"))))' "$1"
}

# Files from the folders of the backup's data folder (recipe images, avatars) that are missing in a
# data folder. Mealie restores those folders completely, but of the loose files only .secret.
missing_files() {  # zip data_dir
  python3 -c '
import os, sys, zipfile
names = zipfile.ZipFile(sys.argv[1]).namelist()
files = [n[len("data/"):] for n in names if n.startswith("data/") and not n.endswith("/")]
files = [f for f in files if "/" in f]
print("\n".join(f for f in files if not os.path.isfile(os.path.join(sys.argv[2], f))))' "$1" "$2"
}

# Cuts the throwaway install off, as it runs with the real data: without address translation nothing in it reaches the
# internet (no messages to the family's phones, no AI calls for waiting drafts), and it stays off after a reboot.
isolate_install() {
  cat > "$WORK/ops/docker-compose.override.yml" <<'EOF'
services:
  mealie:
    restart: "no"
networks:
  default:
    driver_opts:
      com.docker.network.bridge.enable_ip_masquerade: "false"
EOF
}

# Restores the backup into a throwaway install and compares recipes and files with the backup.
run_test() {  # zip image
  command -v python3 >/dev/null || fail "python3 fehlt auf diesem Rechner"
  image_id "$2" >/dev/null || fail "das Image $2 ist nicht auf diesem Rechner"
  expected=$(backup_recipes "$1") || fail "$(basename "$1") ist kein lesbares Mealie-Backup"
  rm -rf "$OPS"/.restore-test.*  # left behind by a power cut, with a copy of the data
  # Inside the ops folder, not the system temp folder: Colima only mounts folders below the home directory.
  WORK=$(mktemp -d "$OPS/.restore-test.XXXXXX")
  trap cleanup EXIT
  export COMPOSE_PROJECT_NAME="$TEST_PROJECT"
  prepare_install "$2"
  isolate_install
  cp "$1" "$WORK/ops/backups/"
  cd "$WORK/ops"
  URL="http://localhost:$TEST_PORT"
  TIMEOUT=$(setting KH_UPDATE_TIMEOUT 600)

  echo "1/3 Wegwerf-Installation starten: $2"
  docker compose up -d --no-build mealie >/dev/null 2>&1 || fail "die Wegwerf-Installation startet nicht"
  wait_healthy || fail "die Wegwerf-Installation wird nicht bereit"
  token=$(create_token "$URL" "$SETTINGS" kh-restore-test) || fail "auf der Wegwerf-Installation ließ sich kein API-Token anlegen"
  set_env_value .env KH_BACKUP_API_TOKEN "$token" || fail "der API-Token ließ sich nicht eintragen"

  echo "2/3 Backup mit restore.sh einspielen: $(basename "$1")"
  out=$(docker compose run --rm --no-deps backup restore.sh "$(basename "$1")" 2>&1) \
    || fail "restore.sh hat das Backup nicht eingespielt: $(printf '%s\n' "$out" | tail -n 1)"

  echo "3/3 Rezepte und Dateien vergleichen"
  actual=$(restored_recipes data/mealie.db) || fail "die wiederhergestellte Datenbank ist nicht lesbar"
  [ "$expected" = "$actual" ] || fail "die Rezepte nach dem Restore weichen vom Backup ab"
  missing=$(missing_files "$1" data) || fail "die wiederhergestellten Dateien sind nicht lesbar"
  [ -z "$missing" ] || fail "nach dem Restore fehlen Dateien, z. B. $(printf '%s\n' "$missing" | head -n 1)"
  echo "Restore-Test bestanden: $(basename "$1"), Rezepte: $(printf '%s\n' "$expected" | sed '/^$/d' | wc -l | tr -d ' '), alle Dateien da"
}

# Tests one backup, by default the newest one here.
test_backup() {  # [backup.zip]
  OPS=$(cd "$(dirname "$0")" && pwd)
  SETTINGS="$(cd "$OPS/../.." && pwd)/mealie/core/settings/settings.py"
  if [ $# -eq 1 ]; then
    [ -f "$1" ] || fail "Backup nicht gefunden: $1"
    zip=$(abs_path "$1")
  fi
  cd "$OPS"
  if [ $# -eq 0 ]; then
    zip=$(newest_zip "$(setting KH_BACKUP_DIR ./backups)")
    [ -n "$zip" ] || fail "kein Backup in $(setting KH_BACKUP_DIR ./backups) gefunden"
    zip=$(abs_path "$zip")
  fi
  image=$(setting KH_IMAGE "")
  [ -n "$image" ] || fail "KH_IMAGE fehlt in kh/ops/.env"
  run_test "$zip" "$image"
}

# Tests the newest backup in a shell of its own, so its clean-up and its "exit" stay there.
test_newest() {
  sh ./restore_test.sh
}

# The job, every night: tests when the last passed test is KH_RESTORE_TEST_DAYS days old, so a missed night is caught
# up and a failed test comes back, and is reported, every night. By hand it always tests.
run_cmd() {  # [--scheduled]
  case "${1:-}" in "") ;; --scheduled) SCHEDULED=1 ;; *) usage ;; esac
  src=$(setting KH_BACKUP_DIR ./backups)
  if [ "$SCHEDULED" = 1 ]; then
    [ -z "$(find "$PASSED" -mtime -"$(setting KH_RESTORE_TEST_DAYS 30)" 2>/dev/null)" ] || return 0
    trap night_release EXIT
    night_turn "$src" || { report down "Restore-Test wartet seit $((NIGHT_WAIT / 60)) Minuten auf eine andere nächtliche Aufgabe, heute ausgelassen"; return 1; }
  fi
  rc=0
  out=$(test_newest 2>&1) || rc=$?
  result=$(printf '%s\n' "$out" | tail -n 1)
  [ "$rc" -eq 0 ] || { report down "$result"; return 1; }
  touch "$PASSED"
  report_shared "$src" "$result"
}

# Enters the job and runs the first test right away.
turn_on() {
  [ -f "$ENV_FILE" ] || fail "$(pwd)/$ENV_FILE fehlt (Vorlage: .env.example)"
  schedule_job "$(pwd)" || fail "der Job ließ sich nicht eintragen"
  echo "Restore-Test an: etwa einmal im Monat nachts um 5:15 Uhr. Der erste läuft jetzt, das dauert ein paar Minuten."
  run_cmd
}

# Takes the job out; the log stays.
turn_off() {
  unschedule_job || fail "der Job ließ sich nicht austragen"
  echo "Restore-Test aus. Wieder an: kh/ops/restore_test.sh on"
}

# Shows the job and the last results.
show_status() {
  if job_scheduled; then echo "Monatlicher Restore-Test: an"; else echo "Monatlicher Restore-Test: aus (kh/ops/restore_test.sh on)"; fi
  [ ! -f "$LOG" ] || { echo "Letzte Einträge im Log:"; tail -n 5 "$LOG"; }
}

main() {
  # cron, launchd and SSH on macOS do not find docker otherwise; appended, so the caller's PATH still wins
  PATH="$PATH:/usr/local/bin:/opt/homebrew/bin"
  export PATH
  command=${1:-}
  case "$command" in
    on | off | status | run) shift; cd "$(dirname "$0")" ;;
    *) [ $# -le 1 ] || usage; test_backup "$@"; return ;;
  esac
  case "$command $#" in
    "on 0") turn_on ;;
    "off 0") turn_off ;;
    "status 0") show_status ;;
    "run 0" | "run 1") run_cmd "$@" ;;
    *) usage ;;
  esac
}

[ "${1:-}" = "--lib" ] || main "$@"
