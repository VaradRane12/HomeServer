# Build log

What was done and when. Entries before November 2026 are worked out from file dates, so they show roughly when something was set up, not why. Later entries come from session notes and logs.

- [Timeline](#timeline)
- [Problems and how they were solved](#problems-and-how-they-were-solved)
- [Ideas and what became of them](#ideas-and-what-became-of-them)
- [Why it is built this way](#why-it-is-built-this-way)

## Timeline

| Date | What happened |
|---|---|
| Oct 2025 | Ubuntu installed on homeserver. First file sharing and an uptime monitor |
| Nov 2025 to Jan 2026 | Several modded Minecraft servers on homeserver, with a first Discord bot. n8n tried in December |
| 31 Jan 2026 | Home Assistant started |
| Feb to Mar | Cloudflare tunnels and other projects' files |
| 20 to 24 Jun | Nginx Proxy Manager and the Pangolin tunnel. The gateway moved to the present rented server on 24 Jun, keeping its earlier settings |
| Late Jun | ESPHome, AdGuard Home, OpenCloud with Collabora |
| Early Jul | ntfy, LoggiFly, Paperless |
| 7 Jul | Authentik added to the gateway for signing in |
| 24 Jul | First saved copy of the Immich database |
| Aug | CVAT for labelling images. The photo drive's file system records its first error on 29 Aug |
| 13 Oct | Slipstream |
| 6 Nov | Grafana and Loki, for the TerrainSense project |
| **8 Nov** | Pet tagging added to Immich for two users. Decision to move the second laptop off Windows |
| **10 Nov** | Windows laptop backed up to homeserver: the CVAT database, code and settings, and part of the videos |
| **11 Nov** | Laptop wiped, now homeserver2 on Ubuntu 26.04. Immich ML and Ollama moved to it. Remote desktop working. New vision model chosen. Dashboard, power-guard, daily summary and daily news built |
| **13 Nov** | Photo drive repaired. homeserver restarted. Wi-Fi backup order and net-failover added |
| 16 Nov | Glance removed. Kubernetes considered and rejected |
| 21 Nov | Outage alerts reduced to one per outage, from homeserver only |
| **27 Nov to 1 Dec** | Minecraft on homeserver2: pack 1.2.2, then 1.0.5, then 1.2.4. Hourly backups and Discord panel |
| 1 Dec | Stuck crash reporter turned off: homeserver's CPU use fell from about 32% to 13%. cAdvisor slimmed down |
| 4 to 8 Dec | A graphics driver update broke remote desktop until a restart. node-exporter crashed on 7 Dec, fixed on 8 Dec |
| **17 Dec** | Yarn stash built |
| **23 Dec** | Shop database moved from Supabase's cloud to homeserver. Nightly backup added |
| 24 Dec | Minecraft server stopped |
| **26 Dec** | Media server built on homeserver2. Library moved to homeserver the same day |
| **27 Dec** | Full photo backup to a USB drive. Film stutter traced to large copies |
| 28 Dec | These guides written and published. Old addresses, logins and backup jobs tidied up |
| **28 Dec** | Portfolio put online. [Backup sites](backup-sites.md) for it and the shop added in the cloud |

## Problems and how they were solved

| Problem | Cause | Fix |
|---|---|---|
| Photo drive did not mount at start in August and September | File system damage. Automatic repair gave up | Manual repair on 13 November. Two stray image files were saved in `lost+found` |
| homeserver once would not start at all | The drive's mount entry lacked `nofail` | Added on 15 April |
| Remote desktop could not see the screen | GNOME uses Wayland | Changed to Xfce on X11 |
| Black remote desktop after sleep | The lock screen came to the front | Screen locker turned off |
| Estimator failed on phone photos | Large photos were too much for the new model | Photos shrunk to 1024 pixels first |
| First photo search was slow | The model had to load each time | Search model kept loaded |
| Immich ML used too much graphics memory | All models kept loaded | Only the search model stays. The rest leave after 5 minutes |
| homeserver2 missing from the router's list | Its cable connection never asked for an address | Changed to automatic (DHCP) |
| ntfy app stopped working | Pangolin's login page was put in front | Turned off for ntfy |
| Players could not join Minecraft | Pack versions differed | Everyone moved to 1.2.4 with Fjord Launcher |
| Second viewer waited 20 s | Jellyfin loaded whole episodes at full speed | Throttling turned on |

## Ideas and what became of them

| Planned or suggested | Outcome |
|---|---|
| One Portainer managing both servers | Not done. It manages homeserver only |
| CVAT on homeserver2 | Not done. Files and a database copy are kept |
| Move most apps to homeserver2, leaving homeserver for storage | Discussed on 16 November, not done |
| Memory test on homeserver | Advised three times. No result recorded |
| Server widget on the phone through Home Assistant | Discussed, not done |
| Battery backup for the router | Not done |
| Jellyfin open to the internet | Left private on purpose |
| Nightly photo backup at 04:00 | Set up, then changed to by hand, since the drive is kept elsewhere |
| Media library with one shared copy of each file | Used for a few hours, until the library moved to homeserver |

## Why it is built this way

| Decision | Why |
|---|---|
| Ubuntu and Docker, not Proxmox | Everything already ran in Docker. Passing a laptop graphics card to a virtual machine is unreliable |
| No Kubernetes | Apps are tied to one machine by a drive or a graphics card, so there is nothing to move around. It would also cost homeserver 1 to 2 GB of memory (estimated) |
| Xfce on X11, not GNOME | The remote desktop software could not capture GNOME's screen |
| Jellyfin on homeserver2, films on homeserver | The graphics card is on one and 1.2 TB of free space on the other. The price is that every film is read over the network |
| Sleep, not hibernate | homeserver's swap space is smaller than its memory, and homeserver2 does not support hibernation |
| cAdvisor with most statistics off | It was using about 45% of a CPU core on homeserver. It now averages 1.5% (measured) |
