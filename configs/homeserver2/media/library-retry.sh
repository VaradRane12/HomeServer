#!/bin/sh
# Run every minute by cron. Docker does not retry a container whose network library failed to mount
# (for example homeserver still booting after a power cut), so retry it here. Containers that were
# stopped by hand have no mount error and are left alone.
PATH=/usr/local/bin:/usr/bin:/bin
for c in ${*:-jellyfin}; do
  s=$(docker inspect -f '{{.State.Status}} {{.State.Error}}' "$c" 2>/dev/null) || continue
  case "$s" in
    running*) ;;
    *"error while mounting volume"*)
      docker start "$c" >/dev/null 2>&1 && logger -t media-library-retry "started $c, library is back" ;;
  esac
done
exit 0
