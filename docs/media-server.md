# Media server

How to watch the family's film library with Jellyfin, a home version of a streaming app. It can be reached at home and over Tailscale only, on purpose.

- [Using it](#using-it)
- [How it works](#how-it-works)
- [Where films are stored](#where-films-are-stored)
- [Helper scripts](#helper-scripts)
- [Troubleshooting](#troubleshooting)

## Using it

1. Open Jellyfin at `http://192.168.0.102:8096`, or type that address into the Jellyfin app on a TV or phone.
2. Sign in and pick something.
3. To watch together, use SyncPlay, the icon showing a group of people at the top right.

## How it works

```mermaid
flowchart LR
  L[(Film library<br/>on homeserver)] -->|home network| J[Jellyfin<br/>on homeserver2]
  J --> G[Graphics card converts<br/>if needed]
  G --> D[TV, phone or browser]
  J -->|plays as it is| D
```

If your device cannot play a file's format, the graphics card converts it while you watch.

**Throttling must stay on** in Jellyfin's playback settings. Without it, one viewer loads a whole film at full speed and the next waits about 20 seconds to start.

## Where films are stored

The `media-share` container on homeserver shares `~/media-library` using SMB, the file-sharing system Windows uses, on port 1445. It is separate from homeserver's normal Samba. homeserver2 mounts it as a Docker volume, and Jellyfin can only read it.

If homeserver is off, films do not play. Docker does not retry a container whose network folder was missing at start, so `library-retry.sh` runs every minute and starts Jellyfin if it failed for that reason. If you stopped it yourself, it is left alone.

Logins are in `~/stacks/media/.env` on homeserver2, not in this repository.

## Helper scripts

These are in `~/stacks/media` on homeserver2.

| Script | Use |
|---|---|
| `watching.py` | Shows who is watching. **Run it before restarting Jellyfin** |
| `library-retry.sh` | Starts Jellyfin again when homeserver comes back. Runs by itself |

## Troubleshooting

| You see | Likely cause | Do this |
|---|---|---|
| Films stutter or load slowly | A large file is being copied between the servers | Wait for it to finish. See [the slow link](known-issues.md#big-copies-between-the-servers-make-films-stutter) |
| Library empty or playback error everywhere | homeserver or `media-share` is off | Check `docker ps` on homeserver. Jellyfin recovers within about a minute |
