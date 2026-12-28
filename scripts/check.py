#!/usr/bin/env python3
"""Checks this repository before it is pushed. Exits with 1 if anything is wrong.

  python3 scripts/check.py

Links, anchors and images; unused images; script syntax; compose files; likely secrets; file sizes.
"""
import re, subprocess, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True, check=True).stdout
FILES = [ROOT / f for f in out.splitlines()]
bad = []


def err(f, msg):
    bad.append(f"{f.relative_to(ROOT)}: {msg}")


def slug(h):
    """The anchor GitHub makes from a heading."""
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h).replace("`", "").strip().lower()
    h = "".join(c for c in h if c in " -_" or unicodedata.category(c)[0] in "LN")
    return h.replace(" ", "-")


def prose(t):
    return re.sub(r"^\s*```.*?^\s*```", "", t, flags=re.S | re.M)


md = [f for f in FILES if f.suffix == ".md"]
anchors = {}
for f in md:
    seen, s = {}, set()
    for h in re.findall(r"^#{1,6} (.+)$", prose(f.read_text()), re.M):
        a = slug(h); n = seen.get(a, 0); seen[a] = n + 1
        s.add(a if not n else f"{a}-{n}")
    anchors[f] = s

used, links = set(), 0
for f in md:
    raw = f.read_text()
    if raw.count("```") % 2: err(f, "unclosed code block")
    t = prose(raw)
    for bang, text, target in re.findall(r"(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^)\s]+)\)", t):
        if re.match(r"https?:|mailto:", target): continue
        links += 1
        path, _, frag = target.partition("#")
        p = (f.parent / path).resolve() if path else f
        if not p.exists(): err(f, f"broken link {target}"); continue
        if ROOT not in p.parents: err(f, f"link leaves the repository: {target}")
        if frag and p.suffix == ".md" and frag not in anchors.get(p, ()): err(f, f"missing anchor {target}")
        if bang:
            used.add(p)
            if len(text) < 10: err(f, f"image needs alt text: {target}")
    for tag, target in re.findall(r'<(img|source|a)\b[^>]*?(?:src|srcset|href)="([^"]+)"', t):
        if re.match(r"https?:", target): continue
        links += 1
        path, _, frag = target.partition("#")
        p = (f.parent / path).resolve() if path else f
        if not p.exists(): err(f, f"broken link {target}"); continue
        if frag and frag not in anchors.get(p, ()): err(f, f"missing anchor {target}")
        if tag != "a": used.add(p)
    # every table row must have as many cells as its header
    width = None
    for n, line in enumerate(t.splitlines(), 1):
        s = line.strip()
        if s.startswith("|"):
            c = len(re.findall(r"(?<!\\)\|", re.sub(r"`[^`]*`", "", s)))
            if width is None: width = c
            elif c != width: err(f, f"table row has {c - 1} cells, header has {width - 1}: {s[:60]}")
        else: width = None

for f in FILES:
    if f.parent.name == "images" and f.resolve() not in used: err(f, "image is not used")
    if f.stat().st_size > 100e6: err(f, "over 100 MB")

SECRET = [
    r"-----BEGIN [A-Z ]*PRIVATE KEY", r"\beyJ[\w-]{20,}\.", r"\bgh[pousr]_\w{20,}", r"\bglsa_\w+", r"\btk_[a-z0-9]{20,}",
    r"\b(?:100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+)\b",  # Tailscale addresses
    r"[\w.+-]+@(?!example\.com|media\.local)[\w-]+\.(?:com|in|org|net)\b",
    r"(?i)(?:password|secret|token|api_?key)[\w]*\s*[:=]\s*[\"']?(?!\$|<|\{|os\.|env|key\b|None|True|False)[A-Za-z0-9+/_-]{16,}",
]
for f in FILES:
    if f == Path(__file__).resolve(): continue
    t = f.read_text(errors="ignore")
    for p in SECRET:
        for m in re.finditer(p, t): err(f, f"line {t[:m.start()].count(chr(10)) + 1}: looks private ({p[:24]}...)")

scripts = 0
for f in FILES:
    if f.suffix == ".py":
        scripts += 1
        try: compile(f.read_text(), str(f), "exec")
        except SyntaxError as e: err(f, f"syntax: {e}")
    elif f.suffix == ".sh":
        scripts += 1
        sh = "bash" if "bash" in f.read_text().split("\n")[0] else "sh"
        r = subprocess.run([sh, "-n", str(f)], capture_output=True, text=True)
        if r.returncode: err(f, "syntax: " + r.stderr.strip())

compose = [f for f in FILES if f.name == "docker-compose.yml"]
try:
    import yaml
    for f in compose:
        try: assert yaml.safe_load(f.read_text())["services"]
        except Exception as e: err(f, f"compose file: {e}")
except ImportError:
    print("note: PyYAML not installed, compose files not parsed")

print("\n".join(bad) or "all good")
print(f"checked {len(FILES)} files, {links} links, {len(used)} images, {scripts} scripts, {len(compose)} compose files; {len(bad)} problem(s)")
sys.exit(bool(bad))
