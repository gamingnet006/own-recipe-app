#!/bin/sh
# KH: tests auto_update.sh without network or Docker: release-image names, stable tags,
# version order, the registry's tag list and the choice of the next version.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
set -- --lib
. "$here/auto_update.sh"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
failures=0

# Reports a failed check without stopping, so all checks run.
check() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: expected '$3', got '$2'"; failures=$((failures + 1)); fi
}

# Prints yes/no for a command's exit status.
yes_no() {
  if "$@" >/dev/null 2>&1; then echo yes; else echo no; fi
}

# Copies auto_update.sh and the scripts it loads into DIR, a kh/ops folder of a test install.
copy_scripts() {  # dir
  mkdir -p "$1/backup"
  cp "$here/auto_update.sh" "$here/update.sh" "$here/check_bundle.sh" "$here/nightly_job.sh" "$1/"
  cp "$here/backup/backup.sh" "$1/backup/"
}

# --- release-image names (only released installs update themselves) ---
check "parse ghcr rc" "$(parse_image ghcr.io/gamingnet006/own-recipe-app:v0.0-rc.2-amd64)" "ghcr.io gamingnet006/own-recipe-app v0.0-rc.2 amd64"
check "parse patch" "$(parse_image ghcr.io/x/y:v0.1.2-arm64)" "ghcr.io x/y v0.1.2 arm64"
check "parse registry with port" "$(parse_image 127.0.0.1:5000/x/y:v1.0-amd64)" "127.0.0.1:5000 x/y v1.0 amd64"
check "parse plain multi-arch tag" "$(parse_image ghcr.io/x/y:v0.1)" "ghcr.io x/y v0.1 multi"
check "parse plain patch tag" "$(parse_image ghcr.io/x/y:v1.5.2)" "ghcr.io x/y v1.5.2 multi"
for ref in kuechenhelfer:dev ghcr.io/x/y:latest ghcr.io/x/y:v1 ghcr.io/x/y:v0.1-s390x ghcr.io/x/y@sha256:0000 x/y:v0.1-amd64; do
  check "no release image: $ref" "$(yes_no parse_image "$ref")" "no"
done

# --- stable tags ---
check "stable" "$(yes_no is_stable_tag v0.1-amd64 amd64)" "yes"
check "stable patch" "$(yes_no is_stable_tag v0.1.3-amd64 amd64)" "yes"
check "rc is not stable" "$(yes_no is_stable_tag v0.1-rc.1-amd64 amd64)" "no"
check "other arch" "$(yes_no is_stable_tag v0.1-arm64 amd64)" "no"
check "suffix after arch" "$(yes_no is_stable_tag v0.1-amd64-old amd64)" "no"
check "plain tag is stable for multi" "$(yes_no is_stable_tag v0.1 multi)" "yes"
check "plain patch tag is stable for multi" "$(yes_no is_stable_tag v0.1.3 multi)" "yes"
check "plain rc is not stable" "$(yes_no is_stable_tag v0.1-rc.1 multi)" "no"
check "arch tag is not stable for multi" "$(yes_no is_stable_tag v0.1-amd64 multi)" "no"
check "plain tag is not stable for an arch" "$(yes_no is_stable_tag v0.1 amd64)" "no"

# --- version order ---
check "v0.1 > v0.0" "$(yes_no version_gt v0.1 v0.0)" "yes"
check "v0.10 > v0.9" "$(yes_no version_gt v0.10 v0.9)" "yes"
check "v1.0 > v0.9.9" "$(yes_no version_gt v1.0 v0.9.9)" "yes"
check "v0.1.1 > v0.1" "$(yes_no version_gt v0.1.1 v0.1)" "yes"
check "v0.1 = v0.1.0" "$(yes_no version_gt v0.1 v0.1.0)$(yes_no version_gt v0.1.0 v0.1)" "nono"
check "final > rc" "$(yes_no version_gt v0.0 v0.0-rc.2)" "yes"
check "rc.3 > rc.2" "$(yes_no version_gt v0.0-rc.3 v0.0-rc.2)" "yes"
check "rc < final" "$(yes_no version_gt v0.0-rc.2 v0.0)" "no"
check "next rc > old final" "$(yes_no version_gt v0.1-rc.1 v0.0)" "yes"

