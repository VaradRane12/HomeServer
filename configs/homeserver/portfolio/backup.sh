#!/bin/sh
# Runs on the homeserver, after each deploy and every hour: copy the site to the cloud server.
set -e
cd "$(dirname "$0")"
[ -s site/index.html ] && [ -s insta/photos.json ] && [ -s insta/yarn.json ] || { echo "backup: site looks incomplete, not copying"; exit 1; }
to=ubuntu@GATEWAY_IP
ssh="ssh -i $HOME/.ssh/a1key -o BatchMode=yes -o ConnectTimeout=15"
$ssh $to 'mkdir -p ~/docker/portfolio'
rsync -az --delete --delay-updates -e "$ssh" site insta "$to:docker/portfolio/"
rsync -az --inplace -e "$ssh" nginx.conf backup/docker-compose.yml backup/newt.sh "$to:docker/portfolio/"
$ssh $to 'cd ~/docker/portfolio && docker compose up -d --quiet-pull && docker exec portfolio-backup nginx -t && docker exec portfolio-backup nginx -s reload'
