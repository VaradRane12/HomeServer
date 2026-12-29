# Configuration copies

Compose files and scripts copied from both servers and the gateway on 28 and 29 December 2026, with private values removed. They are for reading and rebuilding. **Editing them does not change the servers.**

The main server is called `homeserver` throughout. The live machine has a different name, so set `/home/homeserver`, `HOST` and the `host` labels to match yours.

## Where each folder belongs

| Folder here | Live folder |
|---|---|
| `homeserver/<name>` | `~/docker/<name>` on homeserver, except the ones below |
| `homeserver/immich-app`, `homeserver/immich-pet-tagger`, `homeserver/slipstream`, `homeserver/yarn_it` | The same name directly in `~` |
| `homeserver/immich-backup` | `~/immich-backup` |
| `homeserver/portfolio`, `homeserver/yarnit-backup` | The same name directly in `~`. Their scripts put the cloud copy in `~/docker` on the gateway |
| `homeserver/yarn_it/backup-db.sh` | `~/dbmove/backup-db.sh` |
| `homeserver/host` | Directly in `~`. `fix-photo-drive.sh` is named `fix-before-leaving.sh` there |
| `gateway/<name>` | `~/docker/<name>` on the rented server. Authentik's file is called `compose.yml` there |
| `homeserver2/<name>` | `~/stacks/<name>` on homeserver2 |
| `homeserver2/immich_ml` | `~/stacks/windows/immich_ml` |

`homeserver/yarn_it`, `homeserver/slipstream` and `homeserver/yarn-stash` hold only the compose file. The app code is elsewhere. `homeserver/portfolio` leaves out the pages and the Instagram program.

## Placeholders to replace

| Placeholder | Put here |
|---|---|
| `HOMESERVER_TAILSCALE_IP`, `HS2_TAILSCALE_IP` | Each server's Tailscale address |
| `example.com`, `shop.example.com` | Your domains |
| `PANGOLIN_SERVER_SECRET` | A long random text, in Pangolin's `config.yml` |
| `GATEWAY_IP` | The rented server's address, in the two `backup.sh` files |
| `you@example.com` | Your address, for certificate notices |
| `YOUR-DRIVE-UUID` | The USB drive's ID, from `lsblk -f` |
| `HOME_WIFI` | The name of the saved home Wi-Fi connection on that server |
| `phone-hotspot` | The name of the saved hotspot connection |

Find every place that needs one:

```bash
grep -rnE 'GATEWAY_IP|HOMESERVER_TAILSCALE_IP|HS2_TAILSCALE_IP|example\.com|HOME_WIFI|phone-hotspot' configs/
```

## Secrets each stack needs

Put these in a file called `.env` beside the compose file, and run `chmod 600 .env`. Git ignores such files here.

| Stack | Names |
|---|---|
| `gateway/authentik` | `PG_PASS`, `AUTHENTIK_SECRET_KEY` |
| `gateway/pangolin` | `CLOUDFLARE_DNS_API_TOKEN` |
| `homeserver/immich-app` | `UPLOAD_LOCATION`, `DB_DATA_LOCATION`, `IMMICH_VERSION`, `DB_USERNAME`, `DB_PASSWORD`, `DB_DATABASE_NAME` |
| `homeserver/immich-pet-tagger` | `IMMICH_API_KEY_USER1`, `IMMICH_API_KEY_USER2` |
| `homeserver/media-share` | `SHARE_PASSWORD` |
| `homeserver/monitoring` | `NTFY_TOPIC`, `NTFY_TOKEN` |
| `homeserver/newt` | `NEWT_ID`, `NEWT_SECRET` |
| `homeserver/npm` | `NPM_INITIAL_ADMIN_PASSWORD` |
| `homeserver/paperless` | `PAPERLESS_DB_PASSWORD` |
| `homeserver/portfolio/backup` | `NEWT_ID`, `NEWT_SECRET`, saved by `newt.sh` |
| `homeserver/slipstream` | `PORT` (8095) |
| `homeserver/terrainsense-logs` | `GRAFANA_ADMIN_PASSWORD` |
| `homeserver/yarn_it` | Its own `.env.local` and `tools/estimator/.env`. See the shop's repository |
| `homeserver2/media` | `ADMIN_USER`, `ADMIN_PASSWORD`, `SHARE_PASSWORD` |
| `homeserver2/minecraft` | `RCON_PASSWORD`, `DISCORD_TOKEN` |
| `homeserver2/monitoring` | `NTFY_URL`, `NTFY_TOPIC`, `NTFY_TOKEN` |

A few private parts of the live setup are left out of these copies. `SHARE_PASSWORD` must be the same on both servers.

Some of these names were introduced for these copies, so the live files can differ.
