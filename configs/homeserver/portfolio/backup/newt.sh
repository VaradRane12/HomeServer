#!/bin/sh
# Connect the backup copy to Pangolin with the ID and secret of its new Newt site.
cd "$(dirname "$0")" || exit 1
umask 077
printf 'Newt ID: '; read -r id
printf 'Newt secret (it stays hidden): '; stty -echo; read -r secret; stty echo; echo
[ -n "$id" ] && [ -n "$secret" ] || { echo "Nothing saved."; exit 1; }
printf 'COMPOSE_PROFILES=tunnel\nNEWT_ID=%s\nNEWT_SECRET=%s\n' "$id" "$secret" > .env
docker compose up -d && sleep 8 && docker logs --tail 8 portfolio-newt
