#!/usr/bin/env python3
"""
Fostiva static site builder.  Python 3.11+, standard library only (no pip install).

    python build.py            build the site into docs/        (what GitHub Pages publishes)
    python build.py --serve    build, then preview at http://localhost:8000 (identical to production)
    python build.py --local    build into preview/ for double-click opening (file://), no CSP

All variables live in config.toml. Page texts live in src/content/<lang>/<page id>.html.

PATHS: every link inside a page is RELATIVE to that page's folder (../assets/style.css, ../fr/...).
The built folder can therefore be moved anywhere (docs/, another folder, a sub-path) without breaking.
Absolute URLs exist only for metadata that is never fetched by the page (canonical, hreflang, Open Graph,
JSON-LD, sitemap, feed) and always point at the site's own domain. The 404 page is the one exception that
must use root-absolute paths (GitHub Pages serves it from any depth).
"""
import html, http.server, json, os, posixpath, re, shutil, socketserver, sys, tomllib
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
LOCAL = "--local" in sys.argv
CFG = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))
OUT = ROOT / ("preview" if LOCAL else CFG["site"]["output_dir"])
REVIEW = ROOT / "review"
LANGS = CFG["site"]["languages"]
DEFAULT = CFG["site"]["default_lang"]
BASE = CFG["site"]["base_url"].rstrip("/")
PAGES = list(CFG["pages"])
BY_ID = {p["id"]: p for p in PAGES}
RELEASES = list(CFG["releases"])
CFG["release"] = RELEASES[0]                      # {{ release.version }} etc. = the latest release
TODOS: list[tuple[str, str, str]] = []
WARNINGS: list[str] = []
ERRORS: list[str] = []
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def is_todo(v) -> bool:
    return isinstance(v, str) and "[[TODO" in v


# ---------------------------------------------------------------- icons (24x24, stroke, currentColor)
ICONS = {
 "play": "M8 5v14l11-7z", "note": "M9 18V5l12-2v13M9 18a3 3 0 11-6 0 3 3 0 016 0zM21 16a3 3 0 11-6 0 3 3 0 016 0z",
 "speaker": "M6 4a2 2 0 012-2h8a2 2 0 012 2v16a2 2 0 01-2 2H8a2 2 0 01-2-2zM12 14a3 3 0 100 6 3 3 0 000-6zM12 7h.01",
 "sparkle": "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z",
 "share": "M4 12v7a1 1 0 001 1h14a1 1 0 001-1v-7M16 6l-4-4-4 4M12 2v14",
 "shield": "M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5zM9 12l2 2 4-4",
 "code": "M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16", "download": "M12 3v12M7 10l5 5 5-5M4 20h16",
 "mail": "M3 5h18v14H3zM3 7l9 7 9-7", "heart": "M12 21s-8-5.2-8-11a5 5 0 019-3 5 5 0 019 3c0 5.8-8 11-8 11z",
 "users": "M17 21v-2a4 4 0 00-4-4H7a4 4 0 00-4 4v2M10 11a4 4 0 100-8 4 4 0 000 8zM21 21v-2a4 4 0 00-3-3.9M16 3.1a4 4 0 010 7.8",
 "lock": "M5 11h14v10H5zM8 11V7a4 4 0 018 0v4", "eye": "M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7zM12 9a3 3 0 100 6 3 3 0 000-6z",
 "book": "M4 4h7a3 3 0 013 3v13a2 2 0 00-2-2H4zM20 4h-7a3 3 0 00-3 3v13a2 2 0 012-2h8z",
 "sliders": "M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6",
 "list": "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01", "chart": "M4 20V10M10 20V4M16 20v-8M22 20H2",
 "phone": "M7 2h10a1 1 0 011 1v18a1 1 0 01-1 1H7a1 1 0 01-1-1V3a1 1 0 011-1zM11 19h2",
 "globe": "M12 2a10 10 0 100 20 10 10 0 000-20zM2 12h20M12 2c3 3 3 17 0 20M12 2c-3 3-3 17 0 20",
 "wifi": "M5 12.5a10 10 0 0114 0M8.5 16a5 5 0 017 0M12 20h.01M2 9a15 15 0 0120 0",
 "star": "M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.5 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z",
 "archive": "M4 7h16v13H4zM2 3h20v4H2zM10 12h4", "chat": "M21 12a8 8 0 01-11.6 7.1L3 21l1.9-6.3A8 8 0 1121 12z",
 "key": "M15 7a4 4 0 11-3.9 4.9L3 20v-3l2-2v-2l2-2h2.1A4 4 0 0115 7zM16.5 8.5h.01",
 "check": "M5 13l4 4L19 7", "alert": "M12 3l10 18H2zM12 10v5M12 18h.01", "leaf": "M5 19C5 9 11 4 20 4c0 9-5 15-15 15zM5 19l8-8",
 "palette": "M12 3a9 9 0 100 18c1.5 0 2-1 1.5-2s0-2 1.5-2h2a3 3 0 003-3c0-6-4-11-8-11zM7.5 11h.01M10 7.5h.01M15 7.5h.01",
}


# ---------------------------------------------------------------- generated artwork
# Echoes the app's animated scene (ground ripples, light beams, dust) and its ribbons.
# Deterministic: the same seed always gives the same picture, each page has its own.
import math, random
_gid = [0]

