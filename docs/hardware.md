# Hardware

Two ordinary laptops, a rented server, and the bits around them.

## The two laptops

| | homeserver | homeserver2 |
|---|---|---|
| Model | Lenovo ideapad 320-15ISK | ASUS TUF Gaming F15 FX507ZC4 |
| Processor | Intel i3-6006U, 2 cores, 4 threads, 2.0 GHz | Intel i5-12500H, 12 cores, 16 threads |
| Memory | 12 GB (11 usable) | 16 GB (14 usable) |
| Swap (drive space used when memory is full) | 3.6 GB | 4 GB |
| Graphics | Built in, plus an old GeForce 920MX that is not used | RTX 3050 Laptop, 4 GB, driver 595.112 |
| Drive 1 | Seagate ST2000LM007, 2 TB hard drive | Intel SSDPEKNU512GZ, 512 GB solid state |
| Drive 2 | Seagate ST1000LM035, 1 TB hard drive | None |
| Cable network | 100 Mb/s in use | 100 Mb/s in use |
| System | Ubuntu 24.04.5, kernel 7.0.0-43 | Ubuntu 26.04.1, kernel 7.0.0-44 |
| Docker | 29.10.1 | 29.9.3 |
| Desktop | Installed, rarely used | Xfce, with a dummy HDMI plug as its screen |

Both laptops' own network ports support 1,000 Mb/s. The router limits them to 100.

## Things worth knowing

- **homeserver's 2 TB drive is slow at long writes.** It uses overlapping tracks (SMR), a design known to stall during heavy writing. On 9 November the system froze on it for over two minutes. The system, Docker and swap are all on it.
- **The batteries are the backup power supply.** Neither has been run down to see how long it lasts. The router has no backup, so home internet stops with the mains.
- **homeserver2 can run hot.** Its processor touched 99 °C once in the last week of December (measured). At light load on 26 December its fans ran at 4,500 to 4,800 rpm.

## Other equipment

| Item | Role |
|---|---|
| TP-Link router, `192.168.0.1` | Home network, 100 Mb/s ports |
| Phone with a hotspot | Backup internet, turned on by hand |
| 1 TB USB drive "Karu" (exFAT) | Photo backup, kept at another place. It also holds unrelated files |
| Rented server | Oracle Cloud, 2 Arm cores, 12 GB memory, 45 GB drive. Runs Pangolin and Authentik. See [gateway](gateway.md) |

A second ASUS laptop (X542 family) was considered as a replacement for homeserver on 26 December and set aside. It has an unexplained power fault, 4 GB of memory and no drive.

## Upgrades that would help most

These are recommendations, not plans.

| Upgrade | What it would fix |
|---|---|
| Test, then replace, homeserver's memory | The random crashes |
| A solid-state drive for homeserver's system | 15-minute restarts and freezes |
| A gigabit switch between the servers | Large copies slowing film playback |
| A small battery backup for the router | Losing internet and alerts in a power cut |
