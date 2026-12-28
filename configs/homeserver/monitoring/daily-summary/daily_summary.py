#!/usr/bin/env python3
"""Daily home-server summary, sent to ntfy (topic in .env).

Covers the last 24 h (or --hours N) of both servers:
power cuts (running on battery), reboots and crashes, downtime, load,
temperatures, drives, containers that restarted or stopped, error logs and SSH logins.

  python3 daily_summary.py            # send it
  python3 daily_summary.py --dry-run  # print it instead
Runs from cron every morning (see `crontab -l`).
"""
from __future__ import annotations

import argparse
import json
import re
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

PROM = "http://localhost:9090"
LOKI = "http://localhost:3100"
GRAFANA = "http://192.168.0.107:3010/d/home-servers-overview/home-servers"
HOSTS = ["homeserver", "homeserver2"]
NET = 'device!~"lo|veth.*|docker.*|br-.*|tailscale.*"'
ERR = r'(?i)(error|exception|fatal|panic|traceback|failed)'
# Lines matching these are not counted as errors (known harmless noise).
NOISE = [
    r"(?i)level=\"?(info|debug|warn|warning)\b",        # logfmt lines that aren't errors
    r"(?i)\"level\":\"(info|debug|warn|warning)\"",      # JSON logs
    r"\bWARN(ING)?\b|\b(INFO|DEBUG|LOG)\b",               # Nest/Python/etc. lines tagged non-error
    r"^[IW]\d{4} ",                                       # glog info/warning (cAdvisor)
    r"negative structured metadata bytes received",      # Loki 3.5 noise
    r"timestamp too old|Failed to create existing container",
    r"(?i)\b(0|no) errors?\b",
]
NTFY_LIMIT = 3900  # ntfy rejects messages over 4096 bytes without an attachment cache


# ---------------------------------------------------------------- helpers
def env():
    """ntfy settings: from the container environment, else ../.env when run by hand."""
    import os
    out = {k: os.environ[k] for k in ("NTFY_URL", "NTFY_TOPIC", "NTFY_TOKEN") if k in os.environ}
    f = Path(__file__).resolve().parent.parent / ".env"
    if len(out) < 3 and f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                out.setdefault(k.strip(), v.strip().strip('"'))
    return out


def get(url, params):
    with urllib.request.urlopen(f"{url}?{urllib.parse.urlencode(params)}", timeout=60) as r:
        return json.load(r)["data"]


def prom(q, at):
    return get(f"{PROM}/api/v1/query", {"query": q, "time": at})["result"]


def prom_range(q, start, end, step=60):
    return get(f"{PROM}/api/v1/query_range", {"query": q, "start": start, "end": end, "step": step})["result"]


def by_host(q, at, key="host"):
    return {r["metric"].get(key): float(r["value"][1]) for r in prom(q, at)}


def loki_count(q, start, end):
    return get(f"{LOKI}/loki/api/v1/query", {"query": q, "time": end * 10**9})["result"]


def loki_lines(q, start, end, limit=3000):
    res = get(f"{LOKI}/loki/api/v1/query_range",
              {"query": q, "start": start * 10**9, "end": end * 10**9, "limit": limit, "direction": "backward"})
    return res["result"]


def hm(ts):
    return datetime.fromtimestamp(ts).strftime("%H:%M")


def day_hm(ts, end):
    d = datetime.fromtimestamp(ts)
    return d.strftime("%H:%M") if d.date() == datetime.fromtimestamp(end).date() else d.strftime("%a %H:%M")


def dur(sec):
    sec = int(sec)
    if sec < 3600:
        return f"{max(1, sec // 60)} min"
    if sec >= 2 * 86400:
        return f"{sec // 86400} days {sec % 86400 // 3600} h"
    return f"{sec // 3600} h {sec % 3600 // 60} min"


def size(b):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(b) < 1024 or unit == "TB":
            return f"{b:.1f} {unit}" if unit not in ("B", "KB") else f"{b:.0f} {unit}"
        b /= 1024


