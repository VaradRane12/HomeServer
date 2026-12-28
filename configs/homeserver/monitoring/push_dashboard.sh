#!/bin/sh
# Uploads dashboards/home-servers.json to Grafana (Home Servers folder).
cd "$(dirname "$0")"
. ../terrainsense-logs/.env
python3 -c 'import json,sys; print(json.dumps({"dashboard": json.load(open("dashboards/home-servers.json")), "folderUid": "home-servers", "overwrite": True}))' |
  curl -s -X POST "http://admin:${GRAFANA_ADMIN_PASSWORD}@localhost:3010/api/dashboards/db" -H 'Content-Type: application/json' -d @-
echo
