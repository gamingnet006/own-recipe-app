# KH: small backup container (D21): cron, curl for Mealie's API, unzip to verify archives,
# age to encrypt the copies on a removable drive (backup_copy.sh, D32).
# KH: digest pinned like docker/Dockerfile (alpine:3.22), from mirror.gcr.io like there (D108)
FROM mirror.gcr.io/library/alpine:3.22@sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f

# the pinned base keeps its packages of release day: upgrade them to Alpine's security fixes (OpenSSL, zlib, busybox)
RUN apk upgrade --no-cache && apk add --no-cache curl unzip tzdata age

COPY backup.sh restore.sh run.sh /usr/local/bin/
# the restore guide that backup.sh puts next to the backups
COPY LIESMICH.txt restore-guide-claude.md /usr/local/share/kuechenhelfer/
RUN chmod +x /usr/local/bin/backup.sh /usr/local/bin/restore.sh /usr/local/bin/run.sh

CMD ["/usr/local/bin/run.sh"]