def periods(series, start, end, step, bad):
    """Return [(from, to)] where the series was `bad` or had no data at all."""
    pts = {int(float(t)): float(v) for t, v in series}
    out, cur = [], None
    t = start - start % step + step
    while t <= end:
        v = pts.get(t)
        if v is None or bad(v):
            cur = cur or t
        elif cur:
            out.append((cur, t)); cur = None
        t += step
    if cur:
        out.append((cur, end))
    return [p for p in out if p[1] - p[0] >= 2 * step]


SSH_HOSTS = {"homeserver": None, "homeserver2": "homeserver2@HS2_TAILSCALE_IP"}  # None = this machine
SSH_KEY = "/ssh/key"  # mounted into the container; outside it, ~/.ssh/config is used
CLEAN = re.compile(r"Reached target (reboot|poweroff|halt|kexec|shutdown)\.target|systemd-shutdown|System is (rebooting|powering down)")


def journal(host, args):
    import subprocess
    cmd = ["journalctl", "--no-pager", *args]
    if SSH_HOSTS.get(host):
        opts = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]
        if Path(SSH_KEY).exists():
            opts += ["-i", SSH_KEY, "-o", "StrictHostKeyChecking=accept-new",
                     "-o", "UserKnownHostsFile=/state/known_hosts"]
            target = SSH_HOSTS[host]
        else:
            target = host
        cmd = ["ssh", *opts, target, " ".join(cmd)]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=True).stdout


def sleeps(host, since):
    """[(fell_asleep, woke_up)] from the kernel log (power-guard's battery-saving sleeps)."""
    out, entry = [], None
    txt = journal(host, ["-k", "--since", f"@{int(since)}", "-g", "'PM: suspend (entry|exit)'", "-o", "short-unix"])
    for line in txt.splitlines():
        try:
            ts = float(line.split()[0])
        except (ValueError, IndexError):
            continue
        if "suspend entry" in line:
            entry = ts
        elif "suspend exit" in line and entry:
            out.append((entry, ts)); entry = None
    return [s for s in out if s[1] - s[0] > 60]


def boot_history(host, since):
    """[(went_down, came_back, was_clean)] for every boot that started after `since`."""
    boots = json.loads(journal(host, ["--list-boots", "-o", "json"]))
    out = []
    for prev, cur in zip(boots, boots[1:]):
        came_back = cur["first_entry"] / 1e6
        if came_back < since:
            continue
        tail = journal(host, ["-b", prev["boot_id"], "-n", "300", "-o", "cat"])
        out.append((prev["last_entry"] / 1e6, came_back, bool(CLEAN.search(tail))))
    return out


def normalise(line):
    """Collapse numbers, ids and timestamps so repeats of one error group together."""
    line = re.sub(r"\x1b\[[0-9;]*m", "", line)
    line = re.sub(r"^\S*\d{4}-\d\d-\d\d[T ][\d:.,]+\S*\s*", "", line.strip())
    line = re.sub(r"\b[0-9a-f]{8,}\b|\b\d+(\.\d+)?\b", "#", line)
    return line[:110]


