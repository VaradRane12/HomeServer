"""daily-news: a short morning tech digest on ntfy.

Every morning it:
  1. reads a few tech RSS feeds (Hacker News front page + news sites, see FEEDS),
  2. keeps the last 24 h, the most-upvoted Hacker News posts first,
  3. asks Ollama on homeserver2 for a one-line "what is this" for each story
     (falls back to the feed's own blurb if Ollama is off),
  4. sends one ntfy message: bold headline, one line, link.

Usage:  python3 daily_news.py --dry-run          # print, don't send
        python3 daily_news.py                    # send now
        python3 daily_news.py --daily-at 07:30   # stay running, send every day at 07:30
"""
import argparse
import html
import json
import os
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

# (name, url, how many stories at most)
FEEDS = [
    ("Hacker News", "https://hnrss.org/frontpage?points=100", 4),
    ("The Verge", "https://www.theverge.com/rss/index.xml", 2),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", 2),
    ("TechCrunch", "https://techcrunch.com/feed/", 2),
    ("Engadget", "https://www.engadget.com/rss.xml", 1),
]
OLLAMA = os.environ.get("OLLAMA_URL", "http://HS2_TAILSCALE_IP:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:latest")
NTFY_URL = os.environ.get("NTFY_URL", "http://localhost:2211")
NTFY_TOPIC = os.environ.get("NEWS_TOPIC", "daily-news")
NTFY_TOKEN = os.environ.get("NTFY_TOKEN", "")
UA = {"User-Agent": "Mozilla/5.0 (home-server daily-news)"}
MAX_BYTES = 3900  # ntfy message limit is 4096


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


def get(url, timeout=15):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def text(s):
    """HTML -> plain text, one line."""
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def parse_feed(name, url):
    """Items as dicts: title, link, blurb, when, points."""
    root = ET.fromstring(get(url))
    atom = "{http://www.w3.org/2005/Atom}"
    out = []
    for it in root.iter("item"):  # RSS
        desc = it.findtext("description") or ""
        pts = re.search(r"Points: (\d+)", desc)
        out.append({"title": text(it.findtext("title")), "link": it.findtext("link") or "",
                    "blurb": "" if pts else text(desc), "points": int(pts.group(1)) if pts else 0,
                    "when": parsedate_to_datetime(it.findtext("pubDate")), "source": name,
                    "comments": it.findtext("comments") if pts else None})
    for it in root.iter(atom + "entry"):  # Atom (The Verge)
        link = it.find(atom + "link")
        out.append({"title": text(it.findtext(atom + "title")), "link": link.get("href") if link is not None else "",
                    "blurb": text(it.findtext(atom + "summary") or it.findtext(atom + "content")), "points": 0,
                    "when": datetime.fromisoformat(it.findtext(atom + "updated") or it.findtext(atom + "published")),
                    "source": name, "comments": None})
    return out


def page_blurb(url):
    """The article's own meta description, for HN links (their feed has none)."""
    try:
        page = get(url, 10)[:300_000].decode("utf-8", "replace")
    except Exception:
        return ""
    for pat in (r'<meta[^>]+(?:property|name)=["\'](?:og:description|description)["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:description|description)'):
        m = re.search(pat, page, re.I)
        if m:
            return text(m.group(1))
    return ""


def one_liner(item):
    """One plain sentence on what the story is about, from Ollama; '' if it isn't reachable."""
    prompt = ("Write ONE short plain-English sentence (max 22 words) saying what this tech news story is about "
              "and why it matters. No intro, no quotes, no hype.\n\n"
              f"Headline: {item['title']}\nBlurb: {item['blurb'][:800]}")
    body = json.dumps({"model": MODEL, "prompt": prompt, "stream": False, "keep_alive": "1m",
                       "options": {"temperature": 0.2, "num_predict": 60}}).encode()
    try:
        req = urllib.request.Request(OLLAMA + "/api/generate", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            s = json.load(r)["response"].strip().strip('"').splitlines()[0]
        return s if 20 < len(s) < 250 else ""
    except Exception as e:
        log("ollama:", e.__class__.__name__)
        return ""


STOP = set("the and for new now its how why says can get out has not but are was you all one that this with from have will your about after their what more just into than been they were".split())


def words(item):
    ws = re.findall(r"[a-z0-9]{3,}", (item["title"] + " " + item["blurb"][:300]).lower())
    return {w.rstrip("s") for w in ws if w not in STOP}


def same_story(a, b):
    """Two sites covering the same news: many shared words in headline + blurb."""
    wa, wb = words(a), words(b)
    shared = len(wa & wb)
    return shared >= 4 or shared >= max(3, min(len(wa), len(wb)) * 0.3)


def pick():
    since = datetime.now().astimezone() - timedelta(hours=24)
    chosen = []
    for name, url, n in FEEDS:
        try:
            items = [i for i in parse_feed(name, url) if i["title"] and i["when"] >= since]
        except Exception as e:
            log(f"{name}: feed failed ({e.__class__.__name__})")
            continue
        items.sort(key=lambda i: (i["points"], i["when"]), reverse=True)
        took = 0
        for i in items:
            if took < n and not i["blurb"]:
                i["blurb"] = page_blurb(i["link"])
            if took < n and not any(same_story(i, c) for c in chosen):
                chosen.append(i)
                took += 1
    return chosen


def build(items):
    for i in items:
        i["line"] = one_liner(i) or (i["blurb"][:160].rsplit(" ", 1)[0] + "…" if len(i["blurb"]) > 160 else i["blurb"])
    parts = []
    for n, i in enumerate(items, 1):
        extra = f" · ▲{i['points']} [comments]({i['comments']})" if i["points"] else ""
        parts.append(f"**{n}. {i['title']}**\n{i['line']}\n[{i['source']}]({i['link']}){extra}")
    msg = ""
    for p in parts:  # stop before the ntfy size limit
        if len((msg + p + "\n\n").encode()) > MAX_BYTES:
            break
        msg += p + "\n\n"
    return msg.strip()


def send(msg, count):
    title = f"📰 Tech news, {datetime.now():%a %d %b} ({count} stories)"
    req = urllib.request.Request(f"{NTFY_URL}/{NTFY_TOPIC}", msg.encode(), method="POST", headers={
        "Authorization": f"Bearer {NTFY_TOKEN}", "Title": title.encode().decode("latin-1"),
        "Markdown": "yes", "Priority": "2", "Tags": "newspaper"})
    urllib.request.urlopen(req, timeout=15).read()
    log("sent:", title)


def run(dry):
    items = pick()
    log(f"{len(items)} stories picked")
    if not items:
        return
    msg = build(items)
    if dry:
        print(msg, f"\n\n[{len(msg.encode())} bytes]")
    else:
        send(msg, msg.count("**") // 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--daily-at", metavar="HH:MM")
    a = ap.parse_args()
    if not a.daily_at:
        return run(a.dry_run)
    h, m = map(int, a.daily_at.split(":"))
    log(f"daily-news: sending to '{NTFY_TOPIC}' every day at {a.daily_at}")
    while True:
        now = datetime.now()
        nxt = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if nxt <= now:
            nxt += timedelta(days=1)
        time.sleep((nxt - now).total_seconds())
        for attempt in range(3):  # internet may be down at that moment
            try:
                run(a.dry_run)
                break
            except Exception as e:
                log("failed:", e, "- retrying in 10 min")
                time.sleep(600)


if __name__ == "__main__":
    main()