# --- the registry's tag list (compact JSON as GHCR returns it) ---
check "tags from json" "$(tags_from_json '{"name":"x/y","tags":["v0.0-rc.1-amd64","v0.0-amd64","v0.0-arm64"]}' | tr '\n' ' ')" "v0.0-rc.1-amd64 v0.0-amd64 v0.0-arm64 "
check "repo name is no tag" "$(tags_from_json '{"name":"v-repo/y","tags":["v0.1-amd64"]}')" "v0.1-amd64"
check "no tags" "$(tags_from_json '{"name":"x/y","tags":null}')" ""
check "error answer" "$(tags_from_json '{"errors":[{"code":"DENIED"}]}')" ""

# --- choosing the next version ---
tags="v0.0-rc.2-amd64 v0.0-amd64 v0.1-amd64 v0.1-arm64 v0.2-rc.1-amd64 v0.10-amd64 v0.9-amd64"
check "newest stable" "$(newest_stable "$tags" amd64 v0.0-rc.2)" "v0.10-amd64"
check "already newest" "$(newest_stable "$tags" amd64 v0.10)" ""
check "skip failed" "$(newest_stable "$tags" amd64 v0.0-rc.2 v0.10-amd64)" "v0.9-amd64"
check "other arch" "$(newest_stable "$tags" arm64 v0.0)" "v0.1-arm64"
plain="v0.0 v0.1-amd64 v0.2-rc.1 v0.9 v0.10 v0.10-arm64 latest"
check "multi: newest plain tag" "$(newest_stable "$plain" multi v0.0)" "v0.10"
check "multi: already newest" "$(newest_stable "$plain" multi v0.10)" ""
check "multi: skip failed" "$(newest_stable "$plain" multi v0.0 v0.10)" "v0.9"
check "multi: candidate install moves to final" "$(newest_stable "v0.2-rc.1 v0.2" multi v0.2-rc.1)" "v0.2"

# --- switch in .env (missing means on) ---
ENV_FILE="$tmp/.env"; : > "$ENV_FILE"; unset KH_AUTO_UPDATE
check "on when missing" "$(yes_no auto_update_enabled)" "yes"
for v in true TRUE 1 yes; do printf 'KH_AUTO_UPDATE=%s\n' "$v" > "$ENV_FILE"; check "on: $v" "$(yes_no auto_update_enabled)" "yes"; done
for v in false FALSE 0 no off; do printf 'KH_AUTO_UPDATE=%s\n' "$v" > "$ENV_FILE"; check "off: $v" "$(yes_no auto_update_enabled)" "no"; done

# --- nightly cron job (other jobs of the user stay untouched) ---
check "cron line" "$(cron_line /srv/kh/ops)" "0 4 * * * '/srv/kh/ops/auto_update.sh' run --scheduled >> '/srv/kh/ops/auto_update.log' 2>&1 # kh-auto-update"
check "cron line with space" "$(cron_line '/Users/x/Mein Server/kh/ops')" "0 4 * * * '/Users/x/Mein Server/kh/ops/auto_update.sh' run --scheduled >> '/Users/x/Mein Server/kh/ops/auto_update.log' 2>&1 # kh-auto-update"
line=$(cron_line /srv/kh/ops); other=$(printf 'MAILTO=""\n5 * * * * /usr/bin/true')
check "empty crontab" "$(crontab_with "" "$line")" "$line"
check "keeps other jobs" "$(crontab_with "$other" "$line")" "$(printf '%s\n%s' "$other" "$line")"
check "on twice, one line" "$(crontab_with "$(crontab_with "$other" "$line")" "$line" | grep -c 'kh-auto-update')" "1"
check "off keeps other jobs" "$(crontab_without "$(crontab_with "$other" "$line")")" "$other"