# ---------------------------------------------------------------- report
def build(hours):
    end = int(time.time()) // 60 * 60  # whole minutes, so range queries line up with periods()
    start = end - hours * 3600
    rng = f"{hours}h"
    issues, lines = [], []
    add = lines.append

    # ---- power, reboots, downtime
    add("**⚡ Power & uptime**")
    battery = {r["metric"]["host"]: r["values"] for r in
               prom_range('node_power_supply_online{power_supply=~"ADP0|ACAD|charger"}', start, end)}
    capacity = {r["metric"]["host"]: r["values"] for r in
                prom_range('node_power_supply_capacity{power_supply=~"BAT.*|battery"}', start, end)}
    up = {r["metric"]["host"]: r["values"] for r in prom_range('up{job="node"}', start, end)}
    # Prometheus runs on homeserver: a gap in homeserver's series means homeserver (and the monitoring) was off.
    # Ignore the time before Prometheus had any data at all.
    first = min((float(v[0][0]) for v in up.values() if v), default=end)
    first = int(first) // 60 * 60
    homeserver_gaps = periods(up.get("homeserver", []), max(start, first), end, 60, lambda v: v == 0)

    for h in HOSTS:
        notes = []
        cuts = periods(battery.get(h, []), start, end, 60, lambda v: v == 0)
        cuts = [c for c in cuts if any(float(v) == 0 for t, v in battery.get(h, []) if c[0] <= int(float(t)) < c[1])]
        for a, b in cuts:
            low = [float(v) for t, v in capacity.get(h, []) if a <= int(float(t)) <= b]
            bat = f", battery down to {min(low):.0f}%" if low else ""
            notes.append(f"🔌 power cut {day_hm(a, end)}–{hm(b)} ({dur(b - a)} on battery{bat})")
        if cuts:
            issues.append(f"{h}: {len(cuts)} power cut(s)")

        try:
            for off, on, clean in boot_history(h, start):
                gap = f", off {dur(on - off)}" if on - off > 120 else ""
                if clean:
                    notes.append(f"🔄 restarted {day_hm(off, end)} → back {hm(on)} (clean shutdown{gap})")
                else:
                    notes.append(f"💥 **sudden shutdown** around {day_hm(off, end)} → back {hm(on)}{gap} "
                                 "(no clean shutdown: crash or power ran out)")
                    issues.append(f"{h}: sudden shutdown")
        except Exception as ex:
            notes.append(f"❓ couldn't read boot history ({ex.__class__.__name__})")
        try:
            naps = sleeps(h, start)
        except Exception:
            naps = []
        if naps:
            notes.append(f"😴 slept {len(naps)}× to save battery, {dur(sum(b - a for a, b in naps))} in total "
                         f"({day_hm(naps[0][0], end)}–{hm(naps[-1][1])})")

        down = periods(up.get(h, []), max(start, int(first)), end, 60, lambda v: v == 0)
        if h == "homeserver":
            down = homeserver_gaps
        else:  # while homeserver was off we can't tell anything about the others
            down = [d for d in down if not any(a <= d[0] < b for a, b in homeserver_gaps)]
        # time spent asleep isn't an outage (give a few minutes either side for waking up)
        down = [d for d in down if not any(a - 300 <= d[0] and d[1] <= b + 300 for a, b in naps)]
        for a, b in down:
            notes.append(f"🔴 offline/unreachable {day_hm(a, end)}–{hm(b)} ({dur(b - a)})")
        if down:
            issues.append(f"{h}: offline {dur(sum(b - a for a, b in down))}")
        uptime = by_host("time() - node_boot_time_seconds", end).get(h)
        state = "✅" if not notes else "⚠️"
        add(f"- {state} **{h}**: up {dur(uptime) if uptime else '?'}"
            + ("" if notes else ", no power cuts or restarts"))
        for n in notes:
            add(f"  - {n}")

    # ---- load and temperatures
    add("\n**📈 Activity (avg / peak)**")
    cpu = f'100 * (1 - avg by (host) (rate(node_cpu_seconds_total{{mode="idle"}}[5m])))'
    mem = '100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)'
    stats = {
        "cpu_avg": by_host(f"avg_over_time(({cpu})[{rng}:5m])", end),
        "cpu_max": by_host(f"max_over_time(({cpu})[{rng}:5m])", end),
        "mem_max": by_host(f"max_over_time(({mem})[{rng}:5m])", end),
        "temp": by_host(f'max_over_time(max by (host) (node_hwmon_temp_celsius{{chip="platform_coretemp_0"}})[{rng}:1m])', end),
        "rx": by_host(f"sum by (host) (increase(node_network_receive_bytes_total{{{NET}}}[{rng}]))", end),
        "tx": by_host(f"sum by (host) (increase(node_network_transmit_bytes_total{{{NET}}}[{rng}]))", end),
    }
    for h in HOSTS:
        g = lambda k: stats[k].get(h)
        if g("cpu_avg") is None:
            add(f"- **{h}**: no data"); continue
        t = g("temp") or 0
        hot = " 🔥" if t >= 85 else ""
        if t >= 85:
            issues.append(f"{h}: CPU hit {t:.0f}°C")
        add(f"- **{h}**: CPU {g('cpu_avg'):.0f}% / {g('cpu_max'):.0f}%, RAM peak {g('mem_max'):.0f}%, "
            f"CPU temp peak {t:.0f}°C{hot}, network ↓{size(g('rx') or 0)} ↑{size(g('tx') or 0)}")
    gpu = prom(f"avg_over_time(nvidia_smi_utilization_gpu_ratio[{rng}])", end)
    if gpu:
        gmax = by_host(f"max_over_time(nvidia_smi_utilization_gpu_ratio[{rng}])", end)
        gt = by_host(f"max_over_time(nvidia_smi_temperature_gpu[{rng}])", end)
        vr = by_host(f"max_over_time(nvidia_smi_memory_used_bytes[{rng}])", end)
        for r in gpu:
            h = r["metric"]["host"]
            add(f"- **GPU** ({h}): {100 * float(r['value'][1]):.0f}% / {100 * gmax.get(h, 0):.0f}%, "
                f"VRAM peak {size(vr.get(h, 0))}, temp peak {gt.get(h, 0):.0f}°C")
    else:
        add("- **GPU**: no data (exporter down?)")
        issues.append("GPU stats missing")

    # ---- drives
    add("\n**💾 Drives**")
    J = " * on (host, device) group_left (model_name) smartctl_device"
    health = prom(f"max by (host, device) (smartctl_device_smart_status){J}", end)
    temps = {(r["metric"]["host"], r["metric"]["device"]): float(r["value"][1]) for r in
             prom(f'max by (host, device) (max_over_time(smartctl_device_temperature{{temperature_type="current"}}[{rng}]))', end)}
    life = {(r["metric"]["host"], r["metric"]["device"]): 100 - float(r["value"][1]) for r in
            prom("max by (host, device) (smartctl_device_percentage_used)", end)}
    bad_q = 'max by (host, device) (smartctl_device_attribute{attribute_name=~"Reallocated_Sector_Ct|Current_Pending_Sector|Offline_Uncorrectable",attribute_value_type="raw"})'
    bad_now = {(r["metric"]["host"], r["metric"]["device"]): float(r["value"][1]) for r in prom(bad_q, end)}
    bad_then = {(r["metric"]["host"], r["metric"]["device"]): float(r["value"][1]) for r in prom(bad_q, start)}
    media = {(r["metric"]["host"], r["metric"]["device"]): float(r["value"][1]) for r in
             prom("max by (host, device) (smartctl_device_media_errors)", end)}
    for r in sorted(health, key=lambda r: (r["metric"]["host"], r["metric"]["device"])):
        k = (r["metric"]["host"], r["metric"]["device"])
        ok = float(r["value"][1]) == 1
        bits = ["✅ healthy" if ok else "❌ **SMART FAILING**"]
        if not ok:
            issues.append(f"{k[0]} {k[1]} SMART failing")
        if k in life:
            bits.append(f"{life[k]:.0f}% life left")
        b = bad_now.get(k, 0) + media.get(k, 0)
        if b:
            grew = b - bad_then.get(k, b)
            bits.append(f"⚠️ {b:.0f} bad/pending sectors" + (f" (+{grew:.0f} today)" if grew > 0 else ""))
            if grew > 0:
                issues.append(f"{k[0]} {k[1]} bad sectors growing")
        if k in temps:
            bits.append(f"peak {temps[k]:.0f}°C")
        add(f"- {k[0]} {k[1]} ({r['metric'].get('model_name', '?')}): " + ", ".join(bits))
    fs = 'fstype=~"ext4|xfs|btrfs|zfs",mountpoint!~"/boot.*"'
    used = prom(f"100 * (1 - node_filesystem_avail_bytes{{{fs}}} / node_filesystem_size_bytes{{{fs}}})", end)
    grow = {(r["metric"]["host"], r["metric"]["mountpoint"]): -float(r["value"][1]) for r in
            prom(f"delta(node_filesystem_avail_bytes{{{fs}}}[{rng}])", end)}
    space = []
    for r in sorted(used, key=lambda r: (r["metric"]["host"], r["metric"]["mountpoint"])):
        k = (r["metric"]["host"], r["metric"]["mountpoint"])
        p = float(r["value"][1])
        g = grow.get(k, 0)
        warn = " ⚠️" if p >= 85 else ""
        if p >= 85:
            issues.append(f"{k[0]} {k[1]} {p:.0f}% full")
        space.append(f"{k[0]} `{k[1]}` {p:.0f}%{warn}" + (f" (+{size(g)})" if abs(g) > 100 * 2**20 else ""))
    add("- Space used: " + ", ".join(space))

    # ---- containers
    add("\n**🐳 Containers**")
    running = Counter(r["metric"]["host"] for r in prom('container_start_time_seconds{name!=""}', end))
    add("- Running: " + ", ".join(f"{h} {running.get(h, 0)}" for h in HOSTS))
    restarts = prom(f'changes(container_start_time_seconds{{name!=""}}[{rng}]) > 0', end)
    if restarts:
        add("- 🔁 Restarted: " + ", ".join(f"{r['metric']['name']} ({r['metric']['host']}, {float(r['value'][1]):.0f}×)"
                                           for r in sorted(restarts, key=lambda r: -float(r["value"][1]))))
    gone = prom(f'group by (host, name) (max_over_time(container_start_time_seconds{{name!=""}}[{rng}])) '
                f'unless group by (host, name) (container_start_time_seconds{{name!=""}})', end)
    if gone:
        add("- ⛔ **Stopped and not back**: " + ", ".join(f"{r['metric']['name']} ({r['metric']['host']})" for r in gone))
        issues.append(f"{len(gone)} container(s) stopped")
    top_cpu = prom(f'topk(3, avg_over_time(sum by (host, name) (rate(container_cpu_usage_seconds_total{{name!=""}}[5m]))[{rng}:5m]))', end)
    add("- Busiest (avg CPU): " + ", ".join(f"{r['metric']['name']} {100 * float(r['value'][1]):.0f}%" for r in
                                             sorted(top_cpu, key=lambda r: -float(r["value"][1]))))
    top_mem = prom(f'topk(3, max_over_time(sum by (host, name) (container_memory_working_set_bytes{{name!=""}})[{rng}:5m]))', end)
    add("- Most memory (peak): " + ", ".join(f"{r['metric']['name']} {size(float(r['value'][1]))}" for r in
                                              sorted(top_mem, key=lambda r: -float(r["value"][1]))))

    # ---- logins
    ssh = loki_lines('{source="journal", unit=~"ssh.service|sshd.service"} |~ "Accepted|Failed password|Invalid user"', start, end, 2000)
    ok, bad = Counter(), Counter()
    for s in ssh:
        for _, line in s["values"]:
            m = re.search(r"for (?:invalid user )?(\S+) from (\S+)", line)
            who = f"{m.group(1)}@{m.group(2)}" if m else "?"
            (ok if "Accepted" in line else bad)[f"{who} → {s['stream'].get('host')}"] += 1
    add("\n**🔑 SSH logins**")
    add("- " + (", ".join(f"{k} ×{v}" for k, v in ok.most_common(5)) if ok else "none"))
    if bad:
        add(f"- ⚠️ {sum(bad.values())} failed attempts: " + ", ".join(f"{k} ×{v}" for k, v in bad.most_common(3)))
        issues.append(f"{sum(bad.values())} failed SSH logins")

    # ---- errors in logs
    add("\n**🧾 Errors in logs**")
    noise = "".join(f" !~ `{n}`" for n in NOISE)
    err_streams = loki_lines(f'{{source="docker"}} |~ `{ERR}`{noise}', start, end, 5000)
    per = defaultdict(Counter)
    for s in err_streams:
        c = f"{s['stream'].get('container')} ({s['stream'].get('host')})"
        for _, line in s["values"]:
            per[c][normalise(line)] += 1
    jr = loki_lines('{source="journal", level=~"emerg|alert|crit|err"}' + noise, start, end, 3000)
    for s in jr:
        c = f"system: {s['stream'].get('unit') or 'kernel/other'} ({s['stream'].get('host')})"
        for _, line in s["values"]:
            per[c][normalise(line)] += 1
    if not per:
        add("- ✅ No errors")
    else:
        total = sum(sum(c.values()) for c in per.values())
        add(f"- {total} error lines from {len(per)} sources (full logs in Grafana):")
        for i, (src, cnt) in enumerate(sorted(per.items(), key=lambda kv: -sum(kv[1].values()))[:8]):
            add(f"  - **{src}**: {sum(cnt.values())}")
            for msg, n in cnt.most_common(2 if i < 3 else 1):
                add(f"    - `{msg.replace('`', '')}`" + (f" ×{n}" if n > 1 else ""))
        if len(per) > 8:
            add(f"  - …and {len(per) - 8} more sources")

    title = datetime.fromtimestamp(end).strftime("Servers %a %d %b")
    head = (f"⚠️ {len(issues)} thing(s) to look at: " + "; ".join(issues)) if issues else "✅ All good"
    body = head + "\n\n" + "\n".join(lines)
    if len(body.encode()) > NTFY_LIMIT:
        body = body.encode()[:NTFY_LIMIT - 40].decode(errors="ignore").rsplit("\n", 1)[0] + "\n\n…(cut short, see Grafana)"
    return title, body, bool(issues)