def art(kind: str, seed: str) -> str:
    r = random.Random(f"{kind}:{seed}")
    P, vb, par = [], "0 0 240 160", ""
    def dust(n, w, h, maxr=3):
        for i in range(n):
            P.append(f'<circle class="f{i % 4 + 1}" cx="{r.randint(6, w - 6)}" cy="{r.randint(6, h - 6)}" r="{r.choice([1.2, 1.8, maxr])}" opacity="{r.choice([.3, .45, .6])}"/>')
    if kind == "eq":                                   # equaliser bars
        n, ph = 18, r.random() * 6
        for i in range(n):
            h = 26 + 104 * abs(math.sin(i * .5 + ph)) * (.55 + .45 * r.random())
            P.append(f'<rect class="f{i * 4 // n + 1}" x="{8 + i * 12.5:.1f}" y="{150 - h:.1f}" width="8" height="{h:.1f}" rx="4" opacity=".92"/>')
    elif kind == "rings":                              # ripples from a speaker
        cx, cy = r.randint(90, 150), r.randint(70, 100)
        for i in range(6):
            dash = f' stroke-dasharray="{r.randint(30, 90)} {r.randint(8, 30)}"' if i > 2 else ""
            P.append(f'<circle class="k{i % 4 + 1}" cx="{cx}" cy="{cy}" r="{10 + i * 15}" stroke-width="{3 - i * .3:.1f}" opacity="{.95 - i * .13:.2f}"{dash}/>')
        P.append(f'<circle class="f1" cx="{cx}" cy="{cy}" r="7"/>')
        dust(8, 240, 160)
    elif kind == "orbit":                              # phones linked together
        pts = [(r.randint(30, 70), r.randint(40, 120)), (r.randint(100, 140), r.randint(30, 130)), (r.randint(170, 215), r.randint(40, 120))]
        for i, (a, b2) in enumerate(zip(pts, pts[1:] + pts[:1])):
            cx, cy = (a[0] + b2[0]) / 2 + r.randint(-20, 20), (a[1] + b2[1]) / 2 + r.randint(-40, 40)
            P.append(f'<path class="k{i + 2}" d="M{a[0]} {a[1]} Q{cx:.0f} {cy:.0f} {b2[0]} {b2[1]}" stroke-width="2" stroke-dasharray="1 8" stroke-linecap="round"/>')
        for i, (x, y) in enumerate(pts):
            P.append(f'<circle class="k{i + 1}" cx="{x}" cy="{y}" r="{26 - i * 3}" stroke-width="1.6" opacity=".5"/><circle class="f{i + 1}" cx="{x}" cy="{y}" r="{14 - i * 2}"/>')
        dust(10, 240, 160)
    elif kind == "scene":                              # rail poster: beams, ground ripples, dust
        vb = "0 0 300 380"
        for i in range(3):
            _gid[0] += 1
            gid, x, spread, skew, c = f"bm{_gid[0]}", r.randint(50, 250), r.randint(40, 90), r.randint(-70, 70), r.randint(1, 4)
            P.append(f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" class="s{c}" stop-opacity=".5"/><stop offset="1" class="s{c}" stop-opacity="0"/></linearGradient></defs>'
                     f'<path d="M{x - 6} 0L{x + 6} 0L{x + skew + spread} 300L{x + skew - spread} 300Z" fill="url(#{gid})"/>')
        cx, cy = r.randint(110, 190), r.randint(300, 335)
        for i in range(7):
            rx = 20 + i * 21 + r.randint(-3, 3)
            P.append(f'<ellipse class="k{i % 4 + 1}" cx="{cx}" cy="{cy}" rx="{rx}" ry="{rx / 3.2:.1f}" stroke-width="1.7" opacity="{.85 - i * .1:.2f}"/>')
        dust(30, 300, 300)
    elif kind == "strip":                              # phone page banner
        vb, par = "0 0 600 70", ' preserveAspectRatio="none"'
        for i, op in enumerate((.55, .4, .3)):
            y, d = 28 + i * 12, f"M0 70V{28 + i * 12}"
            x = 0
            while x < 600:
                x += 150
                d += f"C{x - 100} {y + r.randint(-26, 26)} {x - 50} {y + r.randint(-26, 26)} {x} {y}"
            P.append(f'<path class="f{i + 1}" d="{d}V70Z" opacity="{op}"/>')
        for i in range(3):
            P.append(f'<ellipse class="k{i + 1}" cx="{r.randint(420, 540)}" cy="38" rx="{30 + i * 22}" ry="{9 + i * 6}" stroke-width="1.5" opacity="{.7 - i * .2:.1f}"/>')
    elif kind == "edge":                               # continuous ribbons for the margins; moved by scrolling (see style.css)
        vb, par = "0 0 200 2400", ' preserveAspectRatio="xMidYMid slice"'
        for i in range(3):
            x = r.randint(30, 170)
            d = f"M{x} -20"
            for j in range(6):
                y = 400 * (j + 1)
                nx, cx = r.randint(10, 190), r.randint(10, 190)
                d += f" S{cx} {y - 200} {nx} {y}"
            P.append(f'<path class="k{i % 4 + 1}" d="{d}" stroke-width="{r.randint(10, 26)}" stroke-linecap="round" opacity="{r.choice([.2, .28, .36])}"/>')
        for i in range(8):
            cx, cy, rx = r.randint(40, 160), r.randint(100, 2300), r.randint(30, 70)
            P.append(f'<ellipse class="k{i % 4 + 1}" cx="{cx}" cy="{cy}" rx="{rx}" ry="{rx / 3.2:.0f}" stroke-width="1.6" opacity=".4"/>')
        dust(50, 200, 2400)
    return f'<svg class="art" viewBox="{vb}"{par} aria-hidden="true" focusable="false">{"".join(P)}</svg>'

ICONS["arrow"] = "M5 12h14M13 6l6 6-6 6"

