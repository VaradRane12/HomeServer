#!/bin/bash
# Repair the Immich photo drive (/dev/sdb1, /mnt/immich-hdd) and reboot homeserver into the new kernel.
# Run:  sudo bash ~/fix-before-leaving.sh
set -u
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }

# containers that use the drive (Immich server + its database, pet taggers ...)
users=$(docker ps -q | xargs -r docker inspect --format '{{.Name}} {{range .Mounts}}{{.Source}} {{end}}' \
        | grep /mnt/immich-hdd | cut -d' ' -f1 | tr -d / | tr '\n' ' ')
echo ">> stopping: $users"
docker stop $users

echo ">> unmounting /mnt/immich-hdd"
if ! umount /mnt/immich-hdd; then
  echo "!! still in use:"; fuser -vm /mnt/immich-hdd
  echo "!! not repaired. Starting containers again."; docker start $users; exit 1
fi

echo ">> checking + repairing (a few minutes)"
e2fsck -f -y /dev/sdb1
rc=$?
echo ">> e2fsck exit code $rc  (0 = was clean, 1 = errors fixed, 2 = fixed + reboot wanted, 4+ = NOT fixed)"

mount /mnt/immich-hdd && echo ">> mounted again"
docker start $users
[ $rc -ge 4 ] && { echo "!! repair failed, do NOT reboot; read the output above first"; exit 1; }

echo
read -r -p ">> Reboot now to load kernel 7.0.0-43 + updates (homeserver up 8 weeks)? [y/N] " a
[ "$a" = y ] && systemctl reboot
