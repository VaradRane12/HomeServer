# Automation

What the servers do without being asked. Most of these are small Python programs written for this setup, each in its own container.

- [power-guard](#power-guard)
- [net-failover](#net-failover)
- [Daily summary](#daily-summary)
- [Daily news](#daily-news)
- [Pet tagging](#pet-tagging)
- [Label reading](#label-reading)
- [All the settings](#all-the-settings)
- [Where the code is](#where-the-code-is)

## power-guard

Runs on both laptops. Each watches only its own charger and battery, so it works even when the network is down.

```mermaid
stateDiagram-v2
  [*] --> Mains
  Mains --> Battery: charger lost, alert
  Battery --> Mains: power back, alert
  Battery --> Asleep: 30% or less, alert
  Asleep --> Check: alarm after 15 min
  Check --> Mains: charger is back
  Check --> Asleep: still no power
  Check --> Off: 8% or less, alert
```

- A second alert comes at 50%.
- Alerts that cannot be sent are kept and sent once the network returns.
- Sleep and shutdown go through the normal system service, so the graphics driver is put to sleep properly.
- After a shutdown at 8%, someone must press the power button.

**What is proven:** a manual sleep test on 11 November, and [about 20 short power cuts](performance.md#power-and-internet-events), nearly all reported by both laptops. No real cut has reached 30%, so the sleep and wake cycle has not been seen in a real outage.

Test a 60-second sleep. **This takes the server offline for about a minute:**

```bash
cd ~/docker/monitoring && docker compose exec power-guard python3 /app/power_guard.py test-sleep 60
```

## net-failover

There are two kinds of outage:

| What failed | What handles it |
|---|---|
| The router is off | Ubuntu joins the phone hotspot by itself |
| The router is on but the internet is dead | `net-failover` moves the laptop to the hotspot |

The hotspot must be turned on by hand. While on it, the cable stays connected so the servers still reach each other, and home internet is tested through the cable. After about 3 good minutes the server moves back. A restart also puts everything back to normal.

Only homeserver sends "internet down" and "internet back", because both servers share a router. Short drops send nothing.

See what it sees now, without changing anything:

```bash
docker exec monitoring-net-failover-1 python3 /app/net_failover.py status
```

**How long it takes.** A failed check lasts up to 9 seconds, and there are 30 seconds between checks (calculated from the code, not timed in a real outage):

| Event | Checks needed | Time from the first failed check (calculated) |
|---|---|---|
| Move to the hotspot | 3 | 3 × 9 + 2 × 30 = 87 s |
| "Internet down" alert | 10 | 10 × 9 + 9 × 30 = 360 s, or 6 min |
| Move back home | 6 good checks | About 6 × 30 = 180 s, since good pings are quick |

## Daily summary

One message at 08:00 about the last 24 hours: power cuts, sleeps, restarts and whether they were clean, CPU, memory, temperature, graphics card, drives, containers that restarted or stopped, grouped errors, and SSH logins. It reads homeserver2's restart history over SSH.

It flags a CPU at 85 °C or more, a disk 85% full or more, a failing drive, and growing bad sectors.

To hide a harmless error, add a pattern to `NOISE` at the top of `daily_summary.py` and rebuild.

## Daily news

At 07:30 it takes the last 24 hours from five feeds: up to 4 stories from Hacker News, 2 each from The Verge, Ars Technica and TechCrunch, and 1 from Engadget. Stories covered twice appear once. `llama3.2` on homeserver2 writes one sentence for each. If it is off, the site's own summary is used.

Preview it:

```bash
docker exec monitoring-daily-news-1 python3 /app/daily_news.py --dry-run
```

## Pet tagging

Immich recognises people, but not pets. Every hour, a separate container per person looks for pets in new photos and adds a tag in Immich. It only tags when it is at least 80% sure. How often it is right has not been measured.

## Label reading

When a photo is added to the [Yarn stash](services.md#yarn-stash), a vision model on homeserver2 reads the label: brand, weight, fibre, length and dye lot. If it says the label cannot be read, the app keeps nothing, so it does not fill in guesses.

## All the settings

These values were read from the running configuration.

| Rule | Value | Set in |
|---|---|---|
| Sleep on battery | At 30% or below | `SLEEP_AT` |
| Shut down on battery | At 8% or below | `SHUTDOWN_AT` |
| Wake to check for power | Every 15 min | `WAKE_EVERY_MIN` |
| Charger check | Every 20 s | `CHECK_EVERY` in `power_guard.py` |
| Internet check | Every 30 s, three addresses | `CHECK_EVERY`, `TARGETS` in `net_failover.py` |
| Move to the hotspot | After 3 failed checks, if it is visible | `FAIL_COUNT` |
| Move back home | After 6 good checks | `BACK_COUNT` |
| "Internet down" alert | After 10 failed checks, from homeserver only | `ALERT_COUNT`, `OUTAGE_ALERTS` |
| Metrics kept | 90 days, collected every 15 s (drives every 60 s) | `monitoring/docker-compose.yml`, `prometheus.yml` |
| Logs kept | 90 days (2160 h) | `loki.yaml` |
| Morning messages | News 07:30, summary 08:00 | The two Dockerfiles |
| Shop backup | 03:30 daily, 14 days | crontab, `backup-db.sh` |
| Copies for the [backup sites](backup-sites.md) | Portfolio at :20, shop at :40, every hour | crontab |
| Minecraft backup | Hourly while someone is online, 7 days | Minecraft compose file |
| Photo AI models leave the graphics card | After 300 s idle. The text search model always stays | Immich ML compose file |
| Pet tagging | Every 3600 s, confidence 0.8 | Pet tagger compose file |

## Where the code is

Paths are inside [`configs/`](../configs/README.md). These are the parts written for this project. Everything else is an off-the-shelf app with a compose file.

| File | What it does |
|---|---|
| [`homeserver/monitoring/power-guard/power_guard.py`](../configs/homeserver/monitoring/power-guard/power_guard.py) | Power cuts: alert, sleep, wake, shut down |
| [`homeserver/monitoring/net-failover/net_failover.py`](../configs/homeserver/monitoring/net-failover/net_failover.py) | Internet outages: switch to the hotspot and back |
| [`homeserver/monitoring/daily-summary/daily_summary.py`](../configs/homeserver/monitoring/daily-summary/daily_summary.py) | The 08:00 report |
| [`homeserver/monitoring/daily-news/daily_news.py`](../configs/homeserver/monitoring/daily-news/daily_news.py) | The 07:30 news digest |
| [`homeserver/monitoring/build_dashboard.py`](../configs/homeserver/monitoring/build_dashboard.py) | Generates the Grafana dashboard |
| [`homeserver/immich-backup/backup.sh`](../configs/homeserver/immich-backup/backup.sh) | Copies photos to the USB drive |
| [`homeserver/yarn_it/backup-db.sh`](../configs/homeserver/yarn_it/backup-db.sh) | Nightly shop backup |
| [`homeserver/portfolio/backup.sh`](../configs/homeserver/portfolio/backup.sh) | Hourly copy of the portfolio to the cloud |
| [`homeserver/yarnit-backup/`](../configs/homeserver/yarnit-backup/backup.sh) | Hourly copy of the shop, and the rules for taking over |
| [`homeserver/host/`](../configs/homeserver/host/fix-photo-drive.sh) | One-off repair and Wi-Fi setup scripts |
| [`homeserver2/media/library-retry.sh`](../configs/homeserver2/media/library-retry.sh) | Restarts Jellyfin when homeserver comes back |
| [`homeserver2/minecraft/discord-bot/bot.py`](../configs/homeserver2/minecraft/discord-bot/bot.py) | The Discord control panel |

The shop, Slipstream, Yarn stash and the portfolio have their own source folders. Only their compose files, and the portfolio's web server settings, are copied here.