# --- on/off against a stand-in crontab (tests never touch the real one) ---
onoff="$tmp/onoff/kh/ops"; mkdir -p "$tmp/bin"
copy_scripts "$onoff"
printf 'KH_AUTO_UPDATE=false\n' > "$onoff/.env"
printf '%s\n' '#!/bin/sh' 'case "$1" in -l) cat "$CRONTAB_FILE" 2>/dev/null || exit 1 ;; -) cat > "$CRONTAB_FILE" ;; esac' > "$tmp/bin/crontab"
# uname stand-in: Linux unless STUB_UNAME says Darwin, so the cron tests also run on a Mac
printf '%s\n' '#!/bin/sh' 'echo "${STUB_UNAME:-Linux}"' > "$tmp/bin/uname"
chmod +x "$tmp/bin/crontab" "$tmp/bin/uname"
export CRONTAB_FILE="$tmp/crontab"
printf '%s\n' '5 * * * * /usr/bin/true' > "$CRONTAB_FILE"
PATH="$tmp/bin:$PATH" sh "$onoff/auto_update.sh" on >/dev/null
check "on sets the switch" "$(env_value "$onoff/.env" KH_AUTO_UPDATE)" "true"
check "on adds the job, keeps the other" "$(grep -c . "$CRONTAB_FILE") $(grep -c "/onoff/kh/ops/auto_update.sh' run --scheduled" "$CRONTAB_FILE")" "2 1"
PATH="$tmp/bin:$PATH" sh "$onoff/auto_update.sh" on >/dev/null
check "on twice, one job" "$(grep -c 'kh-auto-update' "$CRONTAB_FILE")" "1"
PATH="$tmp/bin:$PATH" sh "$onoff/auto_update.sh" off >/dev/null
check "off clears the switch" "$(env_value "$onoff/.env" KH_AUTO_UPDATE)" "false"
check "off keeps the job, so the app's checkbox can switch on again" "$(grep -c . "$CRONTAB_FILE") $(grep -c 'kh-auto-update' "$CRONTAB_FILE")" "2 1"
rm -f "$CRONTAB_FILE"
check "on without any crontab" "$(PATH="$tmp/bin:$PATH" sh "$onoff/auto_update.sh" on >/dev/null 2>&1 && grep -c 'kh-auto-update' "$CRONTAB_FILE")" "1"

# --- macOS: a launchd agent instead of cron (crontab needs Full Disk Access there) ---
check "agent runs the script" "$(agent_plist /srv/kh/ops | grep -cF '<string>/bin/sh</string><string>/srv/kh/ops/auto_update.sh</string><string>run</string><string>--scheduled</string>')" "1"
check "agent at 4:00" "$(agent_plist /srv/kh/ops | grep -cF '<key>Hour</key><integer>4</integer><key>Minute</key><integer>0</integer>')" "1"
check "agent logs" "$(agent_plist /srv/kh/ops | grep -cF '<string>/srv/kh/ops/auto_update.log</string>')" "2"
check "agent escapes the path" "$(agent_plist '/Users/x/Tom & Jerry <1>/kh/ops' | grep -cF '/Users/x/Tom &amp; Jerry &lt;1&gt;/kh/ops/auto_update.sh')" "1"
if command -v plutil >/dev/null 2>&1; then  # macOS only: launchd must be able to read the file
  agent_plist '/Users/x/Tom & Jerry <1>/kh/ops' > "$tmp/agent.plist"
  check "agent is a valid plist" "$(yes_no plutil -lint "$tmp/agent.plist")" "yes"
