"""Build the releases page and Atom feed from CHANGELOG.md, and stamp the current version into landing/index.html.
Run by `make landing-build`. Needs nothing but the standard library."""
import datetime, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE, REPO = "https://faceframe.buildwithmanish.com", "https://github.com/manish-9245/faceframe"
DMG = f"{SITE}/download/mac"

def inline(t):
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", t)

def parse():
    out, cur = [], None
    for line in (ROOT / "CHANGELOG.md").read_text().splitlines():
        m = re.match(r"## (\d+\.\d+\.\d+) - (\d{4}-\d{2}-\d{2})", line)
        if m: cur = {"v": m[1], "date": m[2], "lines": []}; out.append(cur)
        elif line.startswith("## "): cur = None
        elif cur is not None and line.strip(): cur["lines"].append(line.strip())
    return out

def body(lines):
    items = [f"<li>{inline(l[2:])}</li>" for l in lines if l.startswith("- ")]
    paras = [f"<p>{inline(l)}</p>" for l in lines if not l.startswith("- ")]
    return "".join(paras) + (f"<ul>{''.join(items)}</ul>" if items else "")

def pretty(d): return datetime.date.fromisoformat(d).strftime("%b %-d, %Y")

def main():
    rel = parse()
    if not rel: sys.exit("no releases found in CHANGELOG.md")
    latest = rel[0]
    cards = ""
    for i, r in enumerate(rel):
        gh = f"{REPO}/releases/tag/v{r['v']}"
        badge = '<span class="badge done">Latest</span>' if i == 0 else ""
        cards += (f'<article class="rel" id="v{r["v"]}"><h2>v{r["v"]} {badge}<time datetime="{r["date"]}">{pretty(r["date"])}</time></h2>{body(r["lines"])}'
                  f'<p class="hint"><a href="{gh}" rel="noopener">Release notes on GitHub</a></p></article>')
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "faceframe releases and changelog", "url": f"{SITE}/releases/",
          "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {
              "@type": "SoftwareApplication", "name": "faceframe", "softwareVersion": r["v"], "datePublished": r["date"], "operatingSystem": "macOS 12 or later",
              "url": f"{SITE}/releases/#v{r['v']}", "applicationCategory": "MultimediaApplication"}} for i, r in enumerate(rel)]}}
    desc = f"Every faceframe release and what changed. Latest: v{latest['v']} ({pretty(latest['date'])}). Free open-source Mac app that sorts photos and videos by face."
    page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>faceframe releases and changelog: latest v{latest["v"]}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="author" content="Manish"><meta name="theme-color" content="#0d0e10"><meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<link rel="canonical" href="{SITE}/releases/">
<link rel="alternate" type="application/atom+xml" href="/releases.atom" title="faceframe releases">
<meta property="og:type" content="website"><meta property="og:title" content="faceframe releases and changelog"><meta property="og:description" content="{html.escape(desc)}"><meta property="og:url" content="{SITE}/releases/"><meta property="og:image" content="{SITE}/og.png"><meta property="og:site_name" content="faceframe">
<meta name="twitter:card" content="summary_large_image">
<link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;650&family=Geist+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="/_shared/app.css?v=4"><link rel="stylesheet" href="/landing.css?v=10">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<header class="top">
  <a class="brand" href="/"><img src="/favicon.svg" width="26" height="26" alt="">faceframe</a>
  <span class="spacer"></span>
  <nav class="nav"><a href="/#download">Download</a><a href="/releases/">Releases</a><a href="{REPO}/tree/main/docs">Docs</a></nav>
  <a class="btn" href="{REPO}" rel="noopener">GitHub</a>
</header>
<main id="main" class="wrap rels">
  <h1>Releases</h1>
  <p class="lede">What changed in each version of faceframe. The newest is <strong>v{latest["v"]}</strong>, released {pretty(latest["date"])}.</p>
  <p class="cta"><a class="btn primary lg" href="{DMG}" rel="noopener">Download v{latest["v"]} for Mac</a><span class="hint">Apple Silicon, macOS 12+ · <a href="/releases.atom">Subscribe (Atom feed)</a></span></p>
  {cards}
</main>
<footer class="foot wrap">
  <span>Made by <a href="https://github.com/manish-9245">Manish</a></span>
  <span class="dot">·</span><a href="/">Home</a>
  <span class="dot">·</span><a href="{REPO}">GitHub</a>
  <span class="dot">·</span><span>MIT</span>
</footer>
</body>
</html>
'''
    (ROOT / "landing/releases").mkdir(exist_ok=True)
    (ROOT / "landing/releases/index.html").write_text(page)

    entries = "".join(f'<entry><id>{SITE}/releases/#v{r["v"]}</id><title>faceframe v{r["v"]}</title><updated>{r["date"]}T00:00:00Z</updated>'
                      f'<link href="{SITE}/releases/#v{r["v"]}"/><content type="html">{html.escape(body(r["lines"]))}</content></entry>' for r in rel)
    (ROOT / "landing/releases.atom").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><id>{SITE}/releases/</id><title>faceframe releases</title>'
        f'<link href="{SITE}/releases/"/><link rel="self" href="{SITE}/releases.atom"/><updated>{latest["date"]}T00:00:00Z</updated><author><name>Manish</name></author>{entries}</feed>\n')

    idx = ROOT / "landing/index.html"; s = idx.read_text()
    s = re.sub(r"<span data-ver>[^<]*</span>", f"<span data-ver>v{latest['v']}</span>", s)
    s = re.sub(r"<span data-date>[^<]*</span>", f"<span data-date>{pretty(latest['date'])}</span>", s)
    s = re.sub(r'"softwareVersion": "[^"]*"', f'"softwareVersion": "{latest["v"]}"', s, count=1)
    idx.write_text(s)

    sm = ROOT / "landing/sitemap.xml"; t = sm.read_text()
    t = re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{latest['date']}</lastmod>", t)
    if "/releases/" not in t:
        t = t.replace("</urlset>", f'  <url><loc>{SITE}/releases/</loc><lastmod>{latest["date"]}</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>\n</urlset>')
    sm.write_text(t)
    print(f"releases page: {len(rel)} versions, latest v{latest['v']}")

if __name__ == "__main__": main()