def icon(name: str) -> str:
    return (f'<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" '
            f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="{ICONS[name]}"/></svg>')

RIBBON = ('<svg class="ribbon" viewBox="0 0 1200 120" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
          '<path class="rb1" d="M0 70C150 20 300 120 450 70S750 20 900 70 1050 120 1200 70V120H0Z"/>'
          '<path class="rb2" d="M0 85C200 40 350 125 600 80S950 35 1200 85V120H0Z"/>'
          '<path class="rb3" d="M0 100C250 65 400 120 650 95S1000 70 1200 100V120H0Z"/></svg>')


RIBBON_TOP = RIBBON.replace('class="ribbon"', 'class="ribbon ribbon-top"')


# ---------------------------------------------------------------- paths
def page_dir(lang: str, slug: str) -> str:
    parts = [] if lang == DEFAULT else [lang]
    if slug:
        parts.append(slug)
    return "/".join(parts)

def rel(from_dir: str, to_dir: str, filename: str = "") -> str:
    r = posixpath.relpath(to_dir or ".", from_dir or ".")
    r = "" if r == "." else r + "/"
    target = r + filename
    if LOCAL and not filename:
        target += "index.html"
    return target or "./"

def abs_url(lang: str, slug: str) -> str:
    d = page_dir(lang, slug)
    return f"{BASE}/{d}/" if d else f"{BASE}/"


# ---------------------------------------------------------------- config access
def lookup(path: str, lang: str):
    keys = path.split(".")
    if keys[0].startswith("ui@"):
        keys = ["ui", keys[0][3:]] + keys[1:]
    elif keys[0] == "ui":
        keys = ["ui", lang] + keys[1:]
    node = CFG
    for k in keys:
        if not isinstance(node, dict) or k not in node:
            raise KeyError(path)
        node = node[k]
    if isinstance(node, dict) and lang in node:
        node = node[lang]
    return node

def L(d, lang):
    return d[lang] if isinstance(d, dict) else d

def inline_svg(name: str, css_class: str, label: str | None) -> str:
    svg = (SRC / "assets" / name).read_text(encoding="utf-8").strip()
    svg = re.sub(r'fill="#FF1420"', 'fill="currentColor"', svg, count=1)
    a = f' role="img" aria-label="{html.escape(label)}"' if label else ' aria-hidden="true" focusable="false"'
    return svg.replace("<svg ", f'<svg class="{css_class}"{a} ', 1)


# ---------------------------------------------------------------- dynamic fragments
def frag_carousel(lang: str, root: str) -> str:
    shots = CFG["screenshots"]
    items = []
    for i, s in enumerate(shots):
        first = i == 0
        attrs = 'fetchpriority="high"' if first else 'loading="lazy"'
        items.append(
            f'<li class="slide" id="shot-{i + 1}"><figure class="phone"><img src="{root}{s["file"]}" width="{s["width"]}" '
            f'height="{s["height"]}" alt="{html.escape(L(s["alt"], lang))}" decoding="async" {attrs}></figure></li>')
    ui = CFG["ui"][lang]
    return (f'<div class="carousel" role="region" aria-roledescription="carousel" aria-label="{html.escape(ui["carousel_label"])}">'
            f'<div class="ripples" aria-hidden="true"><i></i><i></i><i></i></div>'
            f'<ul class="track" tabindex="0">{"".join(items)}</ul>'
            f'<div class="car-controls" hidden><button type="button" class="car-btn" data-dir="-1" aria-label="{html.escape(ui["carousel_prev"])}">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M15 5l-7 7 7 7"/></svg></button>'
            f'<button type="button" class="car-btn" data-dir="1" aria-label="{html.escape(ui["carousel_next"])}">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M9 5l7 7-7 7"/></svg></button></div></div>')

LABELS = {
    "en": dict(version="Version", date="Release date", android="Android", size="Size", sha="SHA-256", dl="Download the APK",
               and_later="and later", notes="What is new", todo_date="date to come"),
    "fr": dict(version="Version", date="Date de publication", android="Android", size="Taille", sha="SHA-256", dl="Télécharger l'APK",
               and_later="et suivants", notes="Nouveautés", todo_date="date à venir"),
}

def notes_html(r, lang):
    return "<ul>" + "".join(f"<li>{html.escape(n)}</li>" for n in r["notes"][lang]) + "</ul>"

def frag_latest_release(lang: str) -> str:
    r, t = RELEASES[0], LABELS[lang]
    size = f'<div><dt>{t["size"]}</dt><dd>{r["size_mb"]} MB</dd></div>' if r.get("size_mb") else ""
    return (f'<div class="release-card"><dl class="meta">'
            f'<div><dt>{t["version"]}</dt><dd>{html.escape(r["version"])}</dd></div>'
            f'<div><dt>{t["date"]}</dt><dd>{r["date"]}</dd></div>'
            f'<div><dt>{t["android"]}</dt><dd>{r["min_android"]} {t["and_later"]}</dd></div>{size}</dl>'
            f'<p class="hash-row"><span class="hash-label">{t["sha"]}</span> <code class="hash" data-copy>{r["sha256"]}</code></p>'
            f'<p class="actions"><a class="btn" href="{r["apk_url"]}" download>{icon("download")}{t["dl"]} ({html.escape(r["apk_filename"])})</a></p>'
            f'</div>')

def frag_releases_list(lang: str) -> str:
    t, out = LABELS[lang], []
    for i, r in enumerate(RELEASES):
        badge = ' <span class="badge">latest</span>' if i == 0 and lang == "en" else (' <span class="badge">dernière</span>' if i == 0 else "")
        out.append(
            f'<article class="release"><h3>{t["version"]} {html.escape(r["version"])}{badge}</h3>'
            f'<p class="muted">{r["date"]} – Android {r["min_android"]} {t["and_later"]}</p>{notes_html(r, lang)}'
            f'<p class="hash-row"><span class="hash-label">{t["sha"]}</span> <code class="hash" data-copy>{r["sha256"]}</code></p>'
            f'<p><a class="btn btn-quiet" href="{r["apk_url"]}" download>{icon("download")}{t["dl"]}</a></p></article>')
    return "".join(out)

def frag_community(lang: str) -> str:
    c, ui = CFG["community"], {"en": ("Discord forum", "Join the Discord"), "fr": ("Forum Discord", "Rejoindre le Discord")}[lang]
    items = []
    if c.get("discord_enabled"):
        items.append(f'<li>{icon("chat")}<a href="{c["discord_url"]}">{ui[1]}</a></li>')
    if c.get("discussions_enabled"):
        items.append(f'<li>{icon("chat")}<a href="{c["discussions_url"]}">GitHub Discussions</a></li>')
    items.append(f'<li>{icon("mail")}<a href="mailto:{CFG["contact"]["general"]}">{CFG["contact"]["general"]}</a></li>')
    return f'<ul class="channels">{"".join(items)}</ul>'

def mailto(subject: str, body: str = "") -> str:
    from urllib.parse import quote
    q = f"subject={quote(subject)}" + (f"&body={quote(body)}" if body else "")
    return f'mailto:{CFG["contact"]["general"]}?{q}'


def jsonld(p: dict, lang: str, cur_dir: str) -> str:
    if p.get("noindex") or p["id"] == "404":
        return ""
    site = CFG["site"]
    graph = []
    if p["id"] == "home":
        graph.append({"@type": "WebSite", "@id": f"{BASE}/#website", "url": f"{BASE}/", "name": site["name"],
                      "inLanguage": LANGS})
        r = RELEASES[0]
        app = {"@type": "MobileApplication", "@id": f"{BASE}/#app", "name": site["name"], "url": abs_url(lang, ""),
               "description": site["tagline"][lang], "applicationCategory": CFG["seo"]["app_category"],
               "operatingSystem": f"Android {CFG['app']['min_android']}+", "softwareVersion": r["version"],
               "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
               "license": CFG["links"]["gpl_text"], "image": f"{BASE}/{site['og_image']}",
               "author": {"@type": "Person", "name": CFG["seo"]["author_name"]},
               "inLanguage": ["en", "fr", "es", "de", "el", "ru", "zh", "ar"]}
        if not is_todo(r["apk_url"]):
            app["downloadUrl"] = r["apk_url"]
        if ISO.match(r["date"]):
            app["datePublished"] = r["date"]
        graph.append(app)
    else:
        crumbs = [{"@type": "ListItem", "position": 1, "name": site["name"], "item": abs_url(lang, "")},
                  {"@type": "ListItem", "position": 2, "name": p["title"][lang], "item": abs_url(lang, p["slug"])}]
        graph.append({"@type": "BreadcrumbList", "itemListElement": crumbs})
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{data}</script>'


# ---------------------------------------------------------------- template rendering
TOKEN = re.compile(r"\{\{\s*([^}]+?)\s*\}\}")

def render(text: str, ctx: dict, lang: str, cur_dir: str, where: str) -> str:
    def sub(m):
        key = m.group(1)
        if key.startswith("link:"):
            pid = key[5:]
            if pid not in BY_ID:
                ERRORS.append(f"{where}: unknown page id in {{{{ {key} }}}}")
                return "#"
            p = BY_ID[pid]
            if not p["enabled"]:
                WARNINGS.append(f"{where}: link to page '{pid}' which is not enabled")
            return rel(cur_dir, page_dir(lang, p["slug"]))
        if key.startswith("icon:"):
            name = key[5:]
            if name not in ICONS:
                ERRORS.append(f"{where}: unknown icon {name}")
                return ""
            return icon(name)
        if key.startswith("art:"):                       # {{ art:kind:seed }}
            _, kind, seed = key.split(":", 2)
            return f'<span class="art-box" aria-hidden="true">{art(kind, seed)}</span>'
        if key.startswith("mailto:"):                     # {{ mailto:Subject|Body }}
            subj, _, body = key[7:].partition("|")
            return html.escape(mailto(subj, body.replace("%0A", "\n")))
        if key in ctx:
            return ctx[key]
        try:
            return str(lookup(key, lang))
        except KeyError:
            ERRORS.append(f"{where}: unknown variable {{{{ {key} }}}}")
            return ""
    return TOKEN.sub(sub, text)

def mark_todos(doc: str, where: str, lang: str) -> str:
    def attr(m):
        TODOS.append((where, lang, m.group(2).strip()))
        return f'{m.group(1)}="#"'
    doc = re.sub(r'(href|src)="\[\[TODO:([^\]]*)\]\]"', attr, doc)
    def text(m):
        TODOS.append((where, lang, m.group(1).strip()))
        return f'<mark class="todo">{html.escape(m.group(1).strip())}</mark>'
    return re.sub(r"\[\[TODO:([^\]]*)\]\]", text, doc)

def harden_links(doc: str) -> str:
    def fix(m):
        tag = m.group(0)
        return tag if "rel=" in tag else tag[:-1] + ' rel="noopener noreferrer">'
    return re.sub(r'<a\s[^>]*href="https?://[^"]*"[^>]*>', fix, doc)


# ---------------------------------------------------------------- page assembly
def nav_html(lang: str, cur_dir: str, which: str, current_id: str) -> str:
    items = []
    for p in PAGES:
        if p["enabled"] and p.get("menu") == which:
            cur = ' aria-current="page"' if p["id"] == current_id else ""
            items.append(f'<li><a href="{rel(cur_dir, page_dir(lang, p["slug"]))}"{cur}>{html.escape(p.get("nav", p["title"])[lang])}</a></li>')
    return f"<ul>{''.join(items)}</ul>" if items else ""


def slugify(s: str) -> str:
    import unicodedata
    s = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()).strip("-")
    return s or "section"

