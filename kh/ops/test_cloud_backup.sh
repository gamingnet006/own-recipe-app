#!/bin/sh
# KH: tests cloud_backup.sh without network: the refusal without an age key, skipping a fresh cloud copy,
# uploading an old or missing one, keeping the newest copies, the nightly job and failure reports, with
# stand-ins for rclone (a local folder as "cloud") and for the encryption.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
set -- --lib
. "$here/cloud_backup.sh"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
failures=0

# Reports a failed check without stopping, so all checks run.
check() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: expected '$3', got '$2'"; failures=$((failures + 1)); fi
}

KEY=age1$(printf '%058d' 0)
cloud="$tmp/cloud"  # the stand-in cloud folder
calls="$tmp/calls"  # every rclone call and every report, one per line

# --- stand-ins: rclone works on $cloud, push and the encryption record or fake ---
# rclone stand-in: mkdir, lsf (with --max-age Nd), copyto (with --immutable), copy of the guide, deletefile.
# STUB_RCLONE_FAIL=1 makes the cloud unreachable. $WORK is the run's temporary folder (/work in the container).
rclone_run() {
  echo "rclone $*" >> "$calls"
  [ "${STUB_RCLONE_FAIL:-0}" != 1 ] || return 1
  verb=$1; shift; days=""; immutable=0; args=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --max-age) days=${2%d}; shift ;;
      --include) shift ;;
      --immutable) immutable=1 ;;
      --files-only | --checksum) ;;
      *) args="$args $1" ;;
    esac
    shift
  done
  set -- $args
  case "$verb" in
    mkdir) mkdir -p "$cloud" ;;
    lsf)
      if [ -n "$days" ]; then find "$cloud" -name '*.zip.age' -mtime "-$days" | sed 's#.*/##'; else ls -1 "$cloud" | grep 'zip\.age$' || true; fi ;;
    copyto)
      dest="$cloud/$(basename "$2")"
      [ "$immutable" = 0 ] || [ ! -f "$dest" ] || cmp -s "$WORK/$(basename "$1")" "$dest" || return 1
      cp -p "$WORK/$(basename "$1")" "$dest" ;;
    copy) cp "$WORK/LIESMICH.txt" "$WORK/CLAUDE.md" "$cloud/" ;;
    deletefile) rm -f "$cloud/$(basename "$1")" ;;
  esac
}
# encryption stand-in: an age header plus the backup; STUB_ENCRYPT_FAIL=1 fails it
encrypt() {
  [ "${STUB_ENCRYPT_FAIL:-0}" != 1 ] || return 1
  printf 'age-encryption.org/v1\n'; cat
}
push() { echo "push $1" >> "$calls"; }  # the Uptime Kuma report
FRESH_MINUTES=99999999  # the test backups carry fixed dates; the check itself is tested at the end

# --- a test install: backups, the locked key, the guide, .env ---
ops="$tmp/inst/kh/ops"; mkdir -p "$ops/backup" "$ops/backups" "$ops/rclone"
cp "$here/backup/backup.sh" "$here/backup/LIESMICH.txt" "$here/backup/restore-guide-claude.md" "$ops/backup/"
touch "$ops/rclone/rclone.conf"
echo locked-key > "$ops/backups/$KEY_FILE"
for day in 01 02 03; do echo "backup $day" > "$ops/backups/mealie_2026.12.$day.zip"; touch -t "202612${day}0300" "$ops/backups/mealie_2026.12.$day.zip"; done
write_env() { printf 'KH_BACKUP_COPY_KEY=%s\nKH_CLOUD_REMOTE=%s\n%s' "$KEY" "kochheft:Test" "${1:-}" > "$ops/.env"; }
write_env
# Runs a function of the script in the test install (own shell: stop_run exits); prints its output, then "exit N".
inst() {
  rc=0
  out=$(cd "$ops" && "$@" 2>&1) || rc=$?
  printf '%s\nexit %s\n' "$out" "$rc"
}
last() { tail -1; }
count_calls() { grep -c "$1" "$calls" 2>/dev/null || true; }  # grep -c prints 0 itself, but exits 1
reset() { rm -rf "$cloud"; : > "$calls"; }

