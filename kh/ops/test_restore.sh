#!/bin/sh
# KH: tests the logic of restore_test.sh without Docker: which recipes a backup holds, which a
# restored database holds, which backup files are missing after a restore, the monthly job and the argument checks.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
set -- --lib
. "$here/restore_test.sh"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
failures=0

# Reports a failed check without stopping, so all checks run.
check() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: expected '$3', got '$2'"; failures=$((failures + 1)); fi
}

# A self-made backup in Mealie's layout and a database as a restore would leave it.
python3 - "$tmp" <<'EOF'
import json, sqlite3, sys, zipfile
tmp = sys.argv[1]
with zipfile.ZipFile(f"{tmp}/backup.zip", "w") as z:
    z.writestr("database.json", json.dumps({"recipes": [{"slug": "kh-test-zopf"}, {"slug": "kh-test-apfelkuchen"}]}))
    z.writestr("data/recipes/1/images/original.webp", b"image")
    z.writestr("data/users/", b"")
    z.writestr("data/mealie_2026.01.01.bak.db", b"old copy")
with zipfile.ZipFile(f"{tmp}/no-database.zip", "w") as z:
    z.writestr("notes.txt", "kein Mealie-Backup")
db = sqlite3.connect(f"{tmp}/mealie.db")
db.execute("create table recipes (slug text)")
db.executemany("insert into recipes values (?)", [("kh-test-zopf",), ("kh-test-apfelkuchen",)])
db.commit()
EOF

# --- recipes: both sides sorted, so the lists compare as they are ---
check "recipes in the backup" "$(backup_recipes "$tmp/backup.zip" | tr '\n' ' ')" "kh-test-apfelkuchen kh-test-zopf "
check "recipes in the restored database" "$(restored_recipes "$tmp/mealie.db" | tr '\n' ' ')" "kh-test-apfelkuchen kh-test-zopf "
check "zip without database.json fails" "$(backup_recipes "$tmp/no-database.zip" >/dev/null 2>&1 && echo 0 || echo 1)" "1"

# --- files: every file in a folder below data/ must be back; Mealie skips loose files there on
# purpose (old database copies), and folder entries do not count ---
mkdir -p "$tmp/data/users"
check "missing file is listed" "$(missing_files "$tmp/backup.zip" "$tmp/data")" "recipes/1/images/original.webp"
mkdir -p "$tmp/data/recipes/1/images" && touch "$tmp/data/recipes/1/images/original.webp"
check "nothing missing" "$(missing_files "$tmp/backup.zip" "$tmp/data")" ""

# --- the throwaway install holds the real data: only this machine reaches it, and it reaches nothing ---
mkdir "$tmp/work" && WORK="$tmp/work" OPS="$here" && prepare_install example/image:v1 && isolate_install
check "only this machine reaches it" "$(env_value "$tmp/work/ops/.env" KH_BIND)" "127.0.0.1"
check "no way out, and gone after a reboot" "$(grep -c 'enable_ip_masquerade: "false"\|restart: "no"' "$tmp/work/ops/docker-compose.override.yml")" "2"

# --- the job: tests when the last passed test is a month old, reports to the backup's monitor ---
calls="$tmp/calls"
push() { echo "push $1" >> "$calls"; }
test_newest() { echo tested >> "$calls"; echo "1/3 Start"; echo "Ergebnis"; return "${STUB_RC:-0}"; }
ops="$tmp/ops"; mkdir -p "$ops/backups" && touch "$ops/backups/a.zip" "$ops/.env"
job() {  # [--scheduled]; prints the exit code and what happened
  : > "$calls"; rc=0; (cd "$ops" && run_cmd "$@") >/dev/null 2>&1 || rc=$?
  echo "$rc $(tr '\n' ' ' < "$calls")"
}
check "cron line at 5:15" "$(cron_line /srv/kh/ops)" "15 5 * * * '/srv/kh/ops/restore_test.sh' run --scheduled >> '/srv/kh/ops/restore_test.log' 2>&1 # kh-restore-test"
check "never passed: tests" "$(job --scheduled)" "0 tested push up "
check "passed this month: nothing to do" "$(job --scheduled)" "0 "
check "by hand it always tests" "$(job)" "0 tested push up "
check "the log holds the result line" "$(tail -n 1 "$ops/restore_test.log" | cut -c18-)" "Ergebnis"
touch -t 202601010500 "$ops/.restore_test.passed"
check "a failed test is reported" "$(STUB_RC=1 job --scheduled)" "1 tested push down "
check "and repeated the next night" "$(job --scheduled)" "0 tested push up "

# --- arguments: at most one backup, and it must exist ---
check "two arguments: usage" "$(sh "$here/restore_test.sh" a.zip b.zip >/dev/null 2>&1 && echo 0 || echo $?)" "2"
check "missing backup: error" "$(sh "$here/restore_test.sh" "$tmp/nope.zip" >/dev/null 2>&1 && echo 0 || echo $?)" "1"

[ "$failures" -eq 0 ] && echo "all restore tests passed" || { echo "$failures check(s) failed"; exit 1; }
