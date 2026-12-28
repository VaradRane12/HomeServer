"""power-guard: keeps a laptop server safe through power cuts.

Runs in a container on each laptop and only looks at that laptop's own charger
and battery, so it keeps working when the router and LAN are dead.

  on charger ............ nothing to do
  charger lost .......... ntfy "Power cut"
  battery <= SLEEP_AT ... ntfy "Going to sleep", then sleep (suspend) with a
                          wake-up alarm every WAKE_EVERY_MIN minutes
  each wake-up .......... charger back? stay awake + ntfy "Power back"
                          still on battery? sleep again
                          battery <= SHUTDOWN_AT? clean shutdown, so it never dies mid-write
Sleep and shutdown go through systemd-logind on the host (D-Bus), so the
normal sleep hooks run (e.g. the NVIDIA driver's suspend service).
Alerts that can't be sent (network down) are queued and retried.

Also writes power.prom for node-exporter's textfile collector if TEXTFILE_DIR is set.

Commands:  python3 power_guard.py               # run the guard
           python3 power_guard.py test-sleep 60  # sleep now, wake after 60 s
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HOST = os.environ.get("HOST", "server")
SLEEP_AT = int(os.environ.get("SLEEP_AT", "30"))
SHUTDOWN_AT = int(os.environ.get("SHUTDOWN_AT", "8"))
WAKE_EVERY = int(os.environ.get("WAKE_EVERY_MIN", "15")) * 60
CHECK_EVERY = 20
DRY_RUN = os.environ.get("DRY_RUN") == "1"
NTFY_URL = os.environ.get("NTFY_URL", "")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
NTFY_TOKEN = os.environ.get("NTFY_TOKEN", "")
TEXTFILE_DIR = os.environ.get("TEXTFILE_DIR")
PS = Path("/sys/class/power_supply")
RTC = Path("/sys/class/rtc/rtc0/wakealarm")

queue = []


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


def read(p):
    try:
        return p.read_text().strip()
    except OSError:
        return ""


def power():
    """(charger_online, battery_percent or None)."""
    online, batt = False, []
    for d in PS.iterdir():
        typ, scope = read(d / "type"), read(d / "scope")
        if scope == "Device":  # gamepads, mice, ...
            continue
        if typ in ("Mains", "USB", "USB_C", "USB_PD") and read(d / "online") == "1":
            online = True
        if typ == "Battery" and read(d / "capacity"):
            batt.append(int(read(d / "capacity")))
    return online, (min(batt) if batt else None)


def notify(title, msg, priority=4, tags="electric_plug"):
    log("ALERT", title, "|", msg)
    queue.append((title, f"{msg}\n({time.strftime('%H:%M')})", priority, tags))
    flush()


def flush():
    while queue and NTFY_URL:
        title, msg, prio, tags = queue[0]
        req = urllib.request.Request(f"{NTFY_URL}/{NTFY_TOPIC}", msg.encode(), method="POST", headers={
            "Authorization": f"Bearer {NTFY_TOKEN}", "Title": title.encode().decode("latin-1"),
            "Priority": str(prio), "Tags": tags})
        try:
            urllib.request.urlopen(req, timeout=8).read()
            queue.pop(0)
        except Exception as e:
            log("ntfy not reachable, will retry:", e.__class__.__name__)
            return


def logind(method, *args):
    cmd = ["dbus-send", "--system", "--print-reply", "--dest=org.freedesktop.login1",
           "/org/freedesktop/login1", f"org.freedesktop.login1.Manager.{method}", *args]
    if DRY_RUN:
        log("DRY_RUN, would call:", " ".join(cmd)); return
    subprocess.run(cmd, check=True, capture_output=True, timeout=30)


def sleep_for(seconds):
    """Suspend the host and come back after `seconds` (or earlier if woken)."""
    if not DRY_RUN:
        RTC.write_text("0")
        RTC.write_text(f"+{seconds}")
    log(f"sleeping, alarm in {seconds}s")
    before = time.time()
    logind("Suspend", "boolean:false")
    # Suspend() returns straight away; wait until the clock jumps (we slept and woke)
    # or we've waited long enough that the sleep clearly didn't happen.
    for _ in range(60):
        t = time.time()
        time.sleep(2)
        if time.time() - t > 10:
            break
    log(f"awake again after {time.time() - before:.0f}s")
    time.sleep(30)  # let Wi-Fi/LAN come back before checking and sending alerts


def write_metrics(online, batt):
    if not TEXTFILE_DIR:
        return
    out = Path(TEXTFILE_DIR) / "power.prom"
    lines = [f'node_power_supply_online{{power_supply="charger"}} {int(online)}']
    if batt is not None:
        lines.append(f'node_power_supply_capacity{{power_supply="battery"}} {batt}')
    tmp = out.with_suffix(".tmp")
    tmp.write_text("\n".join(lines) + "\n")
    tmp.rename(out)


def dur(s):
    s = int(s)
    return f"{s // 60} min" if s < 3600 else f"{s // 3600} h {s % 3600 // 60} min"


def main():
    log(f"power-guard on {HOST}: sleep at {SLEEP_AT}%, shut down at {SHUTDOWN_AT}%, "
        f"wake every {WAKE_EVERY // 60} min{' (DRY RUN)' if DRY_RUN else ''}")
    cut_since, warned_half, slept = None, False, False
    while True:
        online, batt = power()
        write_metrics(online, batt)
        b = f"{batt}%" if batt is not None else "?"
        if online:
            if cut_since:
                extra = " It slept to save battery and is awake again." if slept else ""
                notify(f"✅ Power back: {HOST}", f"Charging again after {dur(time.time() - cut_since)}. "
                       f"Battery {b}.{extra}", 3, "electric_plug,white_check_mark")
                cut_since, warned_half, slept = None, False, False
        else:
            if not cut_since:
                cut_since = time.time()
                notify(f"🔌 Power cut: {HOST} on battery",
                       f"{HOST} lost charger power. Battery {b}. It will sleep at {SLEEP_AT}%.", 5, "electric_plug,warning")
            if batt is not None and batt <= 50 and not warned_half and batt > SLEEP_AT:
                warned_half = True
                notify(f"🪫 {HOST} battery {b}", f"Still no power after {dur(time.time() - cut_since)}.", 4, "battery")
            if batt is not None and batt <= SHUTDOWN_AT:
                notify(f"⛔ {HOST} shutting down", f"Battery {b} after {dur(time.time() - cut_since)} without power. "
                       "Shutting down cleanly. Press the power button once power is back.", 5, "warning")
                time.sleep(10)
                logind("PowerOff", "boolean:false")
                time.sleep(600)
            elif batt is not None and batt <= SLEEP_AT:
                if not slept:
                    notify(f"😴 {HOST} going to sleep", f"Battery {b} after {dur(time.time() - cut_since)} without power. "
                           f"Sleeping, and checking every {WAKE_EVERY // 60} min for power to come back.", 4, "zzz")
                    time.sleep(5)
                slept = True
                sleep_for(WAKE_EVERY)
                continue
        flush()
        time.sleep(CHECK_EVERY)


if __name__ == "__main__":
    if sys.argv[1:2] == ["test-sleep"]:
        secs = int(sys.argv[2]) if len(sys.argv) > 2 else 60
        log("test: charger/battery now", power())
        sleep_for(secs)
        log("test: back, charger/battery now", power())
    else:
        main()
