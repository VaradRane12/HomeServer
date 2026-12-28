#!/bin/bash
# Copies Immich originals, profile pictures and DB dumps to the USB drive "Karu".
# Adds/updates only: photos deleted in Immich stay on the drive.
# Thumbnails and transcoded videos are skipped, Immich can regenerate them.
# Usage: backup.sh [extra rsync options, e.g. --dry-run]
set -uo pipefail
SRC=/mnt/immich-hdd/library
MNT=/mnt/karu
UUID=YOUR-DRIVE-UUID
DEST=$MNT/immich-backup/library
log() { echo "$(date '+%F %T') $*"; }

exec 9>"$HOME/immich-backup/.lock"
flock -n 9 || { log "SKIPPED: a backup is already running"; exit 0; }
[ "$(findmnt -rno UUID "$MNT")" = "$UUID" ] || { log "FAILED: USB drive Karu is not mounted at $MNT"; exit 1; }
mountpoint -q /mnt/immich-hdd && [ -d "$SRC/upload" ] || { log "FAILED: Immich library not found at $SRC"; exit 1; }
[ -d "$DEST" ] || { log "FAILED: $DEST is missing"; exit 1; }

log "START $*"
rc=0
# DB dumps first, then files: everything a dump refers to is then on the drive too.
for d in backups profile library upload; do
  # exFAT has no Linux owners/permissions, so copy only contents and times
  nice -n 15 ionice -c3 rsync -rt --modify-window=2 --partial-dir=.rsync-partial --stats "$@" "$SRC/$d/" "$DEST/$d/" \
    | grep -E "regular files transferred|Total transferred file size" | sed "s/^/  $d: /"
  s=${PIPESTATUS[0]}
  # 24 = a file vanished while copying (Immich moved it), harmless
  [ "$s" = 0 ] || [ "$s" = 24 ] || { log "rsync error $s in $d"; rc=1; }
done
[ $rc = 0 ] && log "OK, $(df -h --output=avail "$MNT" | tail -1 | tr -d ' ') free on Karu" || log "FAILED, see errors above"
exit $rc