fi
# launchctl stand-in: like the real one, bootstrap fails while loaded and bootout while not
printf '%s\n' '#!/bin/sh' 'echo "$*" >> "$LAUNCHCTL_LOG"; loaded="$LAUNCHCTL_LOG.loaded"' \
  'case "$1" in' \
  '  bootstrap) [ ! -e "$loaded" ] || exit 5; [ "${STUB_BOOTSTRAP_RC:-0}" -eq 0 ] || exit "$STUB_BOOTSTRAP_RC"; touch "$loaded" ;;' \
  '  bootout) [ -e "$loaded" ] || exit 3; rm -f "$loaded" ;;' \
  '  print) [ -e "$loaded" ] ;;' \
  'esac' > "$tmp/bin/launchctl"
chmod +x "$tmp/bin/launchctl"
# Runs the test install's auto_update.sh as on a Mac, with a test HOME and the stand-ins.
on_test_mac() {
  PATH="$tmp/bin:$PATH" STUB_UNAME=Darwin HOME="$tmp/home" LAUNCHCTL_LOG="$tmp/launchctl" sh "$onoff/auto_update.sh" "$@" 2>&1
}
agent="$tmp/home/Library/LaunchAgents/kuechenhelfer.auto-update.plist"
: > "$CRONTAB_FILE"
on_test_mac on >/dev/null
check "mac on: agent written" "$(grep -cF "<string>$onoff/auto_update.sh</string>" "$agent")" "1"
check "mac on: agent loaded" "$(grep -cx "bootstrap gui/$(id -u) $agent" "$tmp/launchctl")" "1"
check "mac on: cron untouched" "$(grep -c . "$CRONTAB_FILE")" "0"
check "mac status: scheduled" "$(on_test_mac status | grep -c 'Nächtlicher Job: eingetragen')" "1"
check "mac on twice" "$(on_test_mac on >/dev/null && echo ok)" "ok"
on_test_mac off >/dev/null
check "mac off: agent stays" "$(yes_no test -e "$agent")" "yes"
check "mac status: still scheduled" "$(on_test_mac status | grep -c 'Nächtlicher Job: eingetragen')" "1"
check "mac off twice" "$(on_test_mac off >/dev/null && echo ok)" "ok"
check "mac on: launchctl error" "$( (export STUB_BOOTSTRAP_RC=5; on_test_mac on >/dev/null) && echo 0 || echo $?)" "1"

# --- the checkbox in the app (data/kh/auto_update.json) beats .env; without the file .env decides ---
export KH_DATA_DIR="$tmp/appdata"; mkdir -p "$KH_DATA_DIR/kh"
ENV_FILE="$tmp/.env"
printf 'KH_AUTO_UPDATE=true\n' > "$ENV_FILE"
printf '{"enabled": false}\n' > "$KH_DATA_DIR/kh/auto_update.json"
check "file off beats .env on" "$(yes_no auto_update_enabled)" "no"
printf 'KH_AUTO_UPDATE=false\n' > "$ENV_FILE"
printf '{"enabled": true}\n' > "$KH_DATA_DIR/kh/auto_update.json"
check "file on beats .env off" "$(yes_no auto_update_enabled)" "yes"
printf '{"enabled":false}' > "$KH_DATA_DIR/kh/auto_update.json"
printf 'KH_AUTO_UPDATE=true\n' > "$ENV_FILE"
check "compact json" "$(yes_no auto_update_enabled)" "no"
printf 'garbage' > "$KH_DATA_DIR/kh/auto_update.json"
check "unreadable file falls back to .env" "$(yes_no auto_update_enabled)" "yes"
rm -f "$KH_DATA_DIR/kh/auto_update.json"
check "missing file: .env on" "$(yes_no auto_update_enabled)" "yes"
printf 'KH_AUTO_UPDATE=false\n' > "$ENV_FILE"
check "missing file: .env off" "$(yes_no auto_update_enabled)" "no"
unset KH_DATA_DIR
check "default folder is ./data" "$(kh_data_file auto_update.json)" "./data/kh/auto_update.json"