def process_content(body: str, pid: str):
    """Give every <h2> an anchor, collect the table of contents, add generated art beside each feature."""
    used = set(re.findall(r'\sid="([^"]+)"', body))
    toc, out, cur = [], [], 0
    for m in re.finditer(r"<h2([^>]*)>(.*?)</h2>", body, re.S):
        attrs, inner = m.group(1), m.group(2)
        text = re.sub(r"<[^>]+>", "", inner).strip()
        idm = re.search(r'\sid="([^"]+)"', attrs)
        new = m.group(0)
        if idm:
            hid = idm.group(1)
        else:
            owner = re.findall(r'<(?:article|section)[^>]*\sid="([^"]+)"', body[cur:m.start()])
            if owner:
                hid = owner[-1]
            else:
                hid, k = slugify(text), 2
                while hid in used:
                    hid, k = f"{slugify(text)}-{k}", k + 1
                used.add(hid)
                new = f'<h2{attrs} id="{hid}">{inner}</h2>'
        if "no-toc" not in attrs:
            toc.append((hid, text))
        out.append((m.start(), m.end(), new))
        cur = m.end()
    for s, e, new in reversed(out):
        body = body[:s] + new + body[e:]
    n = [0]
    kinds = ["eq", "rings", "orbit"]
    def feat(m):
        n[0] += 1
        return m.group(0)[:-10] + f'<div class="feature-art" aria-hidden="true">{art(kinds[(n[0] - 1) % 3], f"{pid}-{n[0]}")}</div></article>'
    body = re.sub(r'<article class="feature"[^>]*>.*?</article>', feat, body, flags=re.S)
    return body, toc

