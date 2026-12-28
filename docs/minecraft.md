# Minecraft server

A modded server for friends: **Integrated Boogaloo 1.2.4**, on Minecraft 1.21.1 with NeoForge 21.1.267. It runs on homeserver2 and is reachable at home and over Tailscale only.

**It was stopped on 24 December 2026 and is still stopped.** Press Start on the Discord panel to bring it back.

## Join

1. Install **Fjord Launcher**. TLauncher only offers an older version of the pack.
2. Download the 1.2.4 **main file** (not the Server Pack) from the pack's CurseForge page.
3. In Fjord choose Add Instance, Import, and pick the zip.
4. In the instance settings choose **Java 21** and set maximum memory to 6144 MB. Less memory causes short freezes every few seconds.
5. Connect to `192.168.0.102` at home, or `HS2_TAILSCALE_IP` over Tailscale.

Everyone needs exactly version 1.2.4. "Channel missing" means the versions differ.

## Control it from Discord

Type `!panel` for a card that updates every minute, or `!status` for a one-time card.

| Button | Who may press it |
|---|---|
| Start, Stop, Restart | People with Manage Server, or the role **MC Admin** |
| Backup now, Refresh | Anyone |

Stop and Restart warn players 10 seconds ahead.

## Control it by command

```bash
ssh homeserver2 docker start minecraft
```

```bash
ssh homeserver2 docker exec minecraft rcon-cli list
```

`rcon-cli` sends one server command. Replace `list` with, for example, `op NAME`.

## Settings

| Setting | Value | Why |
|---|---|---|
| Memory | 6 GB for the game | It uses 7.5 to 8 GB in total (measured in December) |
| View distance, simulation distance | 12, 8 | How far you see, and how far things keep running |
| Players | 10 at most | |
| Flying | Allowed | The pack has jetpacks and flying suits |
| Account check (`ONLINE_MODE`) | Off | Lets players without a registered account join |

**Keep this server on the home network and Tailscale only.** It is not set up to face the public internet.

## Backups

While someone is online, the world is saved every hour to `~/stacks/minecraft/backups`. When the server empties, one last backup is made. Files older than 7 days are removed only while this job is active, so with the server stopped the old ones stay: 24 entries taking 27 GB, the newest from 9 December. All of them are on the same drive as the world.

Restoring has never been tested. The steps are in [backups](storage.md#restore-minecraft).

## Update the pack

1. Put the new **server pack** zip in `~/stacks/minecraft/modpacks`.
2. In the compose file change `GENERIC_PACK`, and set `NEOFORGE_VERSION` to the value in the pack's `variables.txt`.
3. To start a new world, move `data` aside first.
4. Run `docker compose up -d` and watch `docker logs -f minecraft`.
5. Tell every player to update too.

Worlds from the first two versions are kept in `data-1.0.5-backup` and `data-1.2.2-backup`.

## If it lags

| Sign | Cause seen here | Fix |
|---|---|---|
| Freeze every couple of seconds | The player's own game is short of memory | Give it 6 GB or more |
| Rubber-banding while exploring | New land being generated | Pre-generate it with the Chunky mod |
| Everyone lags | homeserver2 ran out of memory and used its drive instead | Restart `immich_machine_learning`, close Firefox on the desktop |

Warnings at start about gun "parent chain" errors are harmless.