# on and off from the command line are the last word: they drop the app's checkbox so it cannot contradict them
mkdir -p "$onoff/data/kh"; printf '{"enabled": false}\n' > "$onoff/data/kh/auto_update.json"
PATH="$tmp/bin:$PATH" sh "$onoff/auto_update.sh" on >/dev/null
check "on drops the checkbox file" "$(yes_no test -e "$onoff/data/kh/auto_update.json")" "no"
printf '{"enabled": true}\n' > "$onoff/data/kh/auto_update.json"
PATH="$tmp/bin:$PATH" sh "$onoff/auto_update.sh" off >/dev/null
check "off drops the checkbox file" "$(yes_no test -e "$onoff/data/kh/auto_update.json")" "no"

# --- ops files inside the image (check_bundle.sh) ---
. "$here/check_bundle.sh"
ok=$(printf '%s\n' kh/ops/update.sh kh/ops/auto_update.sh kh/ops/check_bundle.sh kh/ops/nightly_job.sh kh/ops/backup_copy.sh kh/ops/backup-ort-aendern.command kh/ops/install.sh kh/ops/backup/backup.sh kh/ops/backup/Dockerfile kh/ops/backup/LIESMICH.txt kh/ops/backup/restore-guide-claude.md kh/ops/docker-compose.yml kh/ops/.env.example mealie/core/settings/settings.py)
check "complete bundle" "$(bundle_problems "$ok")" ""
check "update.sh missing" "$(bundle_problems "$(printf '%s\n' "$ok" | grep -vx kh/ops/update.sh)")" "kh/ops/update.sh fehlt"
# auto_update.sh loads these at start and update.sh builds the backup image: without them the
# next night's run would die before it could report anything.
# The backup image and the nightly copy put the restore guide next to every backup.
# A link on a Mac's desktop opens the double-click file that changes where the copies go.
for need in kh/ops/check_bundle.sh kh/ops/nightly_job.sh kh/ops/backup/backup.sh kh/ops/backup/Dockerfile \
  kh/ops/backup/LIESMICH.txt kh/ops/backup/restore-guide-claude.md kh/ops/backup-ort-aendern.command; do
  check "$need missing" "$(bundle_problems "$(printf '%s\n' "$ok" | grep -vx "$need")")" "$need fehlt"
done
# The install guide takes install.sh from the release image.
# The nightly copy to a removable drive runs it.
check "backup_copy.sh missing" "$(bundle_problems "$(printf '%s\n' "$ok" | grep -vx kh/ops/backup_copy.sh)")" "kh/ops/backup_copy.sh fehlt"
check "install.sh missing" "$(bundle_problems "$(printf '%s\n' "$ok" | grep -vx kh/ops/install.sh)")" "kh/ops/install.sh fehlt"
for bad in kh/ops/.env kh/ops/.env.pre-update kh/ops/data/mealie.db kh/ops/backups/a.zip kh/ops/data.pre-update/mealie.db kh/ops/.upgrade-test.x1/ops/.env kh/ops/.restore-test.x1/ops/backups/a.zip kh/ops/auto_update.log kh/ops/.auto_update.failed kh/ops/backup_copy.log kh/ops/.backup_copy.x1/copy kh/ops/rclone/rclone.conf kh/ops/cloud_backup.log kh/ops/.cloud_backup.x1/a.zip.age kh/ops/restore_test.log kh/ops/.restore_test.passed; do
  check "forbidden: $bad" "$(bundle_problems "$(printf '%s\n%s' "$ok" "$bad")")" "$bad darf nicht ins Image"
done

# --- run lock (a crash or power cut must not stop all later nights) ---
lock="$tmp/lock"
check "take lock" "$(yes_no take_lock "$lock")$(cat "$lock/pid")" "yes$$"
check "held by live process" "$(yes_no take_lock "$lock")" "no"
sh -c 'exit 0' & dead=$!; wait "$dead"; echo "$dead" > "$lock/pid"
check "stale lock taken over" "$(yes_no take_lock "$lock")" "yes"
release_lock "$lock"
check "lock released" "$(yes_no test -e "$lock")" "no"

