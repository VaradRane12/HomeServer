<p align="center">
  <img src="docs/images/banner.svg" alt="Home Server: two laptops, homeserver and homeserver2, linked to a small cloud gateway" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white" alt="Ubuntu 24.04 and 26.04">
  <img src="https://img.shields.io/badge/Docker%20Compose-62%20containers-2496ED?logo=docker&logoColor=white" alt="62 containers in Docker Compose">
  <img src="https://img.shields.io/badge/Grafana-90%20days%20of%20history-F46800?logo=grafana&logoColor=white" alt="Grafana with 90 days of history">
  <img src="https://img.shields.io/badge/Open%20router%20ports-0-2ea043" alt="No open router ports">
  <img src="https://img.shields.io/badge/Spare%20power-laptop%20batteries-8250df" alt="Laptop batteries as spare power">
</p>

<p align="center">
  <a href="#what-runs-here">Services</a> ·
  <a href="#how-it-fits-together">Network</a> ·
  <a href="#hardware">Hardware</a> ·
  <a href="#it-looks-after-itself">Automation</a> ·
  <a href="#monitoring">Monitoring</a> ·
  <a href="#storage-and-backups">Backups</a> ·
  <a href="#documentation">Docs</a>
</p>

This is the setup behind our home: two laptops and one small server in the cloud. They keep our photos, files and notes, play our films, host three public websites and a Minecraft world, and run small AI models on a graphics card. When the power or the internet goes, they deal with it and send a message about it.

This repository has the configuration, the scripts I wrote for it, and guides detailed enough to rebuild it.

## What runs here

### Everyday apps

