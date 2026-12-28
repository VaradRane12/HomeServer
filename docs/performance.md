# Performance

What was measured, how, and what was not. Unless a row says otherwise, figures were read on 28 December 2026.

- [Load, memory and temperature](#load-memory-and-temperature)
- [Availability](#availability)
- [Drives](#drives)
- [Crashes on homeserver](#crashes-on-homeserver)
- [Power and internet events](#power-and-internet-events)
- [Speed](#speed)
- [AI](#ai)
- [Backup check](#backup-check)
- [Not measured](#not-measured)

## Load, memory and temperature

From Prometheus, over the previous 7 days.

| | homeserver | homeserver2 |
|---|---|---|
| CPU, average | 23.4% | 1.2% |
| CPU, highest 5 minutes | 99.5% | 69.1% |
| Memory, average | 38% | 33% |
| Memory, highest | 48% | 69% |
| CPU temperature, average | 41 °C | 53 °C |
| CPU temperature, highest reading | 54 °C | **99 °C** |
| Graphics card, average load | | 0.02% |
| Graphics card, most memory used | | 3,066 of 4,096 MiB |
| Graphics card, highest temperature | | 66 °C |

Memory use leaves out space the system can give back at once. homeserver also had 3.2 of its 3.6 GB of swap in use.

![Line chart of CPU use on both servers over 14 days](images/cpu-14-days.svg)

*Two-hourly points from [cpu.csv](data/cpu.csv). Notice homeserver's step up from about 16% to 22% around 24 December, just after the shop database arrived. The timing fits, but the cause was not tested.*

The three biggest users of memory on each server, averaged over a day:

| homeserver | MB | homeserver2 | MB |
|---|---|---|---|
| Immich server | 902 | Immich ML | 1,476 |
| Immich database | 324 | Ollama | 880 |
| Home Assistant | 300 | Jellyfin | 370 |

## Availability

How often Prometheus could reach each server:

| | homeserver | homeserver2 |
|---|---|---|
| 7 days | 99.85% | 99.73% |
| 30 days | 95.22% | 99.88% |

**This measures the monitoring, not the apps.** homeserver did not restart in these 30 days. Its lower figure is about 34 hours, most of it from 7 to 8 December, when node-exporter crashed and was noticed a day later. Because Prometheus runs on homeserver, it cannot record homeserver being off.

homeserver had been running for 45 days and homeserver2 for 19.

## Drives

Self-check results (SMART):

| Drive | Verdict | Hours on | Bad or waiting sectors | Temperature |
|---|---|---|---|---|
| homeserver, 2 TB system | Pass | 13,391 | 0, but **17 errors it could not correct** | 45 °C |
| homeserver, 1 TB photos | Pass | 23,426 | 0 | 40 °C |
| homeserver2, 512 GB | Pass, 15% worn | 13,320 | 0 | 37 °C |

The figure of 17 was the same on 13 November, so it is not growing.

| Space | Size | Used |
|---|---|---|
| homeserver system drive | 1.8 TB | 31% |
| homeserver photo drive | 916 GB | 28% |
| homeserver2 | 468 GB | 38% |

## Crashes on homeserver

![Bar chart of program crashes per day on homeserver](images/homeserver-crashes.svg)

*From homeserver's kernel log, saved in [crashes.csv](data/crashes.csv). Notice that crashes never stop for long. Healthy machines have close to none.*

**462 crashes** between the restart on 13 November and 28 December. The programs differ: Python 278, snapd 70, fwupd 15, smartctl 11, certbot 11, nmcli 9 and others. Unrelated programs failing at random usually points to faulty memory. That is a diagnosis from the pattern, not a test result.

Count them again:

```bash
journalctl -k -b 0 --no-pager -g 'segfault|general protection' | wc -l
```

## Power and internet events

From the logs of `power-guard` (since 11 November) and `net-failover` (since 21 November):

| Event | homeserver | homeserver2 |
|---|---|---|
| Charger lost, and later restored | 19 | 21 |
| Longest time on battery | 12 min | 12 min |
| Went to sleep on low battery | 0 | 0 |
| "Internet down" alerts | 14 | Not sent, by design |
| Moved to the phone hotspot, and back | 1 | 1 |

Most power events hit both servers together, so the two columns should not be added up as separate power cuts. Some lasted under a minute.

On 11 December homeserver2 ran on the hotspot for 49 minutes, then returned when the hotspot went away. That proves the move there and the fallback. The planned return, triggered by home internet recovering, was not confirmed from these logs.

### Home seen from outside

Pangolin, on the rented server, notes each time the tunnel from home drops and returns. This also catches homeserver being off, which homeserver cannot record itself. Read from its history on 28 December:

| Period | Drops | Time out of reach | Reachable |
|---|---|---|---|
| Last 7 days | 1 | 17 min | 99.83% |
| Last 30 days | 14 | 15.7 h | 97.82% |
| Last 90 days | 60 | 59.7 h | 97.24% |
| Since 24 June | 128 | 194.6 h | 95.67% |

Half the drops lasted under 5.3 minutes. The longest began on 19 July and lasted 3 days 13 hours; its cause is not recorded. A drop can mean home internet, power, homeserver or the tunnel program, and the log does not say which.

## Speed

| Test | Result | When |
|---|---|---|
| Copying between the servers | 9.7 MB/s | 26 Dec |
| homeserver2 sending a large file | 11.8 MB/s, the most the link can carry | 27 Dec |
| Starting a video from homeserver's library | About 2 s, with a second viewer active | 26 Dec |
| Photo backup | 106.8 GB in 52 min | 27 Dec |
| Minecraft start | 26 s | 1 Dec |
| Minecraft with players | 20 ticks a second (full speed), 6 ms per tick | 3 Dec |
| homeserver ready after a restart | About 15 min | 13 Nov |

## AI

Four photos were tried with the price estimator on 11 November, comparing the old pair of models with the new single one:

| Photo | `llava-phi3` + `llama3.2` | `qwen3-vl:2b-instruct` |
|---|---|---|
| Electronics board | Wrong | Right |
| Flower pot | Wrong | Right |
| Rocky (toy) | Wrong ("octopus") | Wrong ("spider") |
| Turtle | Right | Right |
| Time per photo | 11 to 18 s | 3.6 to 8.6 s |

That is 1 of 4 against 3 of 4. **Four photos are too few to give an accuracy figure.** A full estimate from a phone-size photo took 27 s.

Turning a search word into numbers takes the graphics card 0.01 to 0.02 s once the model is loaded. The rest of an Immich search was not timed.

Reading a yarn label takes about 4 s per photo (noted on 17 December).

## Backup check

On 27 December every copied photo file matched in size and date, and 388 random files matched in full. See [backups](storage.md#back-up-the-photos).

## Not measured

- Whether the memory is faulty. A Memtest86+ run was advised and no result is recorded.
- Battery life. No outage has run long enough.
- Sleeping, waking and shutting down in a real power cut.
- Restoring any backup.
- homeserver2 recovering from a restart with the media server installed.
- Electricity use and noise.
- How many people Jellyfin can serve at once.
- Accuracy of face recognition, pet tagging and label reading.
- Whether shop price estimates are good.
- What the Cloudflare tunnels still serve.
