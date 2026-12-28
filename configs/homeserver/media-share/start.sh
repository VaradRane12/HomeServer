#!/bin/sh
set -e
[ -n "$SHARE_PASSWORD" ]
printf '%s\n%s\n' "$SHARE_PASSWORD" "$SHARE_PASSWORD" | smbpasswd -s -a media >/dev/null
unset SHARE_PASSWORD
exec smbd --foreground --no-process-group --debug-stdout
