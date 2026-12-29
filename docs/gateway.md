# The gateway: Pangolin and Authentik

The rented server that lets people reach home from outside, and checks who they are where asked to. All of this was read from the running server on 28 December 2026, without changing it. The backup sites were added on 29 December. Real addresses are left out: `example.com` stands for the main domain.

- [What it does for you](#what-it-does-for-you)
- [The parts](#the-parts)
- [How a visit works](#how-a-visit-works)
- [Public addresses](#public-addresses)
- [Signing in](#signing-in)
- [The server](#the-server)
- [How well it works](#how-well-it-works)
- [Everyday tasks](#everyday-tasks)
- [Back up the gateway](#back-up-the-gateway)
- [Rebuild the gateway](#rebuild-the-gateway)

## What it does for you

You type an address such as `photos.example.com` on any phone, anywhere, and the page at home opens with a valid padlock. The home router has no open ports and the home address stays hidden, because homeserver calls out to the gateway and holds that line open.

For apps marked as protected, the gateway shows a login page first. **Today only Paperless is protected this way.** The others rely on their own logins.

## The parts

| Part | What it does | Version |
|---|---|---|
| Pangolin | The control panel. Keeps the list of public addresses, users and rules | 1.19.2 |
| Gerbil | Holds the encrypted tunnel (WireGuard) that homeserver connects to | 1.4.2 |
| Traefik | Receives every web request, handles certificates and sends the request on | 3.6 |
| Badger | A Traefik add-on that asks Pangolin whether a visitor may pass | 1.4.1 |
| Authentik server and worker | Accounts and single sign-on: one login that other apps can trust | 2026.5.3 |
| PostgreSQL | Authentik's database | 16 |
| [Backup sites](backup-sites.md) | Copies of the shop and the portfolio, for when home is down. Four containers | |
| `newt` | The home end of the tunnel. It runs on **homeserver**, not here | 1.13.0 |

Pangolin keeps its own data in one SQLite file, `config/db/db.sqlite`.

## How a visit works

```mermaid
flowchart LR
  V[Visitor] -->|HTTPS| T[Traefik]
  T --> B{May this visitor pass?}
  B -->|"Login needed"| L[Pangolin login page]
  L --> A[Authentik or Google]
  A --> B
  B -->|Yes| G[Gerbil tunnel]
  G --> N[newt on homeserver]
  N --> X[Nginx Proxy Manager]
  X --> P[App]
  N -->|Slipstream only| P
```

1. **The name leads here.** DNS sends every name under both domains to the rented server.
2. **Traefik answers.** Certificates come from Let's Encrypt, which checks domain ownership through Cloudflare's DNS. Those seen run out between 17 and 21 March 2027, and renew by themselves.
3. **Badger asks Pangolin.** For an open address the answer is yes at once. For a protected one, the visitor goes to a login page.
4. **The request goes through the tunnel** to `newt` on homeserver, then to [Nginx Proxy Manager](network.md#names-and-routes), which picks the app.
5. **Pangolin checks health.** It tests most addresses regularly and shows which are down.

Traffic is encrypted between visitor and gateway, and again inside the tunnel. In between, the gateway handles it unencrypted, so whoever controls that server could read it.

## Public addresses

"Seen from outside" is the reply to a request without a login, sent to the gateway's public address on 28 December.

| Address | App | Pangolin login first? | Sent to | Health check | Seen from outside |
|---|---|---|---|---|---|
| `photos` | Immich | No | homeserver:443 | On | Opens |
| the shop's own domain | Crochet shop | No, public | homeserver:443, or its [cloud copy](backup-sites.md) when home is down | On | Opens |
| the main domain itself | Portfolio | No, public | homeserver:443 and its [cloud copy](backup-sites.md) | On | Opens |
| `home` | Home Assistant | No | homeserver:443 | On | Opens |
| `cloud` | OpenCloud | No | homeserver:443 | On | Opens |
| `ntfy` | Phone alerts | No, the app cannot pass one | homeserver:443 | On | Opens |
| `slipstream` | Formula 1 explorer | No, public | homeserver:8095 | On | Opens |
| `grafana` | Grafana | No, Grafana's own login only | homeserver:443 | Off | Grafana's login |
| `paperless` | Paperless | **Yes** | homeserver:443 | On | Pangolin's login |
| `auth` | Authentik | No, it is the login | Authentik, on the gateway | Off | Authentik's login |
| `pangolin` | Pangolin's panel | Its own login | On the gateway | | Opens |

The first part of some addresses is changed here.

**Collabora and Obsidian have no public address.** Both names answered "404 not found". Collabora has an entry at home but none in Pangolin, so editing office files in OpenCloud probably fails away from home. That was not tried, and Collabora is not in use at present.

## Signing in

Pangolin accepts three kinds of login: its own password, Google, and Authentik.

```mermaid
sequenceDiagram
  participant V as Visitor
  participant P as Pangolin
  participant A as Authentik
  participant G as Google
  V->>P: open a protected address
  P->>A: who is this?
  A->>G: only if they choose Google
  G-->>A: confirmed
  A-->>P: name and groups
  P-->>V: let in, or refused
```

| Setting | Value | What it means |
|---|---|---|
| New Pangolin users | Invitation only for password accounts | |
| Users coming from Authentik | Created automatically | |
| Users coming from Google directly | Must be added first | |
| Who may enter the organisation | Authentik group `pangolin` | Others get in nowhere |
| New Authentik accounts | Made by an administrator only | Signing in with an unknown Google account is refused |

Authentik groups become Pangolin roles:

| Authentik group | Pangolin role | Can open Paperless? |
|---|---|---|
| `authentik Admins` | Admin | Yes |
| `family` | Family | Yes |
| Any other | Member | No, unless added by name. All four present users were |

Pangolin has four users: three with the Admin role and one with Family. They are accounts, not necessarily different people.

**Where Authentik is used:** Pangolin is the only app connected to it. No app at home signs in through Authentik. Immich's Google sign-in is separate.

## The server

| Item | Value |
|---|---|
| Provider | Oracle Cloud |
| Processor | 2 Arm cores (Neoverse-N1) |
| Memory | 12 GB, 2.3 used |
| Drive | 45 GB, 37% used |
| System | Ubuntu 24.04.4, Docker 29.6.0 |
| Log-in | SSH with a key. Passwords are turned off |
| Folders | `~/docker/pangolin`, `~/docker/authentik`, `~/docker/portfolio`, `~/docker/yarnit-backup` |

What it costs was not checked.

| Port | Use | Reachable from the internet? |
|---|---|---|
| 22 | SSH | Yes (tested) |
| 80, 443 | Web | Yes (tested) |
| 51820, 21820 (UDP) | The tunnel | Must be, as the tunnel works. Not tested directly |

Grafana does not watch this server. It sends no numbers or logs to homeserver.

## How well it works

| Measure | Result |
|---|---|
| Load | Almost none: 0.03 |
| Memory: Authentik, all three parts | About 3.4 GB |
| Memory: Pangolin, Traefik and Gerbil | About 0.8 GB |
| Requests in 7 days | 37,633, from 887 addresses |
| Home reachable, last 90 days | 97.24%. See [home seen from outside](performance.md#home-seen-from-outside) |

Nearly all requests were for the shop (12,702), Immich (12,144) and Home Assistant (11,961). These counts include bots, health checks and apps refreshing, so they are not numbers of people.

**Your data.** Pangolin records each request's address, country, browser and page, and deletes it after 7 days. Its makers receive anonymous usage figures, because `anonymous_usage` is on.

## Everyday tasks

Log in, using your own key and address:

```bash
ssh -i ~/.ssh/a1key ubuntu@GATEWAY_IP
```

| I want to | Do this |
|---|---|
| Publish an app | Add it in Nginx Proxy Manager. In Pangolin, add a resource with site `HomeServer`, target `https` `192.168.0.107` port 443 |
| Ask for a login first | Pangolin, the resource, Authentication, turn on Platform SSO, then choose the roles. Do not do this for ntfy |
| Give a family member access | In Authentik, create a user with their Google email address, then add them to `pangolin` and `family`. In Pangolin, let the `Family` role open the app |
| Remove an address | Delete the resource in Pangolin, then the entry in Nginx Proxy Manager |
| See why nothing opens | Check `docker logs newt` on homeserver, then `docker ps` on the gateway |

Menu names can differ between versions.

## Back up the gateway

**No backup was found.** Losing this server would lose every route, user and login. These commands have not been run. Run them on the gateway:

```bash
docker exec authentik-postgresql-1 pg_dump -U authentik authentik > ~/authentik.sql
```

```bash
docker stop pangolin && sudo tar czf ~/gateway.tar.gz -C ~ docker authentik.sql; docker start pangolin
```

The second one stops Pangolin briefly, so its database is copied whole. Logins and route changes stop during that time. Copy `gateway.tar.gz` to another machine and keep it private: it holds every key.

## Rebuild the gateway

These steps have not been tested from start to finish.

1. Rent a server with Ubuntu 24.04. Open ports 22, 80 and 443 (TCP), and 443, 51820 and 21820 (UDP).
2. Point the DNS names, including the `*` ones, at its address. Install Docker.
3. **With a backup:** unpack it into the home folder, then go to step 5. **Without one:** copy [`configs/gateway`](../configs/README.md) to `~/docker` and replace the placeholders.
4. Create Authentik's `.env` with `PG_PASS` and `AUTHENTIK_SECRET_KEY`, two long random texts.
5. Start Pangolin first, because it creates the network Authentik joins. Run `docker compose up -d` in `~/docker/pangolin`, then in `~/docker/authentik`.
6. With a backup, start only Authentik's database first and load `authentik.sql` into it.
7. Without one, open Pangolin's panel, create the administrator, a site for homeserver and each address in the [table](#public-addresses). Put the new site's ID and secret in `newt` on homeserver.
8. Set up the [backup sites](backup-sites.md#setting-it-up-again) again.