# --- night turn: the jobs after the backup wait for it and for each other ---
NIGHT_LOCK="$tmp/night" NIGHT_WAIT=0 NIGHT_POLL=1
busy="$tmp/busy"
mkdir -p "$busy"
check "night turn when nothing runs" "$(yes_no night_turn "$busy")" "yes"
check "night turn while another job runs" "$(yes_no night_turn "$busy")" "no"
night_release
check "night lock released" "$(yes_no test -e "$NIGHT_LOCK")" "no"
touch "$busy/$BUSY_MARK"
check "night turn while a backup is written" "$(yes_no night_turn "$busy")" "no"
(sleep 1; rm -f "$busy/$BUSY_MARK") &
check "night turn after waiting for the backup" "$(NIGHT_WAIT=10 yes_no night_turn "$busy")" "yes"
night_release
touch -t 200001010000 "$busy/$BUSY_MARK"
check "a left-behind backup mark does not block" "$(yes_no night_turn "$busy")" "yes"
echo 1 > "$NIGHT_LOCK/pid"
night_release
check "a run releases only its own night lock" "$(yes_no test -e "$NIGHT_LOCK")" "yes"
release_lock "$NIGHT_LOCK"

# --- installing the unpacked ops files (.env and data stay) ---
root="$tmp/Mein Server"; mkdir -p "$root/kh/ops/data" "$tmp/stage/kh/ops"
echo secret-placeholder > "$root/kh/ops/.env"; echo db > "$root/kh/ops/data/mealie.db"; echo old > "$root/kh/ops/update.sh"
echo new > "$tmp/stage/kh/ops/update.sh"; echo added > "$tmp/stage/kh/ops/new.sh"
install_bundle "$tmp/stage" "$root"
check "file replaced" "$(cat "$root/kh/ops/update.sh")" "new"
check "file added" "$(cat "$root/kh/ops/new.sh")" "added"
check ".env untouched" "$(cat "$root/kh/ops/.env")" "secret-placeholder"
check "data untouched" "$(cat "$root/kh/ops/data/mealie.db")" "db"

# --- registry login for one pull, and the remembered failed version ---
check "auth json" "$(docker_auth_json ghcr.io user secret)" '{"auths":{"ghcr.io":{"auth":"dXNlcjpzZWNyZXQ="}}}'
FAILED="$tmp/failed"; mark_failed v0.1-amd64
check "failed tag" "$(failed_tag)" "v0.1-amd64"
clear_failed
check "failed cleared" "$(failed_tag)" ""

# --- check and run without network or Docker, in a copied test install ---
inst="$tmp/inst/kh/ops"
copy_scripts "$inst"
run_au() { (cd "$inst" && sh ./auto_update.sh "$@" 2>&1); }
printf 'KH_AUTO_UPDATE=false\nKH_IMAGE=ghcr.io/x/y:v0.0-amd64\n' > "$inst/.env"
check "switch off" "$(run_au run | grep -c 'aus')" "1"
check "switch off logged" "$(grep -c 'aus' "$inst/auto_update.log")" "1"
printf 'KH_IMAGE=kuechenhelfer:dev\n' > "$inst/.env"
check "dev image" "$(run_au run --scheduled | grep -c 'Entwicklungs-Image')" "1"
printf 'KH_IMAGE=127.0.0.1:9/x/y:v0.0-amd64\n' > "$inst/.env"
check "registry down: exit" "$( (cd "$inst" && sh ./auto_update.sh check >/dev/null 2>&1) && echo 0 || echo $?)" "1"
check "registry down: message" "$(run_au check | grep -c 'nicht erreichbar')" "1"
check "registry down: run exit" "$( (cd "$inst" && sh ./auto_update.sh run --scheduled >/dev/null 2>&1) && echo 0 || echo $?)" "1"
check "registry down: nothing marked" "$(yes_no test -e "$inst/.auto_update.failed")" "no"
check "lock removed" "$(yes_no test -e "$inst/.auto_update.lock")" "no"
check "bad option" "$( (cd "$inst" && sh ./auto_update.sh run --nightly >/dev/null 2>&1) && echo 0 || echo $?)" "2"

