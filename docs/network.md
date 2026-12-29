# Network

How devices find the apps, from inside and outside the house, and how the two laptops lean on each other.

- [Addresses](#addresses)
- [Three ways in](#three-ways-in)
- [Names and routes](#names-and-routes)
- [How the servers use each other](#how-the-servers-use-each-other)
- [Speed between the servers](#speed-between-the-servers)

## Addresses

| Address | What it is |
|---|---|
| `192.168.0.1` | Home router (TP-Link) |
| `192.168.0.107` | homeserver by cable. Its Wi-Fi is also connected, as `192.168.0.112` |
| `192.168.0.102` | homeserver2 by cable. Its Wi-Fi is also connected, as `192.168.0.104` |
| `HOMESERVER_TAILSCALE_IP`, `HS2_TAILSCALE_IP` | Private addresses that work from anywhere on your own Tailscale account. The real values are in `private/addresses.md`, which is not published |

**The two `192.168.0.x` cable addresses must not change.** Immich, the shop, the yarn app, the film library and Prometheus all have them written into their settings. Reserve both in the router.

**Which connection is used.** Each laptop prefers the cable, then home Wi-Fi, then a phone hotspot. [net-failover](automation.md#net-failover) covers what happens when the internet itself fails.

## Three ways in

| From | How | Good for |
|---|---|---|
| Home | `http://192.168.0.107:<port>`, or a `.home` name | Everything |
| Away, on our own devices | [Tailscale](https://tailscale.com), a private network between devices on one account | Everything, as if at home. The only way to reach Jellyfin and Minecraft from outside |
| Anyone else | A public address, through the [gateway](gateway.md) | The public sites and the apps published there |

The router has no open ports. `newt` on homeserver dials out to the gateway and keeps the line open, and visitors come back along it.

## Names and routes

What happens when someone opens a public address:

```mermaid
sequenceDiagram
  participant B as Browser
  participant P as Pangolin (rented server)
  participant N as newt on homeserver
  participant X as Nginx Proxy Manager
  participant A as App
  B->>P: https://photos.example.com
  P->>N: through the tunnel
  N->>X: port 443
  X->>A: 192.168.0.107:2283
  A-->>B: the page, back the same way
```

Slipstream takes a shortcut: `newt` hands it straight to homeserver:8095. The gateway guide lists [every public address](gateway.md#public-addresses).

**At home, AdGuard Home shortens the trip.** It answers every `*.home` name with homeserver's address, so `http://portainer.home` works, and it points the public names of OpenCloud, ntfy and Paperless straight at homeserver. It also blocks ads by refusing to look up known ad addresses, and asks Quad9 over an encrypted connection for the rest.

Nginx Proxy Manager then picks the app. Public names are shown under `example.com`:

| Name | Goes to | Note |
|---|---|---|
| photos | homeserver:2283 | Immich |
| the shop | homeserver:3000 | Own domain |
| home assistant | homeserver:8123 | |
| cloud, collabora | homeserver:9200, homeserver:9980 | |
| the main domain itself | homeserver:8097 | Portfolio |
| ntfy | homeserver:2211 | |
| paperless | homeserver:8002 | Pangolin asks for a login first |
| grafana | homeserver:3010 | |
| `adguard.home`, `portainer.home`, `goaccess.home`, `nginx.home`, `router.home`, `yarn.inven` | local pages | Home only |

`yarn.inven` does not end in `.home` and has no DNS rewrite in AdGuard, so it only works on a device that has the name set by hand.

## How the servers use each other

What homeserver (left) asks homeserver2 (right) for:

```mermaid
flowchart LR
  I[Immich server]
  E[Shop price estimator]
  Y[Yarn stash]
  D[daily-news]
  PR[Prometheus]
  ML[Immich ML :3003]
  O[Ollama :11434]
  EX[Exporters<br/>9100 8088 9633 9835]
  I --> ML
  E --> O
  Y --> O
  D --> O
  PR --> EX
```

What homeserver2 (left) needs from homeserver (right), or sends to it:

```mermaid
flowchart LR
  JF[Jellyfin]
  AL[Alloy]
  PG[power-guard, net-failover]
  S[media-share<br/>port 1445]
  LO[Loki :3100]
  NT[ntfy :2211]
  JF --> S
  AL --> LO
  PG --> NT
```

| If this is off | You notice |
|---|---|
| homeserver2 | No films, Minecraft or remote desktop. Photo search and new face detection fail. Price estimates and yarn label reading fail. News still arrives, with each site's own summary |
| homeserver | No photos, documents, files, shop or monitoring. No alerts from either server. Jellyfin opens but nothing plays |
| Internet | Home apps keep working by address. Public sites and alerts outside the house stop |

## Speed between the servers

The router's ports run at 100 Mb/s, so nothing copies faster than 12.5 MB/s. The best measured is 11.8 MB/s.

| | Speed | 24 GB file | 45 GB file |
|---|---|---|---|
| Limit of a 100 Mb/s link (calculated) | 12.5 MB/s | 32 min | 60 min |
| Fastest seen (measured) | 11.8 MB/s | 34 min | 64 min |
| Typical copy (measured) | 9.7 MB/s | 41 min | 77 min |

A large copy fills the link, and it also keeps homeserver's slow drive busy. See [known issues](known-issues.md#big-copies-between-the-servers-make-films-stutter).
