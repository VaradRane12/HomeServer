#!/usr/bin/env python3
"""Rebuilds the pictures in docs/images.

  python3 scripts/make_images.py           # redraw from the saved data in docs/data
  python3 scripts/make_images.py --fetch   # first refresh cpu.csv from Prometheus (run on homeserver)

Only the Python standard library is used. crashes.csv comes from homeserver's kernel log, see docs/results.md.
"""
import csv, json, sys, time, urllib.parse, urllib.request
from datetime import datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG, DATA = ROOT / "docs/images", ROOT / "docs/data"
INK, INK2, GRID, BG = "#191919", "#666666", "#e4e4e4", "#ffffff"
COLOR = {"homeserver": "#257de0", "homeserver2": "#f47230"}
FONT = 'font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif"'


def svg(name, w, h, title, body):
    (IMG / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" {FONT}>\n'
        f'<title>{escape(title)}</title>\n<rect width="{w}" height="{h}" fill="{BG}"/>\n' + "\n".join(body) + "\n</svg>\n")
    print("wrote", name)


def txt(x, y, s, size=13, fill=INK, anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{escape(s)}</text>'


def fetch():
    end = int(time.time()) // 7200 * 7200
    q = '100*(1-avg by(host)(rate(node_cpu_seconds_total{mode="idle"}[30m])))'
    url = "http://localhost:9090/api/v1/query_range?" + urllib.parse.urlencode(
        {"query": q, "start": end - 14 * 86400, "end": end, "step": 7200})
    res = json.load(urllib.request.urlopen(url, timeout=50))["data"]["result"]
    rows = {}
    for s in res:
        for t, v in s["values"]:
            host = "homeserver2" if s["metric"]["host"] == "homeserver2" else "homeserver"   # its real name differs
            rows.setdefault(int(t), {})[host] = round(float(v), 1)
    with open(DATA / "cpu.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "homeserver", "homeserver2"])
        for t in sorted(rows):
            w.writerow([datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M"), rows[t].get("homeserver", ""), rows[t].get("homeserver2", "")])


def cpu_chart():
    rows = list(csv.DictReader(open(DATA / "cpu.csv")))
    W, H, L, R, T, B = 860, 340, 48, 120, 62, 40
    X = lambda i: L + i * (W - L - R) / (len(rows) - 1)
    Y = lambda v: T + (100 - v) * (H - T - B) / 100
    b = [txt(L, 26, "CPU use over 14 days", 16, weight=600),
         txt(L, 46, "Percent of all cores, 30-minute average, one point every 2 hours", 12, INK2)]
    for v in (0, 25, 50, 75, 100):
        b += [f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}"/>', txt(L - 8, Y(v) + 4, f"{v}%", 11, INK2, "end")]
    for i, r in enumerate(rows):
        d = datetime.strptime(r["time"], "%Y-%m-%d %H:%M")
        if d.hour in (0, 1) and d.day % 2 == 0:
            b.append(txt(X(i), H - 16, d.strftime("%d %b"), 11, INK2, "middle"))
    for h, c in COLOR.items():
        p, pen = "", "M"
        for i, r in enumerate(rows):
            if r[h] == "":
                pen = "M"
                continue
            p += f"{pen}{X(i):.1f} {Y(float(r[h])):.1f}"
            pen = "L"
        b.append(f'<path d="{p}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>')
        y = Y(float([r[h] for r in rows if r[h]][-1]))
        b += [f'<circle cx="{W-R+10}" cy="{y:.1f}" r="4" fill="{c}"/>', txt(W - R + 19, y + 4, h, 12)]
    svg("cpu-14-days.svg", W, H, "Line chart of CPU use on both servers over 14 days", b)


def crash_chart():
    rows = [(r["date"], int(r["crashes"])) for r in csv.DictReader(open(DATA / "crashes.csv"))]
    W, H, L, R, T, B = 860, 320, 40, 16, 62, 40
    top = 80
    step = (W - L - R) / len(rows)
    Y = lambda v: T + (top - v) * (H - T - B) / top
    b = [txt(L, 26, "Program crashes on homeserver, per day", 16, weight=600),
         txt(L, 46, "Segfaults and general protection faults in the kernel log since the 13 November reboot", 12, INK2)]
    for v in (0, 20, 40, 60, 80):
        b += [f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}"/>', txt(L - 8, Y(v) + 4, str(v), 11, INK2, "end")]
    peak = max(rows, key=lambda r: r[1])
    for i, (d, n) in enumerate(rows):
        x, w, y0 = L + i * step + 1, step - 2, Y(0)
        if n:
            y = Y(n); r = min(4, y0 - y, w / 2)
            b.append(f'<path d="M{x:.1f} {y0:.1f}V{y+r:.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}H{x+w-r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}V{y0:.1f}Z" fill="{COLOR["homeserver"]}"/>')
        if (d, n) == peak:
            b.append(txt(x + w / 2, Y(n) - 6, str(n), 12, anchor="middle", weight=600))
        if i % 7 == 0:
            b.append(txt(x + w / 2, H - 16, datetime.strptime(d, "%Y-%m-%d").strftime("%d %b"), 11, INK2, "middle"))
    svg("homeserver-crashes.svg", W, H, "Bar chart of program crashes per day on homeserver", b)


def tw(s, size):
    """Rough text width, enough to size a chip."""
    return sum(0.33 if c in "il.,:;|' jtfrI" else 0.86 if c in "mwMW" else 0.66 if c.isupper() else 0.55 for c in s) * size


THEMES = {
    "light": dict(bg="#ffffff", ink="#1f2328", ink2="#59636e", card="#ffffff", home="#f6f8fa", line="#d1d9e0", chip="#f6f8fa", homeserver="#0969da", hs2="#bc4c00", gate="#1a7f37"),
    "dark": dict(bg="#0d1117", ink="#f0f6fc", ink2="#9198a1", card="#0d1117", home="#151b23", line="#3d444d", chip="#212830", homeserver="#4493f8", hs2="#f0883e", gate="#3fb950"),
}


def network_map(theme):
    c = THEMES[theme]
    W, H = 1200, 720
    b = [f'<rect width="{W}" height="{H}" fill="{c["bg"]}"/>']
    T = lambda x, y, s, size=13, col="ink", anchor="start", weight=400: b.append(txt(x, y, s, size, c[col], anchor, weight))
    def box(x, y, w, h, col="line", fill="card", sw=1.5):
        b.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{c[fill]}" stroke="{c[col]}" stroke-width="{sw}"/>')
    def arrow(pts, col, dash=False, both=False):
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        extra = ' stroke-dasharray="6 5"' if dash else ""
        start = f' marker-start="url(#{col})"' if both else ""
        b.append(f'<path d="{d}" fill="none" stroke="{c[col]}" stroke-width="2"{extra} marker-end="url(#{col})"{start}/>')
    b.append("<defs>" + "".join(f'<marker id="{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c[k]}"/></marker>' for k in ("ink2", "gate", "homeserver", "hs2")) + "</defs>")

    box(40, 40, 230, 84); T(155, 76, "Visitors", 17, anchor="middle", weight=600); T(155, 100, "any browser, anywhere", 13, "ink2", "middle")
    box(410, 28, 380, 108, "gate", sw=2); T(600, 62, "Gateway", 18, anchor="middle", weight=600); T(600, 86, "Pangolin  ·  Traefik  ·  Gerbil  ·  Authentik", 13.5, anchor="middle"); T(600, 112, "small Arm server in Oracle Cloud, with backup sites", 13, "ink2", "middle")
    box(930, 40, 230, 84); T(1045, 76, "Our own devices", 17, anchor="middle", weight=600); T(1045, 100, "phones and laptops, away", 13, "ink2", "middle")
    box(20, 214, 1160, 486, fill="home")
    T(44, 246, "HOME NETWORK", 13, "ink2", weight=600); T(166, 246, "192.168.0.0/24, no open ports on the router", 13, "ink2")

    def server(x, w, name, role, spec, col, groups):
        box(x, 276, w, 404, col, sw=2)
        T(x + 22, 310, name, 20, col, weight=700); T(x + 22, 332, role, 13.5); T(x + 22, 351, spec, 12.5, "ink2")
        y = 384
        for g, items in groups:
            T(x + 22, y + 1, g, 12, "ink2", weight=600)
            cx = x + 104
            for s in items:
                cw = tw(s, 12.5) + 20
                if cx + cw > x + w - 14:
                    cx = x + 104; y += 32
                b.append(f'<rect x="{cx:.0f}" y="{y-16}" width="{cw:.0f}" height="25" rx="12.5" fill="{c["chip"]}" stroke="{c["line"]}"/>')
                b.append(txt(cx + cw / 2, y + 1, s, 12.5, c["ink"], "middle")); cx += cw + 7
            y += 42
    server(44, 510, "homeserver", "Storage, home apps, public sites, monitoring", "i3-6006U  ·  12 GB  ·  2 TB + 1 TB hard drives", "homeserver", [
        ("Apps", ["Immich", "OpenCloud", "Home Assistant", "Obsidian sync", "Paperless", "Yarn stash"]),
        ("Sites", ["Crochet shop", "Supabase", "Slipstream", "Portfolio"]),
        ("Network", ["Nginx Proxy Manager", "newt", "AdGuard Home"]),
        ("Watching", ["Grafana", "Prometheus", "Loki", "Alloy", "ntfy"]),
        ("Helpers", ["power-guard", "net-failover", "daily summary", "daily news"]),
    ])
    server(666, 490, "homeserver2", "Everything that wants a graphics card", "i5-12500H  ·  16 GB  ·  RTX 3050  ·  512 GB SSD", "hs2", [
        ("AI", ["Immich machine learning", "Ollama"]),
        ("Media", ["Jellyfin"]),
        ("Games", ["Minecraft", "world backups", "Discord bot"]),
        ("Desktop", ["Sunshine", "Xfce"]),
        ("Watching", ["exporters", "GPU exporter", "Alloy"]),
        ("Helpers", ["power-guard", "net-failover"]),
    ])
    arrow([(272, 82), (406, 82)], "ink2"); T(339, 72, "HTTPS", 12.5, "ink2", "middle")
    arrow([(500, 272), (500, 140)], "gate"); T(514, 178, "WireGuard tunnel", 13, "gate", weight=600); T(514, 197, "homeserver dials out, visitors come back through it", 12.5, "ink2")
    arrow([(1045, 126), (1045, 272)], "ink2", dash=True); T(1033, 178, "Tailscale", 13, "ink2", "end", 600); T(1033, 197, "straight to either server", 12.5, "ink2", "end")
    arrow([(558, 440), (662, 440)], "ink2", both=True); T(610, 428, "LAN", 12.5, "ink2", "middle", 600); T(610, 460, "photos, films", 11.5, "ink2", "middle"); T(610, 476, "logs, alerts", 11.5, "ink2", "middle")
    raw(f"network-{theme}.svg", W, H, "Network map: visitors reach homeserver through the gateway and a tunnel, own devices use Tailscale, and homeserver and homeserver2 share the home network", b)


def banner():
    c = THEMES["dark"]
    W, H = 1200, 300
    b = [f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d1117"/><stop offset="1" stop-color="#1b2735"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" rx="16" fill="url(#g)"/>']
    for x in range(40, W, 40):
        b.append(f'<path d="M{x} 0V{H}" stroke="#ffffff" stroke-opacity=".025"/>')
    for y in range(20, H, 40):
        b.append(f'<path d="M0 {y}H{W}" stroke="#ffffff" stroke-opacity=".025"/>')
    b += [txt(64, 132, "Home Server", 58, c["ink"], weight=700), txt(66, 174, "Two laptops and one small cloud server, running a", 20, c["ink2"]),
          txt(66, 201, "household's photos, files, films, sites and games.", 20, c["ink2"])]
    x = 66
    for s, k in (("homeserver", "homeserver"), ("homeserver2", "hs2"), ("gateway", "gate")):
        b += [f'<circle cx="{x+5}" cy="237" r="5" fill="{c[k]}"/>', txt(x + 17, 242, s, 15, c["ink"])]
        x += 17 + tw(s, 15) + 30
    def laptop(x, y, col, bars):
        o = [f'<rect x="{x}" y="{y}" width="150" height="96" rx="8" fill="#0d1117" stroke="{col}" stroke-width="2.5"/>',
             f'<path d="M{x-16} {y+104}H{x+166}L{x+156} {y+114}H{x-6}Z" fill="{col}" fill-opacity=".85"/>']
        for i, v in enumerate(bars):
            o.append(f'<rect x="{x+16+i*17}" y="{y+82-v}" width="10" height="{v}" rx="2" fill="{col}" fill-opacity="{0.45+0.08*(i%6):.2f}"/>')
        return o
    b += [f'<path d="M832 196V120Q832 104 848 104H898" fill="none" stroke="{c["gate"]}" stroke-width="2" stroke-dasharray="5 5"/>',
          f'<path d="M924 218H976" stroke="{c["ink2"]}" stroke-width="2" stroke-dasharray="3 5"/>']
    b += laptop(750, 162, c["homeserver"], [30, 44, 26, 58, 38, 50, 34]) + laptop(992, 162, c["hs2"], [10, 14, 62, 12, 20, 9, 15])
    b += [f'<path d="M918 118a22 22 0 0 1 4-43a32 32 0 0 1 60-6a25 25 0 0 1 12 49z" fill="#0d1117" stroke="{c["gate"]}" stroke-width="2.5"/>',
          f'<circle cx="945" cy="97" r="4" fill="{c["gate"]}"/><circle cx="960" cy="97" r="4" fill="{c["gate"]}" fill-opacity=".6"/><circle cx="975" cy="97" r="4" fill="{c["gate"]}" fill-opacity=".35"/>']
    raw("banner.svg", W, H, "Home Server: homeserver, homeserver2 and the gateway", b)


def raw(name, w, h, title, body):
    (IMG / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" {FONT}>\n<title>{escape(title)}</title>\n' + "\n".join(body) + "\n</svg>\n")
    print("wrote", name)


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    cpu_chart(); crash_chart(); banner(); network_map("light"); network_map("dark")
