# Storage and backups

Where everything is kept, what has a second copy, and how to get it back.

- [The drives](#the-drives)
- [Where data lives](#where-data-lives)
- [What is covered](#what-is-covered)
- [Back up the photos](#back-up-the-photos)
- [Restoring](#restoring)
- [Suggested next steps](#suggested-next-steps)

## The drives

| Drive | Server | Size | Used | Holds |
|---|---|---|---|---|
| 2 TB hard drive | homeserver | 1.8 TB | 31% | The system, every app, the film library |
| 1 TB hard drive | homeserver, at `/mnt/immich-hdd` | 916 GB | 28% | Photos and their database |
| 512 GB SSD | homeserver2 | 468 GB | 38% | The system, AI models, Minecraft |
| 1 TB USB drive | Kept in another place | 1 TB | | The photo backup |

Drive health is in [performance](performance.md#drives).

## Where data lives

| Data | Folder | Server |
|---|---|---|
| Photo originals, thumbnails, database dumps | `/mnt/immich-hdd/library` | homeserver |
| Immich database | `/mnt/immich-hdd/postgres` | homeserver |
| Film library | `~/media-library` | homeserver |
| Paperless documents and database | `~/docker/paperless` | homeserver |
| OpenCloud files and settings | `~/opencloud-data` | homeserver |
| Shop database and uploaded files | `~/supabase/volumes` | homeserver |
| Shop nightly backups | `~/backups/yarnit` | homeserver |
| Portfolio pages and Instagram pictures | `~/portfolio/site`, `~/portfolio/insta` | homeserver |
| Yarn stash | `~/docker/yarn-stash/data` | homeserver |
| Obsidian notes | `/opt/couchdb_data` | homeserver |
| Home Assistant | `~/homeassistant` | homeserver |
| Measurements, logs, dashboards | Docker volumes `monitoring_prometheus-data`, `terrainsense-logs_loki-data`, `terrainsense-logs_grafana-data` | homeserver |
| Minecraft world and backups | `~/stacks/minecraft/data`, `~/stacks/minecraft/backups` | homeserver2 |
| AI models | Docker volumes `ollama_ollama`, `immich_remote_ml_model-cache` | homeserver2 |

The film library reaches homeserver2 over the network. The [Jellyfin guide](media-server.md#where-films-are-stored) explains how.

## What is covered

| Data | Copied by | How often | Where to | Survives homeserver's drive failing? | Survives a fire? |
|---|---|---|---|---|---|
| Photos and Immich database | `backup.sh`, by hand | When you run it. Last: 27 Dec 2026 | USB drive, kept elsewhere | Yes | Yes |
| Immich database | Immich itself | Nightly, 02:00 | Same drive as the photos | No | Only through the USB copy |
| Shop products and photos | [`yarnit-backup/backup.sh`](backup-sites.md#what-is-copied) | Hourly | The gateway, in the cloud | Yes | Yes |
| Portfolio pages | [`portfolio/backup.sh`](backup-sites.md#what-is-copied) | Hourly | The gateway, in the cloud | Yes | Yes |
| Shop database and files, with orders and customers | `backup-db.sh` | Nightly, 03:30 | **Same drive as the shop** | **No** | **No** |
| Minecraft world | `minecraft-backups` | Hourly while played | Same drive as the world | Not on homeserver | No |
| Films | None, by choice | | Large, and not precious | No | No |
| **OpenCloud files** | **None found** | | | **No** | **No** |
| **Obsidian notes** | **None found** | | | The devices hold copies | |
| **Yarn stash** | **None found** | | | **No** | **No** |
| **Home Assistant** | **None found** | | | **No** | **No** |
| **Paperless** | **None found** | | | It is empty today | |
| **Pangolin and Authentik** (routes, users, logins) | **None found** | | | Yes, it is elsewhere, but not the rented server failing | Yes, same limit |
| **Settings:** proxy, AdGuard, Grafana, ntfy, `.env` files | **None found.** Compose files are copied in this repository | | | **No** | **No** |

"None found" means no scheduled job, timer or script for it was seen on the two laptops or the rented server.

The backup job of an older Minecraft server on homeserver was [removed](known-issues.md#fixed) on 28 December. Its files are still in `~/mc_server/backups`.

## Back up the photos

1. Plug the USB drive into homeserver and mount it:

   ```bash
   sudo mount /mnt/karu
   ```

2. Run the copy, and wait for `OK` at the end:

   ```bash
   ~/immich-backup/backup.sh
   ```

3. Unmount it before unplugging:

   ```bash
   sudo umount /mnt/karu && sudo udisksctl power-off -b /dev/disk/by-uuid/YOUR-DRIVE-UUID
   ```

What the script does:

- Copies database dumps first, then profile pictures and photos, so every photo a dump mentions is on the drive too.
- Only adds and updates. A photo deleted in Immich stays on the drive.
- Skips thumbnails and converted videos, which Immich can make again.
- Refuses to run if the right drive is not mounted, and if another copy is running.
- Writes failures to its output only. **There is no alert.**

Anything added since the last run exists only on homeserver.

**What was checked on 27 December:** all file sizes and dates matched, and 388 randomly chosen files were identical when compared in full. A restore was not tried.

## Restoring

**No restore has been tested, for any app.** Practise before you need one. Always stop the app first, and keep the broken data by renaming it, not deleting it.

### Restore photos

1. Copy `library`, `upload`, `profile` and `backups` from `immich-backup/library` on the USB drive into `/mnt/immich-hdd/library`.
2. Start Immich with an empty database and follow Immich's own restore guide with the newest file in `backups`. Use the Immich version that made the dump (3.4.0 for the December copy).
3. In Administration, Jobs, regenerate thumbnails.

### Restore the shop

The nightly files are `db-DATE.dump` and `files-DATE.tar.gz` in `~/backups/yarnit`. Check that a dump can be read, which changes nothing:

```bash
docker exec -i supabase-db pg_restore --list < ~/backups/yarnit/db-2026-12-28.dump | head
```

To restore, stop `yarn_it-web-1`, load the dump with `pg_restore --clean --if-exists` as the `postgres` user, unpack the files archive into the storage container's `/var/lib/storage`, and start the shop. **This overwrites every order made since the backup.**

### Restore Minecraft

1. Stop the server: `docker stop minecraft`.
2. Rename `~/stacks/minecraft/data` to keep it.
3. Unpack the chosen `world-….tar.gz` into a new `data` folder.
4. Start the server and check the log.

## Suggested next steps

1. Copy `~/backups/yarnit` and the folders marked "None found" to homeserver2 or the USB drive.
2. Try one restore of each kind.
3. Send an ntfy alert when a backup fails, or has not run for a month.