def send(title, body, has_issues):
    e = env()
    req = urllib.request.Request(f"{e['NTFY_URL']}/{e['NTFY_TOPIC']}", body.encode(), method="POST", headers={
        "Authorization": f"Bearer {e['NTFY_TOKEN']}",
        "Title": title.encode("utf-8").decode("latin-1"),
        "Markdown": "yes",
        "Priority": "4" if has_issues else "2",
        "Tags": "warning" if has_issues else "white_check_mark",
        "Click": GRAFANA,
        "Actions": f"view, Open Grafana, {GRAFANA}",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=int, default=24)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--daily-at", metavar="HH:MM", help="stay running and send every day at this time")
    a = ap.parse_args()
    if a.daily_at:
        hh, mm = map(int, a.daily_at.split(":"))
        print(f"daily-summary: sending every day at {a.daily_at}", flush=True)
        while True:
            now = datetime.now()
            nxt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if nxt <= now:
                nxt = nxt.fromtimestamp(nxt.timestamp() + 86400)
            time.sleep(max(1, (nxt - datetime.now()).total_seconds()))
            run_once(a.hours, False)
            print(datetime.now().strftime("%Y-%m-%d %H:%M"), "sent", flush=True)
            time.sleep(61)
    run_once(a.hours, a.dry_run)


def run_once(hours, dry_run):
    try:
        title, body, bad = build(hours)
    except Exception as ex:  # still tell the phone something is wrong
        if dry_run:
            raise
        title, body, bad = "Server summary failed", f"The daily summary script crashed: `{ex!r}`\n\nIs Prometheus/Loki on homeserver up?", True
    if dry_run:
        print(title, "\n", body, f"\n\n[{len(body.encode())} bytes]")
    else:
        send(title, body, bad)


if __name__ == "__main__":
    main()