# --- the pinned image, the nightly job ---
check "rclone image pinned by version and digest" "$(printf '%s\n' "$RCLONE_IMAGE" | grep -Ec '^rclone/rclone:[0-9]+\.[0-9]+\.[0-9]+@sha256:[0-9a-f]{64}$')" "1"
check "cron line at 3:50" "$(cron_line /srv/kh/ops)" "50 3 * * * '/srv/kh/ops/cloud_backup.sh' run --scheduled >> '/srv/kh/ops/cloud_backup.log' 2>&1 # kh-cloud-backup"
check "agent at 3:50" "$(agent_plist /srv/kh/ops | grep -cF '<key>Hour</key><integer>3</integer><key>Minute</key><integer>50</integer>')" "1"
check "agent runs with sh" "$(agent_plist /srv/kh/ops | grep -cF '<string>/bin/sh</string><string>/srv/kh/ops/cloud_backup.sh</string>')" "1"

# --- the refusal: nothing leaves the house without a real age key ---
for key in none "" age1short; do
  printf 'KH_BACKUP_COPY_KEY=%s\nKH_CLOUD_REMOTE=kochheft:Test\n' "$key" > "$ops/.env"; reset
  res=$(inst run_cmd)
  check "run refuses with key '$key'" "$(printf '%s\n' "$res" | grep -c 'nichts unverschlüsselt') $(printf '%s\n' "$res" | last) $(count_calls 'rclone')" "1 exit 1 0"
  res=$(inst turn_on kochheft:Test)
  check "on refuses with key '$key'" "$(printf '%s\n' "$res" | grep -c 'nichts unverschlüsselt') $(printf '%s\n' "$res" | last) $(grep -c KH_CLOUD_REMOTE=kochheft "$ops/.env" || true)" "1 exit 1 1"
done
write_env; mv "$ops/backups/$KEY_FILE" "$tmp/key"
check "run refuses without the locked key file" "$(inst run_cmd | grep -c 'nichts unverschlüsselt')" "1"
mv "$tmp/key" "$ops/backups/$KEY_FILE"

# --- nothing set, scheduled: does nothing, silently ---
printf 'KH_BACKUP_COPY_KEY=%s\n' "$KEY" > "$ops/.env"; reset
res=$(inst run_cmd --scheduled)
check "scheduled without remote: silent, exit 0, no call" "$(printf '%s\n' "$res" | head -1) $(printf '%s\n' "$res" | last) $(wc -c < "$calls" | tr -d ' ')" " exit 0 0"
check "manual without remote says it is off" "$(inst run_cmd | grep -c 'Cloud-Backup ist aus')" "1"

# --- run: missing cloud copy -> upload ---
write_env; reset
res=$(inst run_cmd)
check "first run: exit 0, reports" "$(printf '%s\n' "$res" | last) $(printf '%s\n' "$res" | grep -c 'mealie_2026.12.03.zip.age hochgeladen, 1 in der Cloud')" "exit 0 1"
check "first run: key, guide and copy in the cloud" "$(LC_ALL=C ls "$cloud" | tr '\n' ' ')" "CLAUDE.md LIESMICH.txt $KEY_FILE mealie_2026.12.03.zip.age "
check "first run: only the newest, encrypted" "$(tail -n +2 "$cloud/mealie_2026.12.03.zip.age") $(head -1 "$cloud/mealie_2026.12.03.zip.age")" "backup 03 age-encryption.org/v1"
check "first run: guide equals the repo's" "$(cmp -s "$ops/backup/LIESMICH.txt" "$cloud/LIESMICH.txt" && cmp -s "$ops/backup/restore-guide-claude.md" "$cloud/CLAUDE.md" && echo same)" "same"
check "first run: key equals the local one" "$(cat "$cloud/$KEY_FILE")" "locked-key"
check "first run: reported up" "$(count_calls 'push up')" "1"
check "first run: logged" "$(grep -c 'hochgeladen' "$ops/cloud_backup.log")" "1"
check "first run: working folder gone" "$(ls -A "$ops" | grep -c '^\.cloud_backup\.')" "0"

