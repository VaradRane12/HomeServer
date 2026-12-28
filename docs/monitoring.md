# Monitoring

How the servers are watched, and how they get a message to your phone. What they do about problems is in [automation](automation.md).

- [The dashboard](#the-dashboard)
- [How numbers and logs get there](#how-numbers-and-logs-get-there)
- [Phone notifications](#phone-notifications)
- [Changing things](#changing-things)

## The dashboard

![The Grafana dashboard: status, uptime, processor, memory, disk and temperature for both servers, with graphs of the last hours](images/dashboard.png)

Open `http://192.168.0.107:3010`, then Dashboards, Home Servers, **Home servers**. Filters for server and container are at the top.

| Section | Shows |
|---|---|
| Overview | Up or down, time since boot, CPU, memory, system disk, CPU temperature, container count |
| CPU, memory, network | History graphs, including disk activity and load |
| Drives | Health, temperature, wear, bad sectors, space |
| GPU | Load, memory, temperature and power of the RTX 3050 |
| Containers | One table per server, busiest first, and top-10 graphs |
| Logs | Errors, container logs and system logs, with search |

## How numbers and logs get there

```mermaid
flowchart LR
  subgraph each[On each server]
    NE[node-exporter]
    CA[cAdvisor]
    SM[smartctl-exporter]
    GP[gpu-exporter<br/>homeserver2 only]
    AL[Alloy]
  end
  PR[Prometheus] -->|asks every 15 s| NE & CA & GP
  PR -->|asks every 60 s| SM
  AL -->|pushes logs| LO[Loki]
  PR --> GR[Grafana]
  LO --> GR
  PR --> DS[daily-summary]
  LO --> DS
  DS --> NT[ntfy]
```

An **exporter** is a small program that publishes measurements for Prometheus to collect. Two settings are easy to get wrong:

- **cAdvisor must be 0.54 or newer.** Older versions cannot see containers on Docker 29.
- **On homeserver2, node-exporter does not read the battery itself.** Its battery collector crashes on Sunshine's virtual gamepads. power-guard writes the battery state to a file that node-exporter reads.

## Phone notifications

ntfy sends messages to anyone subscribed to a **topic**. In the ntfy app, add the server address and your login, then subscribe:

| Topic | What arrives |
|---|---|
| `server-daily` | Power, internet and battery alerts, and the 08:00 summary |
| `daily-news` | The 07:30 digest |

Nobody can read or send without a login. The phone login can only read these topics (and `loggifly-*`, which nothing uses now). The Pangolin login page must stay **off** for ntfy, because the phone app cannot get past it.

## Changing things

**Dashboard.** Edit `build_dashboard.py`, not the web page. Changes made in Grafana are lost at the next push.

```bash
cd ~/docker/monitoring && python3 build_dashboard.py && ./push_dashboard.sh
```

**A script on homeserver.** Edit it, then rebuild that container:

```bash
cd ~/docker/monitoring && docker compose up -d --build daily-summary
```

**homeserver2.** The master copy is `~/docker/monitoring/remote` on homeserver. It matched the live files on 28 December. Copy it over, then rebuild:

```bash
cd ~/docker/monitoring && scp -r remote/docker-compose.yml remote/config.alloy remote/power-guard remote/net-failover homeserver2:stacks/monitoring/
```

```bash
ssh homeserver2 'cd ~/stacks/monitoring && docker compose up -d --build'
```

**A new server.** Copy `remote/` to it, change `HOST` in its compose file, and add its address to `prometheus.yml` on homeserver.