def slogan_html(lang: str) -> str:
    s = CFG["site"]["slogan"][lang]
    words = [w for w in re.split(r"(?<=\.)\s+", s) if w]
    la = ' lang="en"' if lang != "en" and s == CFG["site"]["slogan"]["en"] else ""
    return f'<p class="slogan"{la}>' + " ".join(f"<span>{html.escape(w)}</span>" for w in words) + "</p>"

def toc_html(toc, lang, mobile: bool) -> str:
    title = html.escape(CFG["ui"][lang]["toc_title"])
    items = "".join(f'<li><a href="#{i}">{html.escape(t)}</a></li>' for i, t in toc)
    if mobile:
        return f'<details class="toc-mobile"><summary>{title}</summary><ol>{items}</ol></details>'
    return f'<nav class="toc" aria-label="{title}"><p class="toc-title">{title}</p><ol>{items}</ol></nav>'

def next_html(p: dict, lang: str, cur_dir: str) -> str:
    nid = p.get("next")
    if not nid or nid not in BY_ID or not BY_ID[nid]["enabled"]:
        return ""
    t = BY_ID[nid]
    return (f'<aside class="next" data-pal="{t.get("palette", "brand")}" aria-label="{html.escape(CFG["ui"][lang]["next_label"])}">'
            f'<a href="{rel(cur_dir, page_dir(lang, t["slug"]))}"><span class="next-label">{html.escape(CFG["ui"][lang]["next_label"])}</span>'
            f'<strong>{html.escape(t["title"][lang])}</strong><span class="next-desc">{html.escape(t["desc"][lang])}</span>{icon("arrow")}</a></aside>')

def build_page(p: dict, lang: str, fname: str | None = None, absolute_root: bool = False):
    pid = p["id"]
    where = f"{lang}/{pid}"
    cur_dir = page_dir(lang, p["slug"])
    root = "/" if absolute_root else (posixpath.relpath(".", cur_dir or ".") + "/" if cur_dir else "")
    root = "" if root == "./" else root
    content_file = SRC / "content" / lang / f"{pid}.html"
    if not content_file.exists():
        content_file = SRC / "content" / DEFAULT / f"{pid}.html"
    title = p["title"][lang] if "title" in p else CFG["ui"][lang]["not_found_title"]
    is_home = pid == "home"
    browser_title = title if is_home else f"{title} – {CFG['site']['name']}"
    other_links, switch = [], []
    for lg in LANGS:
        name = CFG["site"]["lang_name"][lg]
        if lg == lang:
            switch.append(f'<span lang="{lg}" aria-current="true">{html.escape(name)}</span>')
        elif absolute_root:
            switch.append(f'<a href="{"/" if lg == DEFAULT else "/" + lg + "/"}" lang="{lg}" hreflang="{lg}">{html.escape(name)}</a>')
        else:
            switch.append(f'<a href="{rel(cur_dir, page_dir(lg, p["slug"]))}" lang="{lg}" hreflang="{lg}">{html.escape(name)}</a>')
        other_links.append(f'<link rel="alternate" hreflang="{lg}" href="{abs_url(lg, p["slug"])}">')
    other_links.append(f'<link rel="alternate" hreflang="x-default" href="{abs_url(DEFAULT, p["slug"])}">')
    if FEED_LANGS.get(lang):
        other_links.append(f'<link rel="alternate" type="application/atom+xml" title="{html.escape(CFG["ui"][lang]["feed_title"])}" '
                           f'href="{BASE}/{page_dir(lang, "")}{"/" if lang != DEFAULT else ""}feed.xml">')
    noindex = p.get("noindex", False) or fname == "404.html"
    desc = html.escape(p["desc"][lang]) if "desc" in p else html.escape(CFG["site"]["tagline"][lang])
    crumb = ""
    if not is_home and fname != "404.html":
        crumb = (f'<nav class="breadcrumb" aria-label="{html.escape(CFG["ui"][lang]["breadcrumb_label"])}"><ol>'
                 f'<li><a href="{rel(cur_dir, page_dir(lang, ""))}">{CFG["site"]["name"]}</a></li>'
                 f'<li aria-current="page">{html.escape(title)}</li></ol></nav>')
    ctx = {
        "lang": lang, "root": root,
        "csp_meta": "" if LOCAL else f'<meta http-equiv="Content-Security-Policy" content="{html.escape(CFG["csp"]["policy"])}">',
        "robots_meta": '<meta name="robots" content="noindex, nofollow">' if noindex else '<meta name="robots" content="index, follow, max-image-preview:large">',
        "hreflang_links": "\n".join(other_links),
        "page.browser_title": html.escape(browser_title), "page.desc": desc,
        "page.canonical": abs_url(lang, p["slug"]), "page.og_locale": CFG["site"]["og_locale"][lang],
        "logo_mark": inline_svg("logo-mark.svg", "logo-mark", None),
        "logo_full": inline_svg("logo-hero.svg", "logo-full", CFG["site"]["name"]),
        "nav_main": nav_html(lang, cur_dir, "main", pid), "nav_footer": nav_html(lang, cur_dir, "footer", pid),
        "lang_switch": " ".join(switch), "breadcrumb": crumb, "ribbon": RIBBON,
        "carousel": frag_carousel(lang, root), "latest_release": frag_latest_release(lang),
        "releases_list": frag_releases_list(lang), "community_links": frag_community(lang),
        "jsonld": jsonld(p, lang, cur_dir), "slogan": slogan_html(lang),
    }
    body = render(content_file.read_text(encoding="utf-8"), ctx, lang, cur_dir, where)
    body, toc = process_content(body, pid) if fname != "404.html" else (body, [])
    is_home_page = pid == "home"
    bare = fname == "404.html" or p.get("rail") is False
    show_toc = len(toc) >= 3 and not bare and not is_home_page
    layout = "is-home" if is_home_page else ("bare" if bare else ("has-rail" if show_toc else "solo"))
    art_seed = pid
    def edge(side):
        return (f'<div class="edge edge-{side}" aria-hidden="true"><div class="lay lay-1">{art("edge", art_seed + side + "1")}</div>'
                f'<div class="lay lay-2">{art("edge", art_seed + side + "2")}</div></div>')
    ctx.update({
        "page.pal": p.get("palette", "brand"), "page.layout": layout, "page.cta": "1" if p.get("cta", True) and not bare else "0",
        "edges": "" if bare else edge("l") + edge("r"),
        "toc_mobile": toc_html(toc, lang, True) if show_toc else "",
        "rail": toc_html(toc, lang, False) if show_toc else "",
        "next_card": next_html(p, lang, cur_dir) if layout != "bare" else "",
        "ribbon_top": RIBBON_TOP,
    })
    ctx["content"] = body
    doc = render((SRC / "templates" / "base.html").read_text(encoding="utf-8"), ctx, lang, cur_dir, where)
    doc = harden_links(mark_todos(doc, where, lang)).replace("<pre>", '<pre tabindex="0">')   # scrollable code blocks must be keyboard-reachable
    if absolute_root:
        doc = re.sub(r'(href|src)="(?!https?:|#|/|mailto:)([^"]*)"', lambda m: f'{m.group(1)}="/{m.group(2).removeprefix("./")}"', doc)
    out_dir = OUT / cur_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / (fname or "index.html")).write_text(doc, encoding="utf-8")