# --- fresh cloud copy -> skipped; the same backup -> nothing new; an old copy -> upload ---
echo "backup 04" > "$ops/backups/mealie_2026.12.04.zip"; touch -t 202612040300 "$ops/backups/mealie_2026.12.04.zip"
touch "$cloud/mealie_2026.12.03.zip.age"  # modified just now
: > "$calls"
res=$(inst run_cmd)
check "fresh: skipped, reported up" "$(printf '%s\n' "$res" | grep -c 'übersprungen, die letzte Kopie ist jünger als 7 Tage') $(count_calls 'push up')" "1 1"
check "fresh: no upload" "$(count_calls 'rclone copy')" "0"
check "fresh: nothing new in the cloud" "$(ls "$cloud" | grep -c '12.04')" "0"
: > "$calls"
printf 'KH_BACKUP_COPY_KEY=%s\nKH_CLOUD_REMOTE=kochheft:Test\nKH_CLOUD_EVERY_DAYS=1\n' "$KEY" > "$ops/.env"
touch -t 202612010300 "$cloud/mealie_2026.12.03.zip.age"
res=$(inst run_cmd)
check "old copy: uploads the newer backup" "$(printf '%s\n' "$res" | last) $(ls "$cloud" | grep -c 'mealie_2026.12.04.zip.age')" "exit 0 1"
: > "$calls"
res=$(inst run_cmd)
check "same backup already there: nothing new" "$(printf '%s\n' "$res" | grep -c 'liegt schon in der Cloud') $(count_calls 'rclone copy')" "1 0"

# --- keep: only the newest KH_CLOUD_KEEP copies stay; other files in the cloud are never touched ---
reset; write_env 'KH_CLOUD_KEEP=2
KH_CLOUD_EVERY_DAYS=1
'
mkdir -p "$cloud"; echo mine > "$cloud/meine-datei.txt"
for day in 01 02 03; do echo x > "$cloud/mealie_2026.11.$day.zip.age"; touch -t "202611${day}0300" "$cloud/mealie_2026.11.$day.zip.age"; done
inst run_cmd > /dev/null
check "keep 2: the two newest stay" "$(LC_ALL=C ls "$cloud" | grep 'zip.age$' | tr '\n' ' ')" "mealie_2026.11.03.zip.age mealie_2026.12.04.zip.age "
check "keep: other files stay" "$(cat "$cloud/meine-datei.txt")" "mine"
reset; write_env 'KH_CLOUD_KEEP=0
'
res=$(inst run_cmd)
check "keep 0 is refused" "$(printf '%s\n' "$res" | grep -c 'Zahlen ab 1') $(printf '%s\n' "$res" | last) $(count_calls 'rclone')" "1 exit 1 0"

# --- failures are reported down, never swallowed, and leave nothing behind ---
reset; write_env; : > "$ops/cloud_backup.log"
res=$(STUB_RCLONE_FAIL=1 inst run_cmd)
check "cloud unreachable: exit 1, understandable, down" "$(printf '%s\n' "$res" | last) $(printf '%s\n' "$res" | grep -c 'nicht erreichbar') $(count_calls 'push down')" "exit 1 1 1"
res=$(STUB_ENCRYPT_FAIL=1 inst run_cmd)
check "encryption fails: exit 1, down, nothing uploaded" "$(printf '%s\n' "$res" | last) $(printf '%s\n' "$res" | grep -c 'nicht verschlüsseln') $(ls -A "$cloud" | wc -l | tr -d ' ')" "exit 1 1 0"
check "failure: working folder gone" "$(ls -A "$ops" | grep -c '^\.cloud_backup\.')" "0"
mkdir -p "$cloud"; echo other-key > "$cloud/$KEY_FILE"
res=$(inst run_cmd)
check "other key in the cloud: refused, down" "$(printf '%s\n' "$res" | last) $(printf '%s\n' "$res" | grep -c 'anderer') $(ls "$cloud" | grep -c 'zip.age')" "exit 1 1 0"
check "failures logged" "$(grep -c 'Cloud-Backup:' "$ops/cloud_backup.log")" "3"