# --- result of update.sh (0 updated, 1 failed and old version back, 3 rollback failed,
# 4 stopped before any change) ---
report() { echo "$1" >> "$tmp/reports"; }   # stub: records up/down instead of pushing
FAILED="$tmp/failed2"; : > "$tmp/reports"
check "update ok" "$(finish_update 0 v0.1-amd64 && echo 0 || echo $?)$(failed_tag)" "0"
check "update failed" "$(finish_update 1 v0.1-amd64 && echo 0 || echo $?)$(failed_tag)" "1v0.1-amd64"
check "ok clears marker" "$(finish_update 0 v0.1-amd64 >/dev/null; failed_tag)" ""
check "stopped before any change: not marked" "$(finish_update 4 v0.1-amd64 && echo 0 || echo $?)$(failed_tag)" "1"
check "killed by a signal (rc 143): not marked" "$(finish_update 143 v0.1-amd64 && echo 0 || echo $?)$(failed_tag)" "1"
check "rollback failed" "$(finish_update 3 v0.1-amd64 && echo 0 || echo $?)" "3"
check "reports" "$(tr '\n' ' ' < "$tmp/reports")" "up down up down down down "

# --- run end to end with stand-ins for curl and docker (spec steps 7 to 11) ---
# The bundle's auto_update.sh is longer than the running one: after cp has replaced the file in
# place, the running shell must stop at its own end instead of reading on into the new one.
stubs="$tmp/stubs"; mkdir -p "$stubs"
printf '%s\n' '#!/bin/sh' 'case "$*" in *"-K -"*) cat >/dev/null ;; esac' \
  'case "$*" in *"/token?"*) echo "{\"token\":\"t\"}" ;; *"/tags/list"*) echo "{\"name\":\"x/y\",\"tags\":[\"v0.0-amd64\",\"v0.1-amd64\",\"v0.2-rc.1-amd64\"]}" ;; *) exit 22 ;; esac' \
  > "$stubs/curl"
printf '%s\n' '#!/bin/sh' 'echo "$*" >> "$DOCKER_CALLS"' \
  'case "$1" in context) echo unix:///stub.sock ;; create) echo cid1 ;; cp) cp -R "$BUNDLE_SRC/." "$3" ;; esac' \
  > "$stubs/docker"
chmod +x "$stubs/curl" "$stubs/docker"
bundle="$tmp/bundle"; mkdir -p "$bundle/kh/ops/backup" "$bundle/mealie/core/settings"
cp "$here/auto_update.sh" "$here/check_bundle.sh" "$here/nightly_job.sh" "$bundle/kh/ops/"
cp "$here/backup/backup.sh" "$bundle/kh/ops/backup/"
echo 'echo "TAIL OF THE NEW FILE RAN"' >> "$bundle/kh/ops/auto_update.sh"
printf '%s\n' '#!/bin/sh' 'echo "update.sh stand-in: $1"' 'exit "${STUB_UPDATE_RC:-0}"' > "$bundle/kh/ops/update.sh"
: > "$bundle/kh/ops/backup/Dockerfile"; : > "$bundle/kh/ops/docker-compose.yml"; : > "$bundle/kh/ops/install.sh"; : > "$bundle/kh/ops/backup_copy.sh"
: > "$bundle/kh/ops/backup/LIESMICH.txt"; : > "$bundle/kh/ops/backup/restore-guide-claude.md"; : > "$bundle/kh/ops/backup-ort-aendern.command"
: > "$bundle/mealie/core/settings/settings.py"

