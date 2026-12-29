#!/bin/sh
# Runs on the homeserver every hour: copy the shop's catalogue, photos and code to the cloud server.
# Orders, customers, estimate uploads and secret keys never leave home.
set -e
cd "$(dirname "$0")"
repo=$HOME/yarn_it
to=ubuntu@GATEWAY_IP
ssh="ssh -i $HOME/.ssh/a1key -o BatchMode=yes -o ConnectTimeout=15"
rest=data/rest/v1
photos=data/storage/v1/object/public/yarnPhotos
exec 9> .lock; flock -n 9 || { echo "backup: already running"; exit 0; }
mkdir -p $rest $photos
query() { docker exec supabase-db psql -U postgres -v ON_ERROR_STOP=1 -Atc "$1"; }

for t in products collections pages menus; do
  query "select coalesce(json_agg(t), '[]') from public.$t t" > $rest/$t.tmp
done
[ "$(query 'select count(*) from public.products')" -gt 0 ] || { echo "backup: no products, not copying"; exit 1; }
query "select name from storage.objects where bucket_id = 'yarnPhotos'" > photos.txt
[ -s photos.txt ] || { echo "backup: no photos, not copying"; exit 1; }
# Every upload gets a new name, so a photo we already have never changes.
while IFS= read -r name; do
  [ -s "$photos/$name" ] && continue
  mkdir -p "$(dirname "$photos/$name")"
  curl -fsS --globoff -o "$photos/$name.tmp" "http://172.17.0.1:8100/storage/v1/object/public/yarnPhotos/$name" < /dev/null ||
    { echo "backup: could not copy photo $name"; rm -f "$photos/$name.tmp"; continue; }
  mv "$photos/$name.tmp" "$photos/$name"
done < photos.txt
(cd $photos && find . -type f | sed 's|^\./||' | grep -vxFf ../../../../../../photos.txt | while IFS= read -r old; do rm -- "$old"; done) || true
for t in products collections pages menus; do mv $rest/$t.tmp $rest/$t; done

{ grep -E '^(SITE_NAME|VERCEL_PROJECT_PRODUCTION_URL)=' "$repo/.env.local"
  cat <<'ENV'
COMMERCE_PROVIDER=supabase
NEXT_PUBLIC_SUPABASE_URL=http://172.17.0.1:8100
SUPABASE_SERVICE_ROLE_KEY=not-a-real-key
COMMERCE_REVALIDATION_SECRET=local-only
NEXT_PUBLIC_BROWSE_ONLY=1
ENV
} > web.env

$ssh $to 'mkdir -p ~/docker/yarnit-backup'
rsync -az --delete --delay-updates -e "$ssh" data "$to:docker/yarnit-backup/"
rsync -az --inplace -e "$ssh" docker-compose.yml nginx.conf web.env "$to:docker/yarnit-backup/"
$ssh $to 'cd ~/docker/yarnit-backup && docker compose up -d --quiet-pull gateway && docker exec yarnit-backup nginx -t -q && docker exec yarnit-backup nginx -s reload'

# Rebuild only when the code changed. If the build fails, the old copy keeps running.
rev=$(git -C "$repo" rev-parse HEAD)
if [ "$($ssh $to 'cat ~/docker/yarnit-backup/built 2>/dev/null' || true)" != "$rev" ]; then
  git -C "$repo" archive HEAD | $ssh $to "set -e; cd ~/docker/yarnit-backup; rm -rf src; mkdir src; tar x -C src; cp web.env src/.env.local
    docker build -q --network host --label yarnit-backup -t local/yarnit-backup src > /dev/null; rm -rf src; echo $rev > built"
fi
$ssh $to 'cd ~/docker/yarnit-backup && docker compose up -d && sleep 5 &&
  docker exec yarnit-backup-web wget -qO /dev/null --post-data= "http://127.0.0.1:3000/api/revalidate?secret=local-only" &&
  docker image prune -f --filter label=yarnit-backup > /dev/null'
echo "backup: ok $(date '+%F %T')"