# --- on and off: .env and the nightly job (crontab stand-in) ---
mkdir -p "$tmp/bin"
printf '%s\n' '#!/bin/sh' 'case "$1" in -l) cat "$CRONTAB_FILE" 2>/dev/null || exit 1 ;; -) cat > "$CRONTAB_FILE" ;; esac' > "$tmp/bin/crontab"
printf '%s\n' '#!/bin/sh' 'echo Linux' > "$tmp/bin/uname"
chmod +x "$tmp/bin/crontab" "$tmp/bin/uname"
export CRONTAB_FILE="$tmp/crontab"; echo "0 1 * * * other-job" > "$CRONTAB_FILE"
reset; printf 'KH_BACKUP_COPY_KEY=%s\n' "$KEY" > "$ops/.env"
res=$(PATH="$tmp/bin:$PATH" inst turn_on "Kochheft-Backups")
check "on: target needs remote:folder" "$(printf '%s\n' "$res" | grep -c '<remote>:<ordner>')" "1"
rm "$ops/rclone/rclone.conf"
check "on: without a login says connect" "$(PATH="$tmp/bin:$PATH" inst turn_on kochheft:Test | grep -c 'cloud_backup.sh connect')" "1"
touch "$ops/rclone/rclone.conf"
res=$(STUB_RCLONE_FAIL=1 PATH="$tmp/bin:$PATH" inst turn_on kochheft:Test)
check "on: unreachable cloud changes nothing" "$(printf '%s\n' "$res" | last) $(env_value "$ops/.env" KH_CLOUD_REMOTE)|$(grep -c cloud-backup "$CRONTAB_FILE" || true)" "exit 1 |0"
res=$(PATH="$tmp/bin:$PATH" inst turn_on kochheft:Test)
check "on: exit 0, target set, first copy made" "$(printf '%s\n' "$res" | last) $(env_value "$ops/.env" KH_CLOUD_REMOTE) $(ls "$cloud" | grep -c 'zip.age')" "exit 0 kochheft:Test 1"
check "on: nightly job added, others stay" "$(grep -c "cloud_backup.sh' run --scheduled" "$CRONTAB_FILE") $(grep -c other-job "$CRONTAB_FILE")" "1 1"
check "status: on" "$(PATH="$tmp/bin:$PATH" inst show_status | grep -c 'an, Ziel kochheft:Test')" "1"
res=$(PATH="$tmp/bin:$PATH" inst turn_off)
check "off: target empty, job gone, others stay, copies stay" "$(env_value "$ops/.env" KH_CLOUD_REMOTE)|$(grep -c cloud-backup "$CRONTAB_FILE" || true) $(grep -c other-job "$CRONTAB_FILE") $(ls "$cloud" | grep -c 'zip.age')" "|0 1 1"
check "status: off" "$(PATH="$tmp/bin:$PATH" inst show_status | grep -c 'Cloud-Backup: aus')" "1"