| | App | What we use it for | Where |
|:-:|---|---|---|
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/immich.svg" width="28" alt=""> | **[Immich](docs/services.md#immich)** | 28,747 photos and 1,541 videos, searchable by what is in them and who is in them | homeserver + GPU |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/jellyfin.svg" width="28" alt=""> | **[Jellyfin](docs/media-server.md)** | Films and shows on the TV, phone or browser | homeserver2 |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/open-cloud.svg" width="28" alt=""> | **[OpenCloud](docs/services.md#opencloud)** | Our own file drive | homeserver |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/obsidian.svg" width="28" alt=""> | **[Obsidian LiveSync](docs/services.md#obsidian-livesync)** | The same notes on every device | homeserver |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/home-assistant.svg" width="28" alt=""> | **[Home Assistant](docs/services.md#home-assistant)** | Phone, weather and system sensors in one place | homeserver |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/paperless-ngx.svg" width="28" alt=""> | **[Paperless-ngx](docs/services.md#paperless-ngx)** | Scanned documents. Set up, still waiting for its first one | homeserver |
| 🧶 | **[Yarn stash](docs/services.md#yarn-stash)** | Crochet yarn and projects. Photograph a label and it fills in the details | homeserver + GPU |

### Public sites and games

| | App | What it is | Where |
|:-:|---|---|---|
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/supabase.svg" width="28" alt=""> | **[Crochet shop](docs/services.md#crochet-shop)** | Next.js shop with a self-hosted Supabase database and an AI price helper | homeserver + GPU |
| 🏎️ | **[Slipstream](docs/services.md#slipstream)** | Formula 1 data explorer | homeserver |
| 🎨 | **[Portfolio](docs/services.md#portfolio)** | Photos and crochet work | homeserver |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/minecraft.svg" width="28" alt=""> | **[Minecraft](docs/minecraft.md)** | A 147-mod world for friends, run from a Discord panel. Resting since 24 December | homeserver2 |

### Under the hood

| | App | Job | Where |
|:-:|---|---|---|
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/pangolin.svg" width="28" alt=""> | **[Pangolin](docs/gateway.md)** | Public addresses without opening a port at home | gateway |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/authentik.svg" width="28" alt=""> | **[Authentik](docs/gateway.md#signing-in)** | Accounts and sign-in for protected pages | gateway |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/nginx-proxy-manager.svg" width="28" alt=""> | **[Nginx Proxy Manager](docs/network.md#names-and-routes)** | Sends each address to the right app | homeserver |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/adguard-home.svg" width="28" alt=""> | **[AdGuard Home](docs/network.md#names-and-routes)** | Blocks ads and gives apps short names like `portainer.home` | homeserver |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/tailscale.svg" width="28" alt=""> | **[Tailscale](docs/network.md#three-ways-in)** | A private way in for our own devices | both |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/ollama.svg" width="28" alt=""> | **[Ollama](docs/services.md#ollama)** | Small language and vision models | homeserver2 |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/grafana.svg" width="28" alt=""> | **[Grafana, Prometheus, Loki](docs/monitoring.md)** | Graphs and logs for everything above | homeserver |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/ntfy.svg" width="28" alt=""> | **[ntfy](docs/monitoring.md#phone-notifications)** | Messages to my phone | homeserver |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/portainer.svg" width="28" alt=""> | **[Portainer](docs/services.md#network-and-management)** | Web page for managing containers | homeserver |

The **[service catalogue](docs/services.md)** has every container, port, version and folder.

## How it fits together

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/network-dark.svg">
  <img src="docs/images/network-light.svg" alt="Network map: visitors reach homeserver through the cloud gateway and a tunnel, our own devices connect with Tailscale, and homeserver and homeserver2 share the home network" width="100%">
</picture>

The two laptops split the work by what they are good at. **homeserver** is slow but has 3 TB of drives, so it stores things and runs the light apps. **homeserver2** has the graphics card, so homeserver sends it photos to analyse, labels to read and news to summarise.

There are three ways in:

- **At home**, go straight to the app by its address or its short name.
- **Away, on our own devices**, Tailscale makes it feel like being at home.
- **For everyone else**, the address leads to the gateway in the cloud. homeserver holds a tunnel open to it from the inside, so the router has no open ports and our home address stays private. If home is offline, the gateway shows [its own copies](docs/backup-sites.md) of the shop and the portfolio.

More in the [network guide](docs/network.md) and the [gateway guide](docs/gateway.md).

## Hardware

| | homeserver | homeserver2 | gateway |
|---|---|---|---|
| **Machine** | Lenovo ideapad 320 | ASUS TUF Gaming F15 | Oracle Cloud server |
| **Processor** | i3-6006U, 2 cores | i5-12500H, 12 cores | 2 Arm cores |
| **Memory** | 12 GB | 16 GB | 12 GB |
| **Graphics** | none in use | RTX 3050, 4 GB | none |
| **Storage** | 2 TB and 1 TB hard drives | 512 GB SSD | 45 GB |
| **System** | Ubuntu 24.04 | Ubuntu 26.04 | Ubuntu 24.04 |
| **Containers** | 45 | 19 | 10 |

Laptops make good home servers: they are small, and they come with a screen for emergencies and a built-in battery. [Full specifications and drive health](docs/hardware.md).

## It looks after itself

The apps are other people's excellent work. This is the part I had to build, and the code is all here.

| | Helper | What it does |
|:-:|---|---|
| 🔋 | **[power-guard](docs/automation.md#power-guard)** | Notices a power cut within 20 seconds and tells me. At 30% battery it puts the laptop to sleep, waking every 15 minutes to see if the power is back |
| 📶 | **[net-failover](docs/automation.md#net-failover)** | When the internet dies but the router looks fine, moves the servers to a phone hotspot, then back again later |
| ☀️ | **[daily summary](docs/automation.md#daily-summary)** | One message at 08:00: overnight power cuts, restarts, errors, temperatures and drive health |
| 📰 | **[daily news](docs/automation.md#daily-news)** | Ten or so tech stories at 07:30, each cut to one sentence by a model running at home |
| 🎮 | **[Discord panel](docs/minecraft.md#control-it-from-discord)** | Buttons for friends to see, start and stop the Minecraft server |
| 📊 | **[dashboard builder](configs/homeserver/monitoring/build_dashboard.py)** | Writes the whole Grafana dashboard from one Python file |
| 🛟 | **[backup sites](docs/backup-sites.md)** | Keeps copies of the shop and the portfolio in the cloud, and switches visitors to them when home is offline |
| 💾 | **[photo backup](docs/storage.md#back-up-the-photos)** | Copies every photo and the database to a drive that lives in another place |

### A day on the servers

| Time | What happens |
|---|---|
| All day | Measurements every 15 seconds. Pets tagged in new photos every hour. Minecraft saved every hour while someone plays. The shop and the portfolio copied to the cloud every hour |
| 02:00 | Immich saves a copy of its database |
| 03:30 | The shop's database and pictures are backed up |
| 07:30 | News arrives on my phone |
| 08:00 | The overnight report arrives |

## Monitoring

![The Grafana dashboard: status, uptime, processor, memory, disk and temperature for both servers, with graphs of the last hours](docs/images/dashboard.png)

Prometheus collects numbers from both laptops, Loki collects their logs, and Grafana shows them in one place. Both keep 90 days. Alerts go to my phone through a self-hosted ntfy. [More about the monitoring](docs/monitoring.md).

**How it has been doing**, up to 28 December 2026:

| | |
|---|---|
| Home reachable from outside | 97.24% over 90 days, counting power, internet and server trouble together |
| Power cuts handled | About 20 since 11 November, the longest 12 minutes |
| Average processor use | homeserver 23%, homeserver2 1% |
| Longest run without a restart | homeserver 45 days, gateway 135 days |

![CPU use over 14 days: homeserver rests at 15 to 25 percent with a peak every night, and homeserver2 stays near zero](docs/images/cpu-14-days.svg)

[All the measurements](docs/performance.md), including what I have not tested.

## Storage and backups

| What | Lives on | Backed up |
|---|---|---|
| Photos, 173 GB | homeserver, 1 TB drive | ✅ By hand to a USB drive kept elsewhere |
| Shop orders and customers | homeserver, 2 TB drive | ⚠️ Every night, but to the same drive |
| Shop products and photos, portfolio | homeserver, 2 TB drive | ✅ Every hour, to the cloud |
| Minecraft world | homeserver2 | ⚠️ Every hour while played, to the same drive |
| Films | homeserver, 2 TB drive | ➖ No, on purpose |
| Files, notes, yarn, settings | homeserver, 2 TB drive | ❌ Not yet |

The gaps are real, and closing them is the first thing on the list below. [Storage and backup guide](docs/storage.md).

## Things I learned

- **Alert once per problem.** The first version sent a message for every blip in the internet. Now an outage has to last about five minutes, and only one server reports it.
- **Watch the watchers.** The monitoring program cAdvisor was using nearly half a processor core. Turning off statistics nobody looked at brought it to 1.5%.
- **`nofail` in `/etc/fstab`.** Without it, one damaged data drive stops the whole server from starting.
- **Shingled hard drives hate long writes.** homeserver's system drive can stall for minutes. An SSD would help more than a faster processor.
- **Kubernetes was not the answer.** Each app is tied to one machine by a drive or a graphics card, so there was nothing for it to move.
- **Small models are enough.** A 2 GB vision model reads a yarn label in about 4 seconds on a 4 GB laptop card.

The longer version, with dates, is in the [build log](docs/history.md).

## What is next

- [ ] Nightly backups of the shop, files and settings to the other server
- [ ] Test homeserver's memory, the likely cause of its [random crashes](docs/known-issues.md#homeserver-crashes-programs-at-random)
- [ ] Move homeserver's system to an SSD
- [ ] Try restoring every backup at least once
- [ ] Have homeserver2 raise the alarm when homeserver goes down
- [ ] Gigabit between the two laptops
- [ ] A small battery for the router

## Documentation

| Guide | What is in it |
|---|---|
| 📦 [Service catalogue](docs/services.md) | Every app: what it does, port, folder, version |
| 🌐 [Network](docs/network.md) | Addresses, names, routes, ways in, what depends on what |
| 🛡️ [Gateway](docs/gateway.md) | Pangolin, Traefik and Authentik in the cloud |
| 🛟 [Backup sites](docs/backup-sites.md) | How the shop and portfolio stay up when home is down |
| 💾 [Storage and backups](docs/storage.md) | Drives, folders, backing up and restoring |
| 🤖 [Automation](docs/automation.md) | Power cuts, internet failover, daily messages |
| 📊 [Monitoring](docs/monitoring.md) | Dashboard, logs, alerts |
| 🎬 [Jellyfin](docs/media-server.md) | Watching, and fixing playback |
| ⛏️ [Minecraft](docs/minecraft.md) | Joining, running and updating the server |
| 🖥️ [Hardware](docs/hardware.md) | Specifications, drive health, useful upgrades |
| 🔧 [Setup and operation](docs/setup-and-operation.md) | Rebuilding, adding an app, updating, troubleshooting |
| 📈 [Performance](docs/performance.md) | Load, uptime, speed, AI tests |
| 🐛 [Known issues](docs/known-issues.md) | What is broken and what to do |
| 📅 [Build log](docs/history.md) | What was built when, and why |

```text
configs/    compose files and scripts, sorted by server, with secrets taken out
docs/       the guides above
scripts/    check.py tests this repository, make_images.py draws the pictures
```

**Want to borrow something?** Start with [configs](configs/README.md), which lists the placeholders and secrets each stack needs. These are cleaned copies, not the live files, and a few private parts are left out.

## Thanks

To the people behind Immich, Jellyfin, OpenCloud, Home Assistant, Paperless-ngx, Obsidian LiveSync, Supabase, Pangolin, Authentik, Traefik, Nginx Proxy Manager, AdGuard Home, Tailscale, Grafana, Prometheus, Loki, ntfy, Portainer, Ollama, Sunshine and the itzg Minecraft images. App icons come from [Dashboard Icons](https://github.com/homarr-labs/dashboard-icons).