def tokens_css() -> str:
    def block(d):
        return "\n".join(f"  --{k.replace('_', '-')}: {v};" for k, v in d.items())
    t, f, r = CFG["type"], CFG["fluid"], CFG["ribbon"]
    return (
        "/* GENERATED from config.toml by build.py. Do not edit: change config.toml and rebuild. */\n"
        f":root {{\n{block(CFG['colors']['light'])}\n"
        f"  --font-sans: {t['font_sans']};\n  --font-mono: {t['font_mono']};\n"
        f"  --line-height: {t['line_height']};\n  --heading-weight: {t['heading_weight']};\n{block(f)}\n"
        f"  --rib-opacity: {r['opacity']};\n}}\n"
        + "".join(f'[data-pal="{n}"] {{ --rib-1: {c["c1"]}; --rib-2: {c["c2"]}; --rib-3: {c["c3"]}; --rib-4: {c["c4"]}; }}\n' for n, c in CFG["palettes"].items())
        +
        f"@media (prefers-color-scheme: dark) {{\n  :root {{\n{block(CFG['colors']['dark'])}\n  }}\n}}\n"
    )


FEED_LANGS: dict[str, bool] = {}

def write_feeds():
    dated = [r for r in RELEASES if ISO.match(r["date"])]
    for lg in LANGS:
        FEED_LANGS[lg] = bool(dated)
        if not dated:
            continue
        entries = "".join(
            f'<entry><id>tag:{CFG["site"]["domain"]},{r["date"][:4]}:release-{r["version"]}</id><title>{CFG["site"]["name"]} {r["version"]}</title>'
            f'<updated>{r["date"]}T00:00:00Z</updated><link href="{abs_url(lg, BY_ID["versions"]["slug"])}"/>'
            f'<content type="html">{html.escape(notes_html(r, lg))}</content></entry>' for r in dated)
        d = OUT / page_dir(lg, "")
        d.mkdir(parents=True, exist_ok=True)
        (d / "feed.xml").write_text(
            f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="{lg}">'
            f'<id>tag:{CFG["site"]["domain"]},2026:releases-{lg}</id><title>{html.escape(CFG["ui"][lg]["feed_title"])}</title>'
            f'<updated>{dated[0]["date"]}T00:00:00Z</updated><link rel="self" href="{BASE}/{page_dir(lg, "")}{"/" if lg != DEFAULT else ""}feed.xml"/>'
            f'<link href="{abs_url(lg, "")}"/>{entries}</feed>\n', encoding="utf-8")