# --- connect: the login file, private; the authorize command as rclone prints it ---
expect_blob=eyJjbGllbnRfaWQiOiJhYmMuYXBwcy5nb29nbGV1c2VyY29udGVudC5jb20iLCJjbGllbnRfc2VjcmV0Ijoic2VjcmV0ZGVmIiwic2NvcGUiOiJkcml2ZS5maWxlIn0
rm -rf "$ops/rclone"; TOKEN='{"access_token":"x","token_type":"Bearer","refresh_token":"y","expiry":"2026-12-02T20:00:00Z"}'
res=$(printf 'abc.apps.googleusercontent.com\nsecretdef\n%s\n' "$TOKEN" | inst connect_cmd)
check "connect: exit 0" "$(printf '%s\n' "$res" | last)" "exit 0"
check "connect: authorize command as rclone prints it" "$(printf '%s\n' "$res" | grep -cF "rclone authorize \"drive\" \"$expect_blob\"")" "1"
check "connect: remote written" "$(grep -cE '^\[kochheft\]$|^scope = drive.file$|^token = ' "$ops/rclone/rclone.conf")" "3"
check "connect: folder 700, file 600" "$(ls -ld "$ops/rclone" | cut -c1-10) $(ls -l "$ops/rclone/rclone.conf" | cut -c1-10)" "drwx------ -rw-------"
# rclone 1.7x prints the token wrapped in base64url ({"token":"<escaped JSON>"}); connect unwraps it
T64=$(printf '{"token":"%s"}' "$(printf '%s' "$TOKEN" | sed 's/"/\\"/g')" | base64 | tr '+/' '-_' | tr -d '=\n')
rm -rf "$ops/rclone"; res=$(printf 'abc.apps.googleusercontent.com\nsecretdef\n%s\n' "$T64" | inst connect_cmd)
check "connect: base64 answer accepted" "$(printf '%s\n' "$res" | last)" "exit 0"
check "connect: base64 answer stored as token JSON" "$(grep -cxF "token = $TOKEN" "$ops/rclone/rclone.conf")" "1"
# a paste that starts with the line break or the "--->" line before the answer still works
rm -rf "$ops/rclone"; res=$(printf 'abc.apps.googleusercontent.com\nsecretdef\n\nPaste the following into your remote machine --->\n%s\n<---End paste\n' "$T64" | inst connect_cmd)
check "connect: answer after an empty line accepted" "$(printf '%s\n' "$res" | last)" "exit 0"
check "connect: that answer stored as token JSON" "$(grep -cxF "token = $TOKEN" "$ops/rclone/rclone.conf")" "1"
res=$(printf 'abc.apps.googleusercontent.com\nsecretdef\nnonsense\n' | inst connect_cmd)
check "connect: other answer refused" "$(printf '%s\n' "$res" | last)" "exit 1"
printf '[onedrive]\ntype = onedrive\n' >> "$ops/rclone/rclone.conf"
printf 'abc.apps.googleusercontent.com\nsecretdef\n%s\n' "$TOKEN" | inst connect_cmd > /dev/null
check "connect again: replaces the remote, keeps others" "$(grep -c '^\[kochheft\]$' "$ops/rclone/rclone.conf") $(grep -c '^\[onedrive\]$' "$ops/rclone/rclone.conf")" "1 1"
res=$(printf 'abc\nsecret\nkein-token\n' | inst connect_cmd)
check "connect: a wrong answer is refused" "$(printf '%s\n' "$res" | last)" "exit 1"
res=$(printf 'a"b\nsecret\n' | inst connect_cmd)
check "connect: odd characters in the client id refused" "$(printf '%s\n' "$res" | last)" "exit 1"

# --- the command line: usage ---
check "usage: no argument" "$(sh "$here/cloud_backup.sh" 2>&1 | grep -c 'Aufruf: kh/ops/cloud_backup.sh')" "1"
check "usage: unknown command exits 2" "$(sh "$here/cloud_backup.sh" bogus >/dev/null 2>&1 && echo 0 || echo $?)" "2"

# --- the copies share the backup's monitor: their "up" must not hide that last night's backup is missing ---
FRESH_MINUTES=1440
src="$tmp/monitor"; mkdir "$src"; echo backup > "$src/mealie_old.zip"; touch -t 202601010330 "$src/mealie_old.zip"
shared() {  # crontab plan
  : > "$calls"; printf 'KH_BACKUP_CRON=%s\n' "$1" > "$ops/.env"
  inst report_shared "$src" "Kopie OK" | head -1 | cut -c18-; cat "$calls"
}
check "no backup since yesterday: down, with the reason" "$(shared '30 3 * * *' | tr '\n' '|' | sed 's/seit.*push/… push/')" "Kopie OK, aber … push down|"
check "no plan set means the daily default" "$(shared '' | tail -1)" "push down"
check "a weekly plan has no backup of today" "$(shared '30 3 * * 0' | tr '\n' '|')" "Kopie OK|push up|"
touch "$src/mealie_new.zip"
check "a backup of today: up" "$(shared '30 3 * * *' | tr '\n' '|')" "Kopie OK|push up|"

[ "$failures" -eq 0 ] && echo "all cloud backup tests passed" || { echo "$failures check(s) failed"; exit 1; }
