# Known issues

What is broken or risky, what you would notice, and what to do. State on 28 December 2026. Problems that have been fixed are listed [at the end](#fixed). Security notes are kept privately, not in this repository.

| Urgency | Issue |
|---|---|
| **Soon** | [homeserver crashes programs at random](#homeserver-crashes-programs-at-random) |
| **Soon** | [Several apps have no backup](#several-apps-have-no-backup) |
| Annoying | [Big copies between the servers make films stutter](#big-copies-between-the-servers-make-films-stutter) |
| Annoying | [Monitoring can go quiet without telling you](#monitoring-can-go-quiet-without-telling-you) |
| Annoying | [Home internet drops often](#home-internet-drops-often) |
| Tidy up | [Leftovers](#leftovers) |

## homeserver crashes programs at random

**What you notice.** A graph stops, a container restarts, or an update fails and works on the second try. There were [462 crashes in 45 days](performance.md#crashes-on-homeserver).

**Likely cause.** Faulty memory. Many unrelated programs fail, on two kernel versions, and the drives look healthy. This has not been confirmed.

**Why it matters.** Bad memory can quietly damage files, including photos and databases, and backups made from them.

**What to do.** Restart homeserver, hold Shift, choose Memtest86+ and let it finish at least one full pass. Errors mean the memory needs replacing. If there are two sticks, test each alone.

## Several apps have no backup

**What you would notice.** Nothing, until a drive fails. OpenCloud files, Yarn stash, Home Assistant and most settings would be lost. The shop's orders and customers are backed up only on the same drive as the shop. Its products and photos have an [hourly copy in the cloud](backup-sites.md).

**What to do.** See the [coverage table and next steps](storage.md#what-is-covered).

## Big copies between the servers make films stutter

**What you notice.** Films stutter or do not start while a large file is being copied.

**Cause.** The copy and Jellyfin share one 100 Mb/s link. On 27 December a 24 GB copy used all of it, and reading video from homeserver fell from 9.7 to 3.3 MB/s (measured).

**It can slow down everything on homeserver.** The copy lands on the slow system drive, where nearly every app lives. On 28 December, during a large copy, programs spent most of their time waiting for that drive, and the photo app and the shop did not answer within 10 seconds (measured). They recovered by themselves, slowly.

**What to do.** Copy large files when nobody is watching or shopping. Moving homeserver's system to an SSD, or the film library to a drive of its own, would fix the slowdown. A gigabit switch would only help the films. Do not limit the share's speed with the `tc` tool unless you set a large packet size (`mtu 64kb`): a first try with the default stalled playback completely.

## Monitoring can go quiet without telling you

**What you notice.** Empty graphs. Twice an exporter failed and nobody was told: cAdvisor showed no containers from 13 to 16 November, and node-exporter was down from 7 to 8 December.

**Cause.** Grafana has no alert rules, and everything runs on homeserver. If homeserver dies, no message is sent.

**What to do.** Restart the exporter ([how](setup-and-operation.md#troubleshooting)). A better fix is an alert when a Prometheus target is down, plus a check of homeserver from homeserver2 or an outside service.

## Home internet drops often

**What you notice.** Alerts and most public addresses stop for minutes. Since 28 December the shop and the portfolio have [copies in the cloud](backup-sites.md) that take over. There were 14 outages of about 6 minutes or more between 21 November and 28 December, and many shorter ones.

**Cause.** The line from the provider. During the drops the router answered normally while the internet did not (measured on 21 November).

**What to do.** Report it to the provider. Turning on the phone hotspot moves both servers onto it.

## Leftovers

| Item | Effect | Suggestion |
|---|---|---|
| Old Minecraft backups, `~/mc_server/backups` | The newest are empty 45-byte files. Older ones may be good | Check them before deleting |
| `glance.home` route | Opens an error | Remove it from Nginx Proxy Manager |
| Certificate for the shop in Nginx Proxy Manager | Expired 22 September 2026. Visitors are not affected, as Pangolin has its own valid one | Renew or remove |
| Local `immich_machine_learning` on homeserver | Runs but is not used | Stop it, or add it in Immich as a fallback |
| Paperless | Five containers for 0 documents | Use it or stop it |
| playit, two Cloudflare tunnels, Ollama on homeserver | Run without a known use. Tunnels can expose things | Check what each serves, then turn it off |
| `nvidia-persistenced` on homeserver | Shows as failed | Harmless. Disable it |

## Fixed

| Date | Problem | Fix |
|---|---|---|
| 28 Dec 2026 | A backup job for an old Minecraft server ran every two hours and failed each time | Its line was removed from homeserver's `crontab`. The script and old files were kept |
