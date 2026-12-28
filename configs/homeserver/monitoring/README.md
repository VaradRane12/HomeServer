# Home server monitoring

Grafana: http://192.168.0.107:3010 → Dashboards → Home Servers → "Home servers".
Grafana and Loki themselves live in ../terrainsense-logs. The admin password is in its .env.

| What | homeserver (this box) | homeserver2 (GPU laptop) |
|---|---|---|
| Prometheus (stores metrics 90 days) | :9090 | – |
| node-exporter (CPU, RAM, disks, temps, network) | :9100 | :9100 |
| cAdvisor (per-container stats) | :8088 | :8088 |
| smartctl-exporter (drive health) | :9633 | :9633 |
| nvidia_gpu_exporter | – | :9835 |
| Alloy (container + journald logs → Loki :3100) | yes | yes |
| power-guard (power-cut alerts, sleep at 30%, shutdown at 8%) | yes | yes |
| daily-summary (08:00 ntfy report) | yes | – |

- homeserver stack: this folder (`docker compose up -d`).
- homeserver2 stack: `~/stacks/monitoring` there. The master copy is `remote/`, deployed with `scp remote/* homeserver2:stacks/monitoring/`.
- Edit the dashboard in `build_dashboard.py`, then run `python3 build_dashboard.py && ./push_dashboard.sh`.
  Edits made in the Grafana UI are overwritten on the next push.
- cAdvisor must be 0.54+. Older versions can't see containers with Docker 29's containerd image store.
- To add a server, copy `remote/` to it, set `HOST:` in its compose file, then add its targets to `prometheus.yml`.

## Power cuts: `power-guard` container (both laptops)
Each laptop watches only its own charger and battery, so it still works when the LAN is down.
- Charger lost: ntfy **Power cut**, then a battery warning at 50%.
- At **30%** it puts the laptop to **sleep** through systemd-logind, so normal sleep hooks such as the NVIDIA one run.
  It sets a wake-up alarm every **15 min**. On each wake: if the charger is back it stays awake and sends **Power back**.
  If not, it goes back to sleep. At **8%** it does a clean shutdown instead of letting the battery die.
- Hibernate isn't possible: swap is smaller than RAM on homeserver, and homeserver2 doesn't support it.
- Settings are `SLEEP_AT`, `SHUTDOWN_AT` and `WAKE_EVERY_MIN` in the compose files.
  Alerts that can't be sent are queued and sent once the network is back.
- Test a 60 s sleep: `docker compose exec power-guard python3 /app/power_guard.py test-sleep 60`
- homeserver had sleep turned off (masked). It needs `sudo systemctl unmask sleep.target suspend.target`.
  GNOME's idle sleep is set to "nothing", so homeserver still won't doze off by itself.

## Daily summary: `daily-summary` container (homeserver)
At 08:00 it posts the last 24 h to the ntfy topic `server-daily`. It covers:
- power cuts and battery-saving sleeps
- clean and sudden restarts, and downtime
- CPU, RAM and temperatures
- drive health
- containers that restarted or stopped
- error logs grouped by container
- SSH logins

It reads homeserver's journal directly and homeserver2's over SSH, using the mounted `~/.ssh/a1key`.
- Preview it without sending: `docker compose exec daily-summary python3 /app/daily_summary.py --dry-run`
- To ignore a noisy error line, add a regex to `NOISE` in `daily-summary/daily_summary.py`, then run `docker compose up -d --build daily-summary`.
- The ntfy token and topic are in `.env` (chmod 600). homeserver2 has its own copy in `~/stacks/monitoring/.env`.
- Deploy changes to homeserver2: `scp -r remote/docker-compose.yml remote/config.alloy remote/power-guard homeserver2:stacks/monitoring/`,
  then run `docker compose up -d --build` there.

## daily-news

Morning tech digest on ntfy topic `daily-news` at 07:30: top 4 Hacker News posts of the last 24 h plus a few
from The Verge, Ars Technica, TechCrunch and Engadget (same story on two sites is shown once). Each story gets a
one-line summary from Ollama (`llama3.2`) on homeserver2; if that's off, the feed's own blurb is used.
Change the feeds/counts in `FEEDS` at the top of `daily-news/daily_news.py`, the time in its Dockerfile.

    docker exec monitoring-daily-news-1 python3 /app/daily_news.py --dry-run   # preview
    docker exec monitoring-daily-news-1 python3 /app/daily_news.py             # send now

## net-failover (both servers)

Backup internet via the "phone-hotspot" hotspot (it has to be turned on by hand).
- Router dead: NetworkManager moves Wi-Fi to the hotspot by itself (home Wi-Fi priority 10, hotspot -10).
- Router up but internet dead: `net-failover` pings 1.1.1.1/8.8.8.8/9.9.9.9 every 30 s; after 3 fails, if the
  hotspot is visible, it lowers the ethernet route (cable stays up for the LAN) and joins the hotspot.
  It keeps testing home internet through the cable and switches back after 6 good checks (~3 min).
- ntfy alerts on switch / switch back / "internet down and hotspot off". Changes are runtime-only; a reboot resets them.

    docker exec monitoring-net-failover-1 python3 /app/net_failover.py status
