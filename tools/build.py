#!/usr/bin/env python3
"""Build the ZeroBudgetStack site, RSS feed, Pinterest pin images and bulk-upload CSV.

Usage: python3 tools/build.py   (run from the project root)
Edit config.json to set your site URL and affiliate link, add articles to
content/articles.json, then rebuild. Output goes to docs/ (GitHub Pages folder).
"""
import csv, html, json, os, shutil, textwrap
from datetime import datetime, timedelta
from email.utils import format_datetime
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config.json")))
ARTICLES = json.load(open(os.path.join(ROOT, "content", "articles.json")))
OUT = os.path.join(ROOT, "docs")
SITE = CFG["site_url"].rstrip("/")
AFF = CFG["affiliate_link"]
NAME = CFG["site_name"]

FONT_DIR = "/usr/share/fonts/opentype/inter/"
def font(w, s):
    for p in (FONT_DIR + f"Inter-{w}.otf", f"fonts/Inter-{w}.otf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, s)
    return ImageFont.load_default(s)

THEMES = {
    "green": {"bg": "#0F5132", "fg": "#FFFFFF", "accent": "#B7F5C8", "sub": "#D9F7E3"},
    "dark":  {"bg": "#14161A", "fg": "#FFFFFF", "accent": "#FFC94D", "sub": "#C9CDD4"},
    "cream": {"bg": "#FBF4E6", "fg": "#1B1B1B", "accent": "#0F5132", "sub": "#4A4A4A"},
}

DISCLOSURE = ("Disclosure: some links on this page are affiliate links. If you sign up or buy "
              "through them, I may earn a commission at no extra cost to you.")

CSS = """
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1b1b1b;background:#fbf8f2;line-height:1.65}
a{color:#0f5132}header,footer{background:#0f5132;color:#fff}header a,footer a{color:#fff;text-decoration:none}
.wrap{max-width:720px;margin:0 auto;padding:0 20px}header .wrap{display:flex;justify-content:space-between;align-items:center;height:64px}
.logo{font-weight:800;letter-spacing:-.02em;font-size:20px}main{padding:40px 0 64px}h1{font-size:clamp(28px,5vw,40px);line-height:1.15;letter-spacing:-.02em;margin:0 0 12px}
h2{font-size:24px;margin:36px 0 8px;letter-spacing:-.01em}.lede{font-size:19px;color:#4a4a4a}.disc{font-size:14px;background:#fff4d6;border:1px solid #f0dfa8;padding:10px 14px;border-radius:8px;color:#5a4a12}
.cta{display:inline-block;background:#0f5132;color:#fff!important;text-decoration:none;font-weight:700;padding:14px 22px;border-radius:10px;margin:12px 0}.cta:hover{background:#0b3d26}
.pc{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:16px 0}.pc div{background:#fff;border-radius:10px;padding:14px 18px;border:1px solid #e8e2d6}.pc h3{margin:0 0 6px;font-size:16px}
.card{display:block;background:#fff;border:1px solid #e8e2d6;border-radius:12px;padding:20px;margin:14px 0;text-decoration:none;color:inherit}.card h2{margin:0 0 6px;font-size:21px;color:#0f5132}
.meta{color:#777;font-size:14px}footer{padding:24px 0;font-size:14px}@media(max-width:560px){.pc{grid-template-columns:1fr}}
"""

def page(title, desc, body, path, og_image=None):
    og = f'<meta property="og:image" content="{SITE}/{og_image}">' if og_image else ""
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<meta name="p:domain_verify" content="{CFG.get('pinterest_verify','')}"><meta name="description" content="{html.escape(desc)}"><link rel="canonical" href="{SITE}/{path}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">{og}
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="{SITE}/feed.xml">
<style>{CSS}</style></head><body>
<header><div class="wrap"><a class="logo" href="{SITE}/">{NAME}</a><a href="{SITE}/disclosure.html">Disclosure</a></div></header>
<main><div class="wrap">{body}</div></main>
<footer><div class="wrap">© {datetime.now().year} {NAME} · {DISCLOSURE}</div></footer></body></html>"""

def cta(label):
    return f'<p><a class="cta" href="{html.escape(AFF)}" rel="sponsored nofollow noopener" target="_blank">{html.escape(label)} →</a></p>'

def render_body(blocks):
    out = []
    for kind, val in blocks:
        if kind == "p": out.append(f"<p>{html.escape(val)}</p>")
        elif kind == "h2": out.append(f"<h2>{html.escape(val)}</h2>")
        elif kind in ("ul", "ol"): out.append(f"<{kind}>" + "".join(f"<li>{html.escape(i)}</li>" for i in val) + f"</{kind}>")
        elif kind == "cta": out.append(cta(val))
        elif kind == "pros": out.append('<div class="pc"><div><h3>✅ Pros</h3><ul>' + "".join(f"<li>{html.escape(i)}</li>" for i in val) + "</ul></div>")
        elif kind == "cons": out.append('<div><h3>⚠️ Cons</h3><ul>' + "".join(f"<li>{html.escape(i)}</li>" for i in val) + "</ul></div></div>")
    return "\n".join(out)

def wrap_text(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur)
    return lines

def make_pin(headline, sub, theme, path):
    th = THEMES[theme]; W, H = 1000, 1500
    im = Image.new("RGB", (W, H), th["bg"]); d = ImageDraw.Draw(im)
    pad = 90
    size = 130
    while True:
        f = font("ExtraBold", size); lines = wrap_text(d, headline, f, W - 2 * pad)
        if len(lines) <= 4 or size <= 76: break
        size -= 6
    fs = font("Medium", 54); sublines = wrap_text(d, sub, fs, W - 2 * pad)
    block = len(lines) * int(size * 1.12) + 50 + len(sublines) * 70
    y = max(230, (150 + (H - 380)) // 2 - block // 2)
    d.rounded_rectangle([pad, y - 80, pad + 140, y - 64], radius=8, fill=th["accent"])
    for ln in lines:
        d.text((pad, y), ln, font=f, fill=th["fg"]); y += int(size * 1.12)
    y += 50
    for ln in sublines:
        d.text((pad, y), ln, font=fs, fill=th["sub"]); y += 70
    # bottom button + brand
    bf = font("Bold", 44); label = "Read the free guide →"
    bw = d.textlength(label, font=bf) + 80
    d.rounded_rectangle([pad, H - 330, pad + bw, H - 230], radius=50, fill=th["accent"])
    d.text((pad + 40, H - 305), label, font=bf, fill=th["bg"])
    d.text((pad, H - 150), NAME, font=font("Bold", 40), fill=th["fg"])
    im.save(path)

def main():
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "pins"))
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    arts = sorted(ARTICLES, key=lambda a: a["date"], reverse=True)
    rows, start = [], datetime.strptime(CFG["first_publish_date"], "%Y-%m-%d")
    pin_i = 0
    for a in arts:
        imgs = []
        for j, p in enumerate(a["pins"]):
            fn = f"pins/{a['slug']}-{j + 1}.png"; make_pin(p["headline"], p["sub"], p["theme"], os.path.join(OUT, fn)); imgs.append(fn)
            when = start + timedelta(days=pin_i, hours=CFG["publish_hour"]); pin_i += 1
            rows.append({"Title": p["headline"][:100], "Media URL": f"{SITE}/{fn}", "Pinterest board": CFG["pinterest_board"],
                         "Thumbnail": "", "Description": (a["description"] + " #affiliate")[:500],
                         "Link": f"{SITE}/{a['slug']}.html", "Publish date": when.strftime("%Y-%m-%dT%H:%M:%S"), "Keywords": a["keywords"]})
        body = (f'<p class="meta">{a["date"]}</p><h1>{html.escape(a["title"])}</h1><p class="lede">{html.escape(a["description"])}</p>'
                f'<p class="disc">{DISCLOSURE}</p>' + render_body(a["body"]))
        open(os.path.join(OUT, a["slug"] + ".html"), "w").write(page(a["title"], a["description"], body, a["slug"] + ".html", imgs[0]))
    cards = "".join(f'<a class="card" href="{SITE}/{a["slug"]}.html"><h2>{html.escape(a["title"])}</h2><p>{html.escape(a["description"])}</p></a>' for a in arts)
    open(os.path.join(OUT, "index.html"), "w").write(page(NAME + " | Start online with $0", CFG["tagline"],
        f'<h1>{NAME}</h1><p class="lede">{html.escape(CFG["tagline"])}</p>{cards}', ""))
    open(os.path.join(OUT, "disclosure.html"), "w").write(page("Affiliate disclosure", "How this site earns money",
        f"<h1>Affiliate disclosure</h1><p>{DISCLOSURE}</p><p>I only recommend tools I'd suggest to a friend starting with no budget. "
        "Prices and plan limits change, so always check the provider's own site before you buy.</p>", "disclosure.html"))
    items = "".join(f"<item><title>{html.escape(a['title'])}</title><link>{SITE}/{a['slug']}.html</link><guid>{SITE}/{a['slug']}.html</guid>"
                    f"<pubDate>{format_datetime(datetime.strptime(a['date'], '%Y-%m-%d'))}</pubDate><description>{html.escape(a['description'])}</description>"
                    f'<enclosure url="{SITE}/pins/{a["slug"]}-1.png" type="image/png" length="0"/></item>' for a in arts)
    open(os.path.join(OUT, "feed.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{NAME}</title>'
        f"<link>{SITE}/</link><description>{html.escape(CFG['tagline'])}</description>{items}</channel></rss>")
    with open(os.path.join(ROOT, "pinterest-bulk-upload.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"Built {len(arts)} articles, {len(rows)} pins -> {OUT}")

if __name__ == "__main__":
    main()
