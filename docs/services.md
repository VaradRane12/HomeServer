# Service catalogue

Every container on both servers, as found running on 28 December 2026. Open an app at `http://<server address>:<port>`: homeserver is `192.168.0.107`, homeserver2 is `192.168.0.102`.

- [Everyday apps](#everyday-apps)
- [Public sites](#public-sites)
- [Network and management](#network-and-management)
- [Monitoring containers](#monitoring-containers)
- [On homeserver2](#on-homeserver2)
- [Programs outside Docker](#programs-outside-docker)
- [Stopped or left over](#stopped-or-left-over)

## Everyday apps

### Immich

<img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/immich.svg" width="40" align="right" alt="">

**Port** 2283 · **Folder** `~/immich-app` · **Version** 3.4.0

Backs up phone photos, and lets you browse and search them by content or person.

| Container | What it does |
|---|---|
| `immich_server` | The app and its background jobs |
| `immich_postgres` | Database, including the numbers used for search |
| `immich_redis` | Job queue |
| `immich_machine_learning` | Local copy of the photo AI. **Not used:** Immich is set to use only homeserver2 |
| `immich-pet-tagger-user1`, `-user2` | Look for pets in new photos every hour and tag them, one container per person. Ports 2287 and 2288, Tailscale only |

It held 28,747 photos and 1,541 videos for two users, 173 GB of originals (measured). Search uses the model `ViT-B-16-SigLIP2__webli`, which turns both photos and typed words into numbers that can be compared.

### Paperless-ngx

<img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/paperless-ngx.svg" width="40" align="right" alt="">

**Port** 8002 · **Folder** `~/docker/paperless`

Reads scanned documents and makes them searchable. Extra text recognition is installed for Marathi and Hindi. **It holds 0 documents,** so its five containers currently do nothing. Drop files in `consume/` to import them; subfolder names become tags.

| Container | What it does |
|---|---|
| `paperless-webserver-1` | The app |
| `paperless-db-1`, `paperless-broker-1` | Database and job queue |
| `paperless-gotenberg-1`, `paperless-tika-1` | Convert and read Office files and emails |

### OpenCloud

<img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/open-cloud.svg" width="40" align="right" alt="">

**Port** 9200, Collabora 9980 · **Folder** `~/docker/opencloud` · **Version** 7.2.0

A private file drive with document editing in the browser. It is a copy of the official project with settings in `.env`. Files are in `~/opencloud-data`.

| Container | What it does |
|---|---|
| `opencloud-opencloud-1` | Files and accounts |
| `opencloud-collabora-1` | Edits documents. Runs, but not in use at present |
| `opencloud-tika-1` | Reads file contents for search |

### Home Assistant

<img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/home-assistant.svg" width="40" align="right" alt="">

**Port** 8123 · **Folder** `~/homeassistant` · **Version** 2026.1.3

Started by hand with `docker run`, not from a compose file. It has 328 entities (sensors, switches and similar) and **no automations**. Connected: phone app, ping, system monitor, weather, Bluetooth. A Tailscale device named `homeassistant` was also online; it is separate from this container and was not inspected.

### Obsidian LiveSync

<img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/obsidian.svg" width="40" align="right" alt="">

**Port** 5984 · **Folder** Portainer stack, data in `/opt/couchdb_data`

A CouchDB database that keeps Obsidian notes the same on every device. Created as a stack inside Portainer, so its compose file is there.

### Yarn stash

**Port** 8096 · **Folder** `~/docker/yarn-stash`

Keeps track of crochet yarn and projects: photos, an album, a printable catalogue. Built for this home on 17 December 2026.

- One small Node.js program (156 lines) and one page (667 lines), with no added libraries. Data is one SQLite file plus a photo folder.
- When you add a photo, `qwen3-vl:2b-instruct` on homeserver2 reads the label. The program keeps brand, weight, fibre, length and dye lot only if the model says a label is readable, so it does not invent them.

## Public sites

### Crochet shop

<img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/supabase.svg" width="40" align="right" alt="">

**Port** 3000 · **Folder** `~/yarn_it`, database in `~/supabase`

A public shop with products, checkout and an admin page, built with Next.js. It has its own Git repository. When home is offline, a [browse-only copy in the cloud](backup-sites.md) takes over.

| Container | What it does |
|---|---|
| `yarn_it-web-1` | The website |
| `yarn_it-estimator-1` | Suggests a price from a photo, port 8001. See [how it works out a price](#how-the-shop-suggests-a-price) |
| `supabase-db` | The shop's PostgreSQL 17 database |
| `supabase-rest`, `supabase-storage`, `supabase-imgproxy` | Data access, uploaded files, image resizing |
| `supabase-envoy` | Gateway to the others. It listens only on Docker's internal address, `172.17.0.1:8100` |

Supabase moved from its cloud service to homeserver on 23 December 2026. Only five of its services run. Its dashboard, sign-in and live-update services are not started.

### How the shop suggests a price

The helper adds up yarn, extras and hours of work, multiplies by a markup, and nudges the result towards what similar items sell for online. With the default settings in the code, 100 g of DK yarn, 3 to 5 hours of work and similar items at ₹600 to ₹1,000 give **₹1,230 to ₹1,698**. The real shop uses its own settings, changed on its admin page. Hours are guessed by an AI model or taken from web pages, so treat the price as a starting point.

### Slipstream

**Port** 8095 · **Folder** `~/slipstream`

A public Formula 1 data explorer built with React. The container only serves finished files.

### Portfolio

**Port** 8097 · **Folder** `~/portfolio`

A public site with photos and crochet work, online since 28 December 2026.

| Container | What it does |
|---|---|
| `portfolio` | nginx, serving finished pages |
| `portfolio-instagram` | Will copy new Instagram posts to the site every hour, leaving out any with `#nosite` in the caption. **Not working yet: it has no access tokens** |

To turn it on, run `~/portfolio/instagram/token.sh photos` and then the same with `yarn`, and paste each token. Tokens last 60 days. The container is written to renew them after a week, as long as it keeps running.

## Network and management

| Container | Port | What it does |
|---|---|---|
| `nginx_proxy_manager` | 80, 443, admin 81 | Sends each web address to the right app and keeps certificates |
| `goaccess` | 7880 | Statistics from the proxy's logs. Its clock is set to Denver time, so the hours shown are wrong for India |
| `newt` | none | The tunnel to Pangolin, version 1.13.0 |
| `adguardhome` | DNS 53, web 3002 | Blocks ads by refusing to look up known ad addresses. Uses Quad9 over an encrypted connection |
| `portainer` | 9443, 8000 | Web page for managing homeserver's containers |

## Monitoring containers

| Container | Port | What it does |
|---|---|---|
| `terrainsense-logs-grafana-1` | 3010 | Dashboards |
| `terrainsense-logs-loki-1` | 3100 | Stores logs |
| `monitoring-prometheus-1` | 9090 | Stores measurements |
| `monitoring-node-exporter-1` | 9100 | CPU, memory, disk, temperature, network |
| `monitoring-cadvisor-1` | 8088 | Use per container |
| `monitoring-smartctl-exporter-1` | 9633 | Drive health |
| `monitoring-alloy-1` | none | Sends logs to Loki |
| `monitoring-power-guard-1` | none | Handles power cuts |
| `monitoring-net-failover-1` | none | Handles internet outages |
| `monitoring-daily-summary-1` | none | 08:00 report |
| `monitoring-daily-news-1` | none | 07:30 news |
| `ntfy` | 2211 | Phone notifications |

Grafana and Loki are in a folder called `terrainsense-logs` because they were first set up for another project, TerrainSense. Details are in [monitoring](monitoring.md).

The last container on homeserver, `media-share` (port 1445), gives homeserver2 the film library. See [media server](media-server.md#where-films-are-stored).

## On homeserver2

| Container | Port | What it does | Version |
|---|---|---|---|
| `jellyfin` | 8096 | Plays films and shows, converting them on the graphics card | 12.4 |
| `immich_machine_learning` | 3003 | Photo AI on the graphics card | 3.4.0 |
| `ollama` | 11434 | Runs AI models | latest |
| `minecraft` | 25565 | Game server. **Stopped since 24 December** | [see guide](minecraft.md) |
| `minecraft-backups` | none | World backups | |
| `minecraft-discord-bot` | none | Discord control panel | |
| `monitoring-*` (7) | 9100, 8088, 9633, 9835 | Exporters, including one for the graphics card, plus Alloy, power-guard and net-failover | |

### Ollama

<img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/ollama.svg" width="40" align="right" alt="">

Runs small language and vision models on the graphics card, for the other apps to use.

| Model | Size | Used by |
|---|---|---|
| `qwen3-vl:2b-instruct` | 1.9 GB | Shop estimator, Yarn stash |
| `llama3.2` | 2.0 GB | News digest |
| `llava-phi3` | 2.9 GB | Nothing found. The estimator used it before 11 November |

## Programs outside Docker

| Program | Server | What it does |
|---|---|---|
| Tailscale | both | Private network to your own devices |
| Samba | homeserver | Shares folders with other computers |
| Sunshine | homeserver2 | Remote desktop, used with the Moonlight app. Web page on port 47990 |
| Folding@home | homeserver | Donates CPU time to research. How much it does was not measured |
| Ollama | homeserver | Holds one model, `llama3`. Answers only on homeserver itself, and no user of it was found |
| Two Cloudflare tunnels | homeserver | From earlier projects. Their routes are set at Cloudflare and were not inspected |
| playit | homeserver | Tunnel for the old public Minecraft servers. Still running |

## Stopped or left over

| Thing | State |
|---|---|
| `esphome` container | Stopped 4 months ago |
| `focused_black`, `boring_khorana` containers | Old tests, stopped 6 and 11 months ago |
| `loggifly`, `n8n`, Uptime Kuma, CVAT | Folders remain, no containers. CVAT's data volumes also remain |
| `~/mc_server`, `~/Minecraft_servers`, `~/stoneblock4`, `~/mcserver` | Old Minecraft servers |
| `~/yarn-organiser` | First version of Yarn stash |