# Runs "auto_update.sh run" in a fresh test install with the stand-ins; prints the output and
# then "exit N" with the exit code. The stand-in update.sh exits with UPDATE_RC.
run_stubbed() {  # update_rc
  ops="$tmp/run$1/kh/ops"; copy_scripts "$ops"
  printf 'KH_IMAGE=registry.example.invalid/x/y:v0.0-amd64\n' > "$ops/.env"
  rc=0
  out=$(cd "$ops" && PATH="$stubs:$PATH" DOCKER_CALLS="$tmp/docker$1" BUNDLE_SRC="$bundle" STUB_UPDATE_RC="$1" \
    sh ./auto_update.sh run 2>&1) || rc=$?
  printf '%s\nexit %s\n' "$out" "$rc"
}
res=$(run_stubbed 0)
check "run: update.sh gets the new image" "$(printf '%s\n' "$res" | grep -c 'update.sh stand-in: registry.example.invalid/x/y:v0.1-amd64')" "1"
check "run: reports the update" "$(printf '%s\n' "$res" | grep -c 'Aktualisiert auf v0.1-amd64')" "1"
check "run: running shell stops at its own end" "$(printf '%s\n' "$res" | grep -c 'TAIL OF THE NEW FILE RAN')" "0"
check "run: exit 0" "$(printf '%s\n' "$res" | tail -1)" "exit 0"
check "run: new files installed" "$(grep -c 'TAIL OF THE NEW FILE RAN' "$tmp/run0/kh/ops/auto_update.sh")" "1"
check "run: lock and working folder gone" "$(ls -a "$tmp/run0/kh/ops" | grep -c '^\.auto_update\.')" "0"
check "run: pulled the new image once" "$(grep -c '^pull -q registry.example.invalid/x/y:v0.1-amd64$' "$tmp/docker0")" "1"
res=$(run_stubbed 1)
check "run, update fails: exit 1" "$(printf '%s\n' "$res" | tail -1)" "exit 1"
check "run, update fails: version marked" "$(cat "$tmp/run1/kh/ops/.auto_update.failed")" "v0.1-amd64"
res=$(run_stubbed 3)
check "run, rollback fails: exit 3" "$(printf '%s\n' "$res" | tail -1)" "exit 3"
check "run, rollback fails: emergency reported" "$(printf '%s\n' "$res" | grep -c 'NOTFALL')" "1"

# --- every run leaves one line for the app: date | up/down | result | version ---
status_of() { cat "$tmp/run$1/kh/ops/data/kh/auto_update_status.txt" 2>/dev/null; }
check "status after update" "$(status_of 0 | sed -E 's/^[0-9-]+ [0-9:]+ //')" "| up | Aktualisiert auf v0.1-amd64 | v0.0-amd64"
check "status has a date" "$(status_of 0 | grep -cE '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2} \| ')" "1"
check "status after failure" "$(status_of 1 | sed -E 's/^[0-9-]+ [0-9:]+ //')" "| down | Update auf v0.1-amd64 fehlgeschlagen, die bisherige Version läuft weiter | v0.0-amd64"
check "status is one line" "$(status_of 3 | grep -c .)" "1"
printf 'KH_AUTO_UPDATE=false\nKH_IMAGE=ghcr.io/x/y:v0.0-amd64\n' > "$inst/.env"
run_au run --scheduled >/dev/null
check "status when switched off" "$(sed -E 's/^[0-9-]+ [0-9:]+ //' "$inst/data/kh/auto_update_status.txt")" "| up | Automatische Updates sind aus (KH_AUTO_UPDATE), nichts zu tun. | v0.0-amd64"

# --- argument checks ---
check "usage without command" "$(sh "$here/auto_update.sh" >/dev/null 2>&1 && echo 0 || echo $?)" "2"
check "usage unknown command" "$(sh "$here/auto_update.sh" start >/dev/null 2>&1 && echo 0 || echo $?)" "2"

[ "$failures" -eq 0 ] && echo "all auto-update tests passed" || { echo "$failures check(s) failed"; exit 1; }
