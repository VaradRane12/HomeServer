"""net-failover: move a server onto the "phone-hotspot" hotspot when the home internet is down.

NetworkManager already switches Wi-Fi when the router dies completely, but not when
the router is up and the internet behind it is dead. This covers that case:

  HOME     internet checked every CHECK_EVERY s (ping 1.1.1.1 / 8.8.8.8 / 9.9.9.9)
           down FAIL_COUNT checks in a row + hotspot visible ->
             ethernet route made low-priority (cable stays up, so the LAN still works)
             Wi-Fi joins the hotspot, ntfy "switched to hotspot"
  HOTSPOT  home internet tested through the ethernet cable (ping -I <eth>)
           working BACK_COUNT checks in a row, or hotspot gone ->
             ethernet route back to normal, Wi-Fi back on home Wi-Fi, ntfy "back"

Talks to NetworkManager on the host over D-Bus (nmcli). Changes made with
`nmcli device modify` are temporary: a reboot always comes back to the normal setup.

Commands:  python3 net_failover.py          # run
           python3 net_failover.py status   # what it sees right now, changes nothing
"""
import os
import subprocess
import sys
import time
import urllib.request

HOST = os.environ.get("HOST", "server")
ETH = os.environ["ETH"]                       # e.g. enp44s0
WIFI = os.environ["WIFI"]                     # e.g. wlo1
HOME_WIFI = os.environ["HOME_WIFI"]           # NetworkManager connection name of the home Wi-Fi
HOTSPOT = os.environ.get("HOTSPOT", "phone-hotspot")
CHECK_EVERY = int(os.environ.get("CHECK_EVERY", "30"))
FAIL_COUNT = int(os.environ.get("FAIL_COUNT", "3"))
BACK_COUNT = int(os.environ.get("BACK_COUNT", "6"))
# "internet down" alert only after this many failed checks in a row (~5 min): short drops are ignored
ALERT_COUNT = int(os.environ.get("ALERT_COUNT", "10"))
# both servers sit behind the same router: only one of them needs to send down/back alerts
OUTAGE_ALERTS = os.environ.get("OUTAGE_ALERTS", "yes") == "yes"
NTFY_URL = os.environ.get("NTFY_URL", "")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
NTFY_TOKEN = os.environ.get("NTFY_TOKEN", "")
TARGETS = ["1.1.1.1", "8.8.8.8", "9.9.9.9"]
queue = []


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


def run(*cmd, timeout=40):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    err = "\n".join(l for l in r.stderr.splitlines() if "versions don't match" not in l)
    return r.returncode, (r.stdout + err).strip()


def online(iface=None):
    """True if any target answers (through `iface` if given, else the normal route)."""
    for t in TARGETS:
        cmd = ["ping", "-c1", "-W3", t] if not iface else ["ping", "-c1", "-W3", "-I", iface, t]
        if run(*cmd, timeout=10)[0] == 0:
            return True
    return False


def hotspot_ssid():
    rc, out = run("nmcli", "-g", "802-11-wireless.ssid", "con", "show", HOTSPOT)
    return out if rc == 0 else ""


def hotspot_visible(rescan=True):
    ssid = hotspot_ssid()
    rc, out = run("nmcli", "-t", "-f", "SSID", "dev", "wifi", "list", "ifname", WIFI,
                  "--rescan", "yes" if rescan else "no")
    return rc == 0 and bool(ssid) and ssid in out.splitlines()


def active_wifi():
    rc, out = run("nmcli", "-t", "-f", "NAME,DEVICE", "con", "show", "--active")
    for line in out.splitlines():
        name, _, dev = line.rpartition(":")
        if dev == WIFI:
            return name
    return ""


def eth_metric(value):
    """-1 = back to normal; a big number = only used if nothing else works."""
    run("nmcli", "dev", "modify", ETH, "ipv4.route-metric", str(value), "ipv6.route-metric", str(value))


def notify(title, msg, prio=4, tags="globe_with_meridians"):
    log("ALERT", title, "|", msg)
    queue.append((title, f"{msg}\n({time.strftime('%H:%M')})", prio, tags))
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


def to_hotspot():
    eth_metric(20000)
    rc, out = run("nmcli", "con", "up", HOTSPOT, "ifname", WIFI, timeout=60)
    if rc != 0:
        log("couldn't join hotspot:", out)
        eth_metric(-1)
        return False
    time.sleep(5)
    return True


def to_home():
    eth_metric(-1)
    rc, out = run("nmcli", "con", "up", HOME_WIFI, "ifname", WIFI, timeout=60)
    if rc != 0:
        log(f"couldn't rejoin {HOME_WIFI} (ethernet still works):", out)


def status():
    print(f"host {HOST}: eth {ETH}, wifi {WIFI} on '{active_wifi()}', home wifi '{HOME_WIFI}', "
          f"hotspot '{HOTSPOT}' (ssid {hotspot_ssid()!r})")
    print("internet (normal route):", online())
    print(f"internet via {ETH}:", online(ETH))
    print("hotspot visible:", hotspot_visible())


def main():
    log(f"net-failover on {HOST}: down {FAIL_COUNT}x{CHECK_EVERY}s -> '{HOTSPOT}', "
        f"home ok {BACK_COUNT}x -> back to '{HOME_WIFI}'")
    # after a container restart: if we're on the hotspot, carry on in that state
    on_hotspot = active_wifi() == HOTSPOT
    if on_hotspot:
        eth_metric(20000)
    fails = oks = good = 0
    alerted = False   # "internet down" already sent for this outage
    since = time.time()
    while True:
        if not on_hotspot:
            if online():
                fails = 0
                good += 1
                # flaky internet comes back for a moment all the time: only call the
                # outage over after BACK_COUNT good checks in a row (one message each way)
                if alerted and good >= BACK_COUNT:
                    alerted = False
                    notify(f"✅ {HOST}: internet back",
                           f"Home internet has worked for {BACK_COUNT * CHECK_EVERY // 60} min again.", 3, "white_check_mark")
            else:
                fails += 1
                good = 0
                log(f"internet down ({fails}/{FAIL_COUNT})")
                if fails >= FAIL_COUNT:
                    if hotspot_visible():
                        if to_hotspot() and online():
                            on_hotspot, oks, since = True, 0, time.time()
                            notify(f"📱 {HOST} on phone-hotspot",
                                   "Home internet is down, so it switched to the phone hotspot.")
                        else:
                            to_home()
                    elif not alerted and OUTAGE_ALERTS and fails >= ALERT_COUNT:
                        alerted = True
                        notify(f"🌐 {HOST}: internet down",
                               f"No internet at home for {fails * CHECK_EVERY // 60}+ min and the phone hotspot isn't on. "
                               "Turn on phone-hotspot and it'll switch automatically.", 4)
        else:
            gone = active_wifi() != HOTSPOT
            if online(ETH):
                oks += 1
            else:
                oks = 0
            if oks >= BACK_COUNT or gone:
                mins = int((time.time() - since) / 60)
                to_home()
                on_hotspot, fails = False, 0
                why = "Home internet works again" if not gone else "The hotspot went away"
                notify(f"🏠 {HOST} back on home internet",
                       f"{why}, so it switched back after {mins} min on the hotspot.", 3, "house")
        flush()
        time.sleep(CHECK_EVERY)


if __name__ == "__main__":
    status() if sys.argv[1:2] == ["status"] else main()