def write_root_files():
    OUT.joinpath("CNAME").write_text(CFG["site"]["domain"] + "\n", encoding="utf-8")
    OUT.joinpath(".nojekyll").write_text("", encoding="utf-8")   # without it GitHub ignores /.well-known
    OUT.joinpath("robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    urls = []
    for p in PAGES:
        if p["enabled"] and p.get("sitemap", True) and not p.get("noindex", False):
            for lg in LANGS:
                alts = "".join(f'<xhtml:link rel="alternate" hreflang="{a}" href="{abs_url(a, p["slug"])}"/>' for a in LANGS)
                alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{abs_url(DEFAULT, p["slug"])}"/>'
                urls.append(f"<url><loc>{abs_url(lg, p['slug'])}</loc>{alts}</url>")
    OUT.joinpath("sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
    wk = OUT / ".well-known"
    wk.mkdir(exist_ok=True)
    sec = CFG["security_txt"]
    lines = [f"Contact: mailto:{CFG['contact']['security']}", f"Expires: {sec['expires']}",
             f"Preferred-Languages: {sec['languages']}", f"Canonical: {BASE}/.well-known/security.txt"]
    if BY_ID["security"]["enabled"]:
        lines.append(f"Policy: {abs_url(DEFAULT, BY_ID['security']['slug'])}")
    wk.joinpath("security.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    wk.joinpath("assetlinks.json").write_text(json.dumps([{
        "relation": ["delegate_permission/common.handle_all_urls"],
        "target": {"namespace": "android_app", "package_name": CFG["app"]["package"],
                   "sha256_cert_fingerprints": [CFG["assetlinks"]["cert_sha256"]]}}], indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- checks on the OUTPUT
VOID = {"meta", "link", "br", "hr", "img", "input", "source", "area", "base", "col", "embed", "wbr", "path"}
RESOURCE_REL = {"stylesheet", "icon", "apple-touch-icon", "preload", "prefetch", "manifest", "modulepreload", "shortcut"}

class Audit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.requests, self.outlinks, self.meta_urls, self.local_refs = [], [], [], []
        self.stack, self.problems, self.h1, self.ids = [], [], 0, {}
        self.title, self._in_title, self.desc = "", False, ""
        self.mailtos = set()
        self.hreflang, self.canonical, self.ld, self._ld, self.words, self._skip = {}, "", [], None, 0, 0
        self.robots, self.og_image = "", ""
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in VOID: self.stack.append(tag)
        if tag == "title": self._in_title = True
        if tag in ("script", "style"): self._skip += 1
        if tag == "script" and a.get("type") == "application/ld+json": self._ld = []
        if tag == "link":
            _r = set((a.get("rel") or "").split())
            if "canonical" in _r: self.canonical = a.get("href", "")
            if "alternate" in _r and a.get("hreflang"): self.hreflang[a["hreflang"]] = a.get("href", "")
        if tag == "meta" and a.get("name") == "robots": self.robots = a.get("content", "")
        if tag == "meta" and a.get("property") == "og:image": self.og_image = a.get("content", "")
        if tag == "h1": self.h1 += 1
        if "id" in a:
            self.ids[a["id"]] = self.ids.get(a["id"], 0) + 1
        if tag == "img" and "alt" not in a: self.problems.append("img without alt")
        if tag == "img" and not (a.get("width") and a.get("height")): self.problems.append("img without width/height (layout shift)")
        if "style" in a or tag == "style": self.problems.append("inline style (blocked by the CSP)")
        if tag == "script" and "src" not in a and a.get("type") != "application/ld+json": self.problems.append("inline script (blocked by the CSP)")
        if tag == "a":
            h = a.get("href", "")
            if h.startswith(("http://", "https://")):
                self.outlinks.append(h)
                rl = a.get("rel", "")
                if "noopener" not in rl or "noreferrer" not in rl: self.problems.append(f"external link without rel=noopener noreferrer: {h}")
            elif h.startswith("mailto:"): self.mailtos.add(h.split("?")[0])
            elif h and not h.startswith("#"): self.local_refs.append(h)
        if tag in ("script", "img", "iframe", "source", "video", "audio", "embed", "object") and (a.get("src") or a.get("data")):
            self._res(a.get("src") or a.get("data"))
        if tag == "form" and a.get("action"): self._res(a["action"])
        if tag == "link":
            relv = set((a.get("rel") or "").split())
            if relv & RESOURCE_REL: self._res(a.get("href", ""))
            elif relv & {"canonical", "alternate"}: self.meta_urls.append(a.get("href", ""))
        if tag == "meta":
            if a.get("name") == "description": self.desc = a.get("content", "")
            if a.get("property", "").startswith("og:") or a.get("name", "").startswith("twitter:"):
                if a.get("content", "").startswith("http"): self.meta_urls.append(a["content"])
    def handle_data(self, d):
        if self._ld is not None: self._ld.append(d)
        elif not self._skip and not self._in_title: self.words += len(d.split())
        if self._in_title: self.title += d
    def _res(self, u):
        if re.match(r"^(https?:)?//", u): self.requests.append(u)
        elif u: self.local_refs.append(u)
    def handle_endtag(self, tag):
        if tag == "title": self._in_title = False
        if tag == "script" and self._ld is not None: self.ld.append("".join(self._ld)); self._ld = None
        if tag in ("script", "style") and self._skip: self._skip -= 1
        if tag in VOID: return
        if self.stack and self.stack[-1] == tag: self.stack.pop()
        elif tag in self.stack:
            self.problems.append(f"unclosed tag before </{tag}>")
            while self.stack and self.stack.pop() != tag: pass
        else: self.problems.append(f"stray </{tag}>")


SEO_NOTES: list[str] = []

def seo_check(info):
    """Automatic search-engine checks on the built output. Results go to the report."""
    canon = {a.canonical: pg for pg, a in info.items() if a.canonical and pg != "404.html"}
    indexable = {pg: a for pg, a in info.items() if pg != "404.html" and "noindex" not in a.robots}
    ok = {"hreflang": True, "ld": True}
    for pg, a in indexable.items():
        if a.canonical not in canon: ERRORS.append(f"{pg}: canonical points to an unknown page {a.canonical}"); ok["hreflang"] = False
        for lg, href in a.hreflang.items():
            if lg == "x-default": continue
            tgt = canon.get(href)
            if not tgt: ERRORS.append(f"{pg}: hreflang {lg} -> {href} is not a built page"); ok["hreflang"] = False; continue
            if a.canonical not in info[tgt].hreflang.values(): ERRORS.append(f"{pg}: hreflang is not reciprocal with {tgt}"); ok["hreflang"] = False
        if a.words < 120: WARNINGS.append(f"{pg}: only {a.words} words of text (thin content?)")
        if not a.og_image: ERRORS.append(f"{pg}: missing og:image")
        elif a.og_image.startswith(BASE) and not (OUT / a.og_image[len(BASE) + 1:]).exists(): ERRORS.append(f"{pg}: og:image file missing")
    for pg, a in info.items():
        for blob in a.ld:
            try: json.loads(blob)
            except Exception as e: ERRORS.append(f"{pg}: invalid JSON-LD ({e})"); ok["ld"] = False
    sm = re.findall(r"<loc>([^<]+)</loc>", (OUT / "sitemap.xml").read_text(encoding="utf-8")) if (OUT / "sitemap.xml").exists() else []
    if set(sm) != {a.canonical for a in indexable.values()}:
        ERRORS.append("sitemap.xml does not list exactly the indexable pages"); 
    for pg, a in info.items():
        if pg != "404.html" and "noindex" in a.robots and a.canonical in sm: ERRORS.append(f"{pg}: noindex page listed in the sitemap")
    SEO_NOTES.append(f"{len(indexable)} indexable pages, {len(info) - len(indexable)} noindex/404. hreflang reciprocal: {'yes' if ok['hreflang'] else 'NO'}. JSON-LD valid: {'yes' if ok['ld'] else 'NO'}. "
                     f"Sitemap URLs: {len(sm)} (must equal indexable pages). robots.txt: {'present' if (OUT / 'robots.txt').exists() else 'MISSING'}.")

def audit_output():
    bad_requests, all_outlinks, titles, info = 0, set(), {}, {}
    for f in sorted(OUT.rglob("*.html")):
        pg = f.relative_to(OUT).as_posix()
        a = Audit(); a.feed(f.read_text(encoding="utf-8")); info[pg] = a
        if a.h1 != 1: a.problems.append(f"{a.h1} <h1> (expected exactly 1)")
        if a.stack: a.problems.append(f"unclosed tags at end: {a.stack}")
        for i, n in a.ids.items():
            if n > 1: a.problems.append(f"duplicate id '{i}'")
        for u in a.requests: bad_requests += 1; ERRORS.append(f"{pg}: EXTERNAL REQUEST {u}")
        for u in a.meta_urls:
            if not u.startswith(BASE): ERRORS.append(f"{pg}: metadata URL not on our domain: {u}")
        if pg != "404.html":
            if len(a.title) > 65: WARNINGS.append(f"{pg}: <title> is {len(a.title)} characters (aim for <= 60-65)")
            if not 60 <= len(a.desc) <= 170: WARNINGS.append(f"{pg}: meta description is {len(a.desc)} characters (aim for 70-160)")
            titles.setdefault(a.title, []).append(pg)
            for ref in a.local_refs:
                target = (f.parent / ref.split("#")[0]).resolve()
                if target.is_dir(): target = target / "index.html"
                if ref.split("#")[0] and not target.exists(): WARNINGS.append(f"{pg}: link target missing -> {ref}")
        all_outlinks.update(a.outlinks)
        for pr in dict.fromkeys(a.problems): ERRORS.append(f"{pg}: {pr}")
    for t, pgs in titles.items():
        if len(pgs) > 1: WARNINGS.append(f"duplicate <title> '{t}' in {pgs}")
    seo_check(info)
    for f in sorted(OUT.rglob("*.css")):
        if re.search(r"@import|url\(\s*['\"]?(https?:)?//", f.read_text(encoding="utf-8")): ERRORS.append(f"{f.name}: external reference in CSS"); bad_requests += 1
    for f in sorted(OUT.rglob("*.js")):
        if re.search(r"https?://|fetch\(|XMLHttpRequest|localStorage|sessionStorage|document\.cookie|navigator\.sendBeacon", f.read_text(encoding="utf-8")):
            ERRORS.append(f"{f.name}: network/storage/cookie API found in JavaScript")
    return bad_requests, sorted(all_outlinks)


def write_report(bad_requests, outlinks):
    REVIEW.mkdir(exist_ok=True)
    R = ["# Build report (generated - do not edit)", "",
         f"Output folder: `{OUT.name}/`   mode: {'LOCAL (file://, no CSP)' if LOCAL else 'PRODUCTION'}", "", "## Files built", ""]
    R += [f"- `{p.relative_to(OUT).as_posix()}`" for p in sorted(OUT.rglob('*')) if p.is_file()]
    R += ["", "## External requests made by pages (must be 0)", "", f"**{bad_requests}**", "",
          "Checked on every built page: `<link rel=stylesheet|icon|...>`, `<script src>`, `<img src>`, `<iframe>`, `<source>`, `<form action>`,",
          "CSS `@import`/`url()`, JavaScript network/storage/cookie APIs; metadata URLs must be on our own domain. The CSP meta blocks everything except same-site files.", "",
          "## Outgoing links the visitor may click (not requests)", ""]
    R += [f"- {u}" for u in outlinks] or ["- none"]
    R += ["", "## Open TODO placeholders", ""]
    seen = set()
    for where, lg, t in TODOS:
        if (t, lg) in seen: continue
        seen.add((t, lg)); R.append(f"- [{lg}] **{t}**  (first seen in `{where}`)")
    if not TODOS: R.append("- none")
    R += ["", "## SEO checks (automatic)", ""] + [f"- {n}" for n in SEO_NOTES]
    R += ["", "## Warnings", ""] + ([f"- {w}" for w in dict.fromkeys(WARNINGS)] or ["- none"])
    R += ["", "## Errors", ""] + ([f"- {e}" for e in dict.fromkeys(ERRORS)] or ["- none"])
    (REVIEW / "build-report.md").write_text("\n".join(R) + "\n", encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(SRC / "assets", OUT / "assets", ignore=shutil.ignore_patterns(
        "icon-192.png", "icon-512.png", "og-image.svg", "logo-full.svg", "logo-hero.svg", "logo-mark.svg", "wordmark.svg"))
    (OUT / "assets" / "tokens.css").write_text(tokens_css(), encoding="utf-8")
    if (SRC / "favicon.ico").exists():
        shutil.copy(SRC / "favicon.ico", OUT / "favicon.ico")
    write_feeds()
    for p in PAGES:
        if p["enabled"]:
            for lg in LANGS:
                build_page(p, lg)
    build_page({"id": "404", "slug": "", "enabled": True}, DEFAULT, fname="404.html", absolute_root=True)
    write_root_files()
    bad, outlinks = audit_output()
    write_report(bad, outlinks)
    print(f"Built {OUT}  ({len(list(OUT.rglob('*.html')))} HTML files)")
    print(f"External requests: {bad}   TODO placeholders: {len({(t, l) for _, l, t in TODOS})}   warnings: {len(set(WARNINGS))}   errors: {len(set(ERRORS))}")
    for e in dict.fromkeys(ERRORS): print("  ERROR:", e)
    for w in dict.fromkeys(WARNINGS): print("  warning:", w)
    print("Report: review/build-report.md")
    if ERRORS: sys.exit(1)
    if "--serve" in sys.argv:
        os.chdir(OUT)
        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        with socketserver.TCPServer(("127.0.0.1", 8000), H) as srv:
            print("Preview: http://localhost:8000   (Ctrl+C to stop)")
            try: srv.serve_forever()
            except KeyboardInterrupt: pass

if __name__ == "__main__":
    main()
