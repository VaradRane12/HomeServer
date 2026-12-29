# Backup sites

The crochet shop and the portfolio each have a second copy on the [gateway](gateway.md), the rented server in the cloud. When home is offline, visitors still get a page. Set up on 28 December 2026.

- [What visitors get](#what-visitors-get)
- [How it fits together](#how-it-fits-together)
- [How the switch works](#how-the-switch-works)
- [What is copied](#what-is-copied)
- [Checking and running it](#checking-and-running-it)
- [Setting it up again](#setting-it-up-again)
- [What has been seen working](#what-has-been-seen-working)
- [Limits](#limits)

## What visitors get

| | Portfolio | Crochet shop |
|---|---|---|
| Normally | Either copy, chosen by Pangolin. They are the same | The real shop at home |
| When home is down | The cloud copy | A copy for browsing only |
| Works on the copy | Everything | Products, collections, pages and photos |
| Paused on the copy | Nothing | Checkout, orders, reviews, price estimates and the admin page. Visitors see a "paused" page |
| How old the copy can be | About an hour | About an hour |

The shop's copy never takes an order or a payment, so nothing has to be merged back afterwards. If a payment notice from Razorpay arrives while it is active, it answers "try again later" (503), so that Razorpay sends it again.

## How it fits together

```mermaid
flowchart LR
  V[Visitor] --> P[Pangolin and Traefik]
  P -->|home is up| T1[newt at home]
  T1 --> S1[Real shop and portfolio]
  P -->|home is down| T2[portfolio-newt]
  T2 --> S2[Copies on the gateway]
  S1 -.->|copied every hour| S2
```

| Container on the gateway | What it does |
|---|---|
| `portfolio-backup` | nginx with the finished portfolio pages |
| `yarnit-backup` | nginx in front of the shop's copy. Blocks everything that would save data, and decides when to take over |
| `yarnit-backup-web` | The shop's own code, in browse-only mode |
| `portfolio-newt` | A second tunnel client. It makes the gateway count as a Pangolin site of its own, so Pangolin can switch to it. It serves both copies |

None of them has a port open to the internet. Together they use about 137 MB of memory.

## How the switch works

In Pangolin, each address has two targets: one at home and one on the gateway. Pangolin sends visitors only to targets that pass their health check, and **shares visitors between all that pass**. It has no "home first" setting.

**For the portfolio that is fine.** Both copies are the same, so both stay in use all the time.

**The shop must prefer home**, because only the real one can sell. So its copy fails its own health check on purpose:

1. Pangolin asks the copy for `/standby`.
2. The copy opens the shop's public address and looks at who answers.
3. **Home answered:** it reports 500, "not healthy". Pangolin leaves it alone.
4. **Nobody answered:** it reports 200, and Pangolin starts sending visitors to it.
5. **It got its own answer:** it is already active. Its replies carry an `X-Yarnit-Backup` header, which is how it can tell. It asks once more in case home is back, and stays active if not.

| Setting | Value |
|---|---|
| Check while passing | Every 5 s |
| Check while failing | Every 30 s |
| Give up on a check after | 5 s |
| Failed or good checks needed to switch | 1 |

From these settings, the shop's copy should take over within about 45 seconds of home going down (calculated, not measured). Until then visitors can see an error.

## What is copied

homeserver sends the copies over SSH. The gateway never reaches into home for them.

| | Portfolio | Crochet shop |
|---|---|---|
| Script | [`portfolio/backup.sh`](../configs/homeserver/portfolio/backup.sh) | [`yarnit-backup/backup.sh`](../configs/homeserver/yarnit-backup/backup.sh) |
| Runs | At 20 minutes past every hour | At 40 minutes past every hour |
| Copies | The finished pages, and Instagram pictures once that is turned on | Products, collections, pages, menus, product photos and the code |
| Stays at home | Instagram tokens, once added | **Orders, customers, estimate uploads and secret keys** |
| Size | 61 MB | 87 MB, plus a 329 MB image |

Both scripts stop without copying if the site at home looks empty, so a fault at home does not wipe the good copy. The shop is rebuilt on the gateway only when its code has changed. If that build fails, the old copy keeps running.

## Checking and running it

See the last result of each copy, on homeserver:

```bash
tail -3 ~/portfolio/backup.log ~/yarnit-backup/backup.log
```

Copy now instead of waiting:

```bash
~/portfolio/backup.sh && ~/yarnit-backup/backup.sh
```

See which shop is answering. A line with `x-yarnit-backup` means the copy, and no line means home:

```bash
curl -sI https://shop.example.com/robots.txt | grep -i x-yarnit-backup
```

See each time the shop's copy took over or stepped back, on the gateway:

```bash
docker logs portfolio-newt 2>&1 | grep 'status changed'
```

**In Pangolin, the shop always shows as "degraded" while all is well.** That is the copy waiting its turn, not a fault.

## Setting it up again

1. In Pangolin, add a site of type Newt for the gateway, and note its ID and secret.
2. On homeserver, put the gateway's address in both `backup.sh` files, then run `~/portfolio/backup.sh`.
3. On the gateway, run `~/docker/portfolio/newt.sh` and paste the ID and secret. This starts the second tunnel.
4. On homeserver, run `~/yarnit-backup/backup.sh`. It needs the network made in step 2, so the portfolio comes first. The first run builds the shop.
5. In Pangolin, add a second target to each address, on the new site:

   | Address | Target | Health check |
   |---|---|---|
   | Portfolio | `http`, `backups_ites`, port 80 | TCP, `portfolio-backup`, port 80 |
   | Shop | `http`, `yarnit-backup`, port 80 | HTTP, `yarnit_backup`, port 80, path `/standby` |

   The target at home needs a health check too: port 8097 for the portfolio, 3000 for the shop.
6. Add the two hourly lines to homeserver's `crontab`:

   ```text
   20 * * * * $HOME/portfolio/backup.sh > $HOME/portfolio/backup.log 2>&1
   40 * * * * sh $HOME/yarnit-backup/backup.sh > $HOME/yarnit-backup/backup.log 2>&1
   ```

## What has been seen working

Read from the gateway's logs on 29 December 2026, in Indian time:

| When | Shop's copy active for | Visitors |
|---|---|---|
| 28 Dec, 21:47 | 1 min 37 s | No page requests logged |
| 28 Dec, 21:51 | 3 min 50 s | About 400 requests for pages and pictures |
| 29 Dec, 08:00 | 1 min 1 s | None |
| 29 Dec, 08:04 | 30 s | None |

Each time it handed back to home by itself. The logs do not say why home stopped answering, and the first two were during setup. The portfolio's copy has served visitors since the evening of 28 December.

**Not seen yet:** a complete loss of power or internet at home, a long outage, or a customer trying to pay during one.

## Limits

- **If the gateway fails, both sites are down**, at home and in the cloud, because every visitor comes through it.
- **Only these two sites are covered.** Photos, files, Home Assistant and the rest still need home.
- **This is not a full backup of the shop.** Orders and customers are not in it. See [storage and backups](storage.md#what-is-covered).
- **Nothing warns you if a copy fails.** The log keeps only the last run.
