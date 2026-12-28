# Setup and operation

Rebuilding a server, everyday tasks, and what to do when something breaks. Commands use the live folders on the servers, not this repository.

- [Rebuild homeserver](#rebuild-homeserver)
- [Rebuild homeserver2](#rebuild-homeserver2)
- [Add an app](#add-an-app)
- [Deploy a change](#deploy-a-change)
- [Regular jobs](#regular-jobs)
- [Safe restarts](#safe-restarts)
- [Troubleshooting](#troubleshooting)

**These rebuild steps have not been run from start to finish.** They come from the live configuration and the notes of the original setup. homeserver2's steps were each done once, on 11 November and 26 December 2026.

Commands with `sudo` ask for that server's password.

## Rebuild homeserver

1. Install Ubuntu 24.04 and keep the user name `homeserver`; many paths contain it.
2. In the router, reserve `192.168.0.107` for it.
3. Install Docker and allow your user to run it. Log out and in afterwards.

   ```bash
   curl -fsSL https://get.docker.com | sudo sh && sudo usermod -aG docker homeserver
   ```

4. Install Tailscale:

   ```bash
   curl -fsSL https://tailscale.com/install.sh | sh && sudo tailscale up
   ```

5. Mount the photo drive. Add this line to `/etc/fstab`, with your drive's own UUID. `nofail` matters: without it, a damaged drive stops the whole laptop from starting.

   ```text
   UUID=<your drive>  /mnt/immich-hdd  ext4  defaults,nofail  0  2
   ```

6. Allow sleep, which `power-guard` needs:

   ```bash
   sudo systemctl unmask sleep.target suspend.target
   ```

7. Copy the folders from `configs/homeserver` to the places listed in [configs](../configs/README.md), replace the placeholders, and create the `.env` files.
8. Start the stacks in this order, with `docker compose up -d` in each folder. The order matters where one needs another:

   | Order | Stack | Why now |
   |---|---|---|
   | 1 | `adguardhome`, `npm`, `newt` | Names and the front door |
   | 2 | `terrainsense-logs`, `notify` | Monitoring needs Loki, Grafana and ntfy |
   | 3 | `monitoring` | |
   | 4 | `immich-app`, then `immich-pet-tagger` | The tagger joins Immich's network |
   | 5 | `supabase`, then `yarn_it` | The shop needs its database |
   | 6 | `media-share` | homeserver2 needs it |
   | 7 | Everything else | |

9. Restore data, as described in [backups](storage.md).

These need steps this repository cannot supply:

- **Supabase** is the official self-hosting project. Only `db`, `rest`, `storage`, `imgproxy` and the gateway are started.
- **OpenCloud** is the official compose project, with `COMPOSE_FILE` in `.env` choosing the external proxy, Collabora and Tika parts.
- **Obsidian** is a stack inside Portainer.
- **Portainer** and **Home Assistant** were started with `docker run`:

  ```bash
  docker run -d --name portainer --restart always -p 8000:8000 -p 9443:9443 -v /var/run/docker.sock:/var/run/docker.sock -v portainer_data:/data portainer/portainer-ce:lts
  ```

  ```bash
  docker run -d --name homeassistant --restart unless-stopped --network host -v /home/homeserver/homeassistant:/config ghcr.io/home-assistant/home-assistant:stable
  ```

  Both were rebuilt from the containers' current settings, not from the original commands.

- **Pangolin and Authentik** run on the rented server. See [the gateway guide](gateway.md#rebuild-the-gateway).

## Rebuild homeserver2

1. Install Ubuntu 26.04 with the user name `homeserver2`. Reserve `192.168.0.102` in the router. If the cable gets a `169.254` address, it is not asking the router for one:

   ```bash
   sudo nmcli con mod netplan-enp44s0 ipv4.method auto && sudo nmcli con up netplan-enp44s0
   ```

2. Check that `nvidia-smi` lists the RTX 3050. If not, run `sudo ubuntu-drivers install` and restart.
3. Install Docker, then `nvidia-container-toolkit` from NVIDIA's package source, then connect them:

   ```bash
   sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker
   ```

4. Stop the laptop sleeping when the lid closes. Put this in `/etc/systemd/logind.conf.d/lid.conf` and restart:

   ```text
   [Login]
   HandleLidSwitch=ignore
   HandleLidSwitchExternalPower=ignore
   HandleLidSwitchDocked=ignore
   ```

5. For the remote desktop, install Xfce, LightDM with automatic login, and Sunshine. A dummy HDMI plug pretends to be a screen. Three things run at login: a 1920×1080 screen mode, no screen blanking, and Sunshine. Turn off light-locker, or the stream goes black after a sleep.
6. Copy `configs/homeserver2` into `~/stacks`, fill in the `.env` files, and start `immich_ml`, `ollama`, `monitoring`, `minecraft`, then `media`. On the live server Immich ML is in `~/stacks/windows/immich_ml`.
7. Download the AI models:

   ```bash
   docker exec ollama ollama pull qwen3-vl:2b-instruct && docker exec ollama ollama pull llama3.2
   ```

8. Sign in to Jellyfin once and create its libraries.
9. Add this line with `crontab -e`:

   ```text
   * * * * * /home/homeserver2/stacks/media/library-retry.sh
   ```

10. In Immich's admin settings, set the machine learning address to `http://192.168.0.102:3003`.

## Add an app

1. Make a folder in `~/docker` on homeserver, or `~/stacks` on homeserver2 if it needs the graphics card.
2. Write a `docker-compose.yml`. Use `restart: unless-stopped`, keep the data in a folder beside it, and pick a port nobody uses. This lists the ones in use:

   ```bash
   docker ps --format '{{.Names}} {{.Ports}}' | sort
   ```

3. Put passwords in a `.env` file next to it, and run `chmod 600 .env`.
4. Start it with `docker compose up -d`. It appears in Grafana by itself.
5. For a short name at home, add a proxy host such as `myapp.home` in Nginx Proxy Manager. AdGuard already points every `.home` name at homeserver.
6. For a public address, follow [publish an app](gateway.md#everyday-tasks). Decide first whether it should ask for a login.
7. Decide how it is [backed up](storage.md).

## Deploy a change

| Change | Command, in the stack's folder |
|---|---|
| Edited `docker-compose.yml` or `.env` | `docker compose up -d` |
| Edited a script or page that is built into an image | `docker compose up -d --build` |
| Update an app | `docker compose pull && docker compose up -d` |
| Monitoring on homeserver2 | See [monitoring](monitoring.md#changing-things) |

Before updating, note that several stacks use `latest`, so `pull` can bring a big jump. Back up first where a [backup exists](storage.md), and keep Immich and its machine learning container on the same version.

## Regular jobs

| How often | Job |
|---|---|
| Daily | Glance at the 08:00 message |
| Monthly, and after trips | [Copy the photos to the USB drive](storage.md#back-up-the-photos) |
| After automatic updates on homeserver2 | If remote desktop fails, restart it. A graphics driver update needs one |
| Before 17 March 2027 | Check that the home proxy's certificate was renewed |

## Safe restarts

**homeserver.** Everything returns by itself, but allow **about 15 minutes** (observed on 13 November), because around 40 containers start at once from a slow hard drive. Then check two things:

```bash
findmnt /mnt/immich-hdd; docker ps --format '{{.Names}} {{.Status}}' | grep -v Up
```

The first part should show the drive, and the second nothing. If homeserver's containers are missing from Grafana, run `docker restart monitoring-cadvisor-1`.

**homeserver2.** First check nobody is watching or playing:

```bash
ssh homeserver2 'python3 ~/stacks/media/watching.py; docker ps --filter name=^minecraft$ --format "{{.Names}} {{.Status}}"'
```

A full restart of homeserver2 since the media server was added has not been tested. A container that was stopped by hand, such as Minecraft, stays stopped.

## Troubleshooting

| You see | Likely cause | Do this |
|---|---|---|
| A graph for homeserver is empty | node-exporter crashed | `cd ~/docker/monitoring && docker compose up -d node-exporter` |
| homeserver's containers missing from the dashboard | cAdvisor lost sight of Docker | `docker restart monitoring-cadvisor-1` |
| Forgot the Grafana password | It is in `~/docker/terrainsense-logs/.env` on homeserver | Changing that file alone does not change the login. Change it in Grafana, then copy it there |
| No phone alerts | App not logged in, or Pangolin's login page is on for ntfy | Turn that page off. ntfy has its own login |
| Photo search fails, new faces not found | homeserver2 or its ML container is off | `ssh homeserver2 docker restart immich_machine_learning` |
| Some photos not searchable | They were uploaded while the ML was off | Immich, Administration, Jobs, press Missing on Smart Search and Face Detection |
| Remote desktop fails after an update | Driver and kernel do not match | Restart homeserver2 |
| Remote desktop is black | The lock screen is in front | Unlock on the laptop, and check light-locker is off |
| homeserver is slow for no clear reason | A crash reporter stuck on one crash | `top`. The one that did this, `apport`, was turned off on 1 December |
| Many short internet drops | The provider's line | Compare `ping 192.168.0.1` with `ping 1.1.1.1`. If only the second fails, it is not the servers |
| Photo drive did not mount | Damage after a power cut | See below |
| Films | | [Media troubleshooting](media-server.md#troubleshooting) |

**Repairing the photo drive.** The script [`fix-photo-drive.sh`](../configs/homeserver/host/fix-photo-drive.sh) stops the containers using the drive, repairs it and starts them again. On the server it is `~/fix-before-leaving.sh`. It was used once, successfully, on 13 November. **Check that the drive is still `/dev/sdb1` first,** because letters can change:

```bash
lsblk -f /dev/sdb && sudo bash ~/fix-before-leaving.sh
```
