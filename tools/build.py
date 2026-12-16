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
:root{--g9:#062a1f;--g8:#0b3d2e;--g7:#0f5132;--g6:#167a4a;--mint:#b7f5c8;--amber:#ffc94d;--bg:#f7f5ef;--ink:#14161a;--muted:#5b6170;--line:#e6e1d6;--card:#fff}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg);line-height:1.7;-webkit-font-smoothing:antialiased}
h1,h2,h3,.logo{font-family:"Plus Jakarta Sans",Inter,system-ui,sans-serif;letter-spacing:-.025em}a{color:var(--g6)}img{max-width:100%;display:block}
.wrap{max-width:1120px;margin:0 auto;padding:0 22px}
header{position:sticky;top:0;z-index:20;background:rgba(247,245,239,.82);backdrop-filter:saturate(1.4) blur(12px);border-bottom:1px solid rgba(0,0,0,.06)}
header .wrap{display:flex;justify-content:space-between;align-items:center;height:66px}
.logo{display:flex;align-items:center;gap:10px;font-weight:800;font-size:19px;color:var(--ink);text-decoration:none}
.mark{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,var(--g6),var(--g8));color:var(--mint);display:grid;place-items:center;font-size:14px;font-weight:800;box-shadow:0 4px 14px rgba(15,81,50,.35)}
nav a{color:var(--ink);text-decoration:none;font-weight:600;font-size:15px;margin-left:22px;opacity:.75}nav a:hover{opacity:1}
.btn{display:inline-flex;align-items:center;gap:8px;padding:14px 24px;border-radius:999px;font-weight:700;text-decoration:none;transition:transform .15s,box-shadow .15s}
.btn:hover{transform:translateY(-2px)}.btn-amber{background:var(--amber);color:#1b1400!important;box-shadow:0 8px 24px rgba(255,201,77,.35)}
.btn-ghost{color:#fff!important;border:1.5px solid rgba(255,255,255,.35)}.btn-green{background:linear-gradient(135deg,var(--g6),var(--g7));color:#fff!important;box-shadow:0 8px 22px rgba(22,122,74,.3)}
.hero{position:relative;overflow:hidden;color:#fff;background:radial-gradient(1200px 500px at 85% -10%,#1f9a5e 0%,transparent 60%),linear-gradient(160deg,var(--g8),var(--g9))}
.hero:before{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.05) 1px,transparent 1px);background-size:44px 44px;mask-image:linear-gradient(180deg,#000,transparent 85%)}
.hero .wrap{position:relative;display:grid;grid-template-columns:1.15fr .85fr;gap:48px;align-items:center;padding-top:84px;padding-bottom:96px}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:var(--mint);background:rgba(183,245,200,.12);border:1px solid rgba(183,245,200,.25);padding:6px 12px;border-radius:999px}
.hero h1{font-size:clamp(38px,5.6vw,64px);line-height:1.04;margin:20px 0 18px}.hero h1 em{font-style:normal;color:var(--amber)}
.hero p.sub{font-size:19px;color:#cfe9da;max-width:540px;margin:0 0 30px}.actions{display:flex;gap:12px;flex-wrap:wrap}
.trust{display:flex;gap:22px;flex-wrap:wrap;margin-top:30px;font-size:14px;color:#cfe9da}.trust span:before{content:"✓";color:var(--mint);font-weight:800;margin-right:7px}
.stack{position:relative;height:460px}.stack img{position:absolute;width:62%;border-radius:18px;box-shadow:0 30px 60px rgba(0,0,0,.45)}
.stack img:nth-child(1){left:2%;top:40px;transform:rotate(-7deg)}.stack img:nth-child(2){right:2%;top:0;transform:rotate(6deg)}
section{padding:84px 0}.sec-head{display:flex;justify-content:space-between;align-items:end;gap:20px;margin-bottom:34px}
.sec-head h2{font-size:clamp(28px,3.4vw,40px);margin:6px 0 0;line-height:1.1}.kicker{color:var(--g6);font-weight:800;font-size:13px;letter-spacing:.08em;text-transform:uppercase}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}
.card{display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:20px;overflow:hidden;text-decoration:none;color:inherit;transition:transform .2s,box-shadow .2s}
.card:hover{transform:translateY(-6px);box-shadow:0 22px 44px rgba(20,22,26,.12)}.card .thumb{aspect-ratio:4/3;overflow:hidden;background:var(--g8)}
.thumb{display:flex;flex-direction:column;justify-content:flex-end;padding:26px;position:relative}.thumb:before{content:"";position:absolute;left:26px;top:26px;width:44px;height:6px;border-radius:4px;background:var(--acc)}.thumb b{font-family:"Plus Jakarta Sans",Inter,sans-serif;font-size:30px;line-height:1.08;letter-spacing:-.03em;color:var(--fg);transition:transform .3s}.card:hover .thumb b{transform:translateY(-4px)}.card .t-green{--acc:#b7f5c8;--fg:#fff;background:radial-gradient(400px 200px at 100% 0,#1f9a5e,transparent 70%),#0f5132}.card .t-dark{--acc:#ffc94d;--fg:#fff;background:radial-gradient(400px 200px at 100% 0,#3a3f4a,transparent 70%),#14161a}.card .t-cream{--acc:#0f5132;--fg:#1b1b1b;background:radial-gradient(400px 200px at 100% 0,#f3e2b0,transparent 70%),#fbf4e6}
.card .body{padding:22px 22px 24px;display:flex;flex-direction:column;flex:1}.tag{align-self:flex-start;font-size:12px;font-weight:700;color:var(--g7);background:#e3f6e9;padding:4px 10px;border-radius:999px;margin-bottom:12px}
.card h3{font-size:20px;line-height:1.3;margin:0 0 10px}.card p{color:var(--muted);margin:0 0 16px;font-size:15.5px}.more{margin-top:auto;font-weight:700;color:var(--g6)}
.tools{background:#fff;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.tgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}.tool{border:1px solid var(--line);border-radius:18px;padding:22px;background:var(--bg)}
.tool .ic{width:46px;height:46px;border-radius:14px;display:grid;place-items:center;font-size:22px;margin-bottom:14px}.tool h3{margin:0 0 6px;font-size:18px}.tool p{margin:0;color:var(--muted);font-size:15px}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;counter-reset:s}.step{position:relative;padding:28px;border-radius:20px;background:#fff;border:1px solid var(--line)}
.step:before{counter-increment:s;content:counter(s);display:grid;place-items:center;width:42px;height:42px;border-radius:12px;background:var(--g8);color:var(--mint);font-weight:800;margin-bottom:16px;font-family:"Plus Jakarta Sans",Inter,sans-serif}
.step h3{margin:0 0 6px}.step p{margin:0;color:var(--muted)}
.band{border-radius:28px;padding:56px;color:#fff;background:radial-gradient(600px 300px at 90% 0%,#1f9a5e,transparent 60%),linear-gradient(135deg,var(--g8),var(--g9));display:flex;justify-content:space-between;align-items:center;gap:30px;flex-wrap:wrap}
.band h2{margin:0 0 8px;font-size:clamp(26px,3vw,36px)}.band p{margin:0;color:#cfe9da}
footer{background:var(--g9);color:#a9c7b6;padding:44px 0;font-size:14px;margin-top:84px}footer a{color:#fff}footer .wrap{display:flex;justify-content:space-between;gap:24px;flex-wrap:wrap}
.ahero{color:#fff;background:radial-gradient(900px 400px at 90% -20%,#1f9a5e,transparent 60%),linear-gradient(160deg,var(--g8),var(--g9));padding:56px 0 64px}
.crumbs{font-size:14px;color:#a9d9bd}.crumbs a{color:#cfe9da;text-decoration:none}.ahero h1{font-size:clamp(32px,4.6vw,52px);line-height:1.1;margin:14px 0 14px;max-width:860px}
.ahero .lede{font-size:19px;color:#cfe9da;max-width:720px;margin:0 0 18px}.meta{display:flex;gap:16px;font-size:14px;color:#a9d9bd}
.layout{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:56px;padding-top:48px}.content{font-size:18px;max-width:700px}
.content h2{font-size:28px;margin:44px 0 10px;line-height:1.2}.content p{margin:0 0 18px}.content ul,.content ol{padding-left:0;margin:0 0 22px;list-style:none}
.content li{position:relative;padding:8px 0 8px 36px;border-bottom:1px dashed var(--line)}.content ul li:before{content:"✓";position:absolute;left:0;top:9px;width:24px;height:24px;border-radius:8px;background:#e3f6e9;color:var(--g7);font-weight:800;font-size:13px;display:grid;place-items:center}
.content ol{counter-reset:o}.content ol li:before{counter-increment:o;content:counter(o);position:absolute;left:0;top:9px;width:24px;height:24px;border-radius:8px;background:var(--g8);color:var(--mint);font-weight:800;font-size:13px;display:grid;place-items:center}
.disc{font-size:14px;background:#fff8e6;border:1px solid #f3e2b0;padding:12px 16px;border-radius:12px;color:#5a4a12;margin-bottom:28px}
.ctabox{display:flex;justify-content:space-between;align-items:center;gap:18px;flex-wrap:wrap;margin:28px 0;padding:22px 24px;border-radius:18px;background:linear-gradient(135deg,#eafaf0,#fff);border:1px solid #cdeedb}
.ctabox strong{display:block;font-family:"Plus Jakarta Sans",Inter,sans-serif;font-size:18px}.ctabox span{color:var(--muted);font-size:15px}
.pc{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:10px 0 26px}.pc>div{background:#fff;border-radius:18px;padding:20px 22px;border:1px solid var(--line);border-top:5px solid var(--g6)}
.pc>div.con{border-top-color:var(--amber)}.pc h3{margin:0 0 6px;font-size:18px}.pc li{font-size:16px}.pc .con li:before{content:"!";background:#fff1cc;color:#8a5a00}
aside .sticky{position:sticky;top:90px}aside img{border-radius:18px;box-shadow:0 20px 40px rgba(20,22,26,.15)}
.side{margin-top:18px;background:#fff;border:1px solid var(--line);border-radius:18px;padding:22px}.side h3{margin:0 0 6px;font-size:18px}.side p{margin:0 0 14px;color:var(--muted);font-size:15px}.side .btn{width:100%;justify-content:center}
.related{margin-top:64px}
@media(max-width:900px){.hero .wrap,.layout{grid-template-columns:1fr}.stack{display:none}.grid,.tgrid,.steps{grid-template-columns:1fr 1fr}aside{order:-1}aside .sticky{position:static}aside img{display:none}}
@media(max-width:600px){.grid,.tgrid,.steps,.pc{grid-template-columns:1fr}nav a:not(:last-child){display:none}.band{padding:34px}section{padding:60px 0}.hero .wrap{padding-top:56px;padding-bottom:64px}}
"""

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet">'

def page(title, desc, body, path, og_image=None):
    og = f'<meta property="og:image" content="{SITE}/{og_image}">' if og_image else ""
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<meta name="p:domain_verify" content="{CFG.get('pinterest_verify','')}"><meta name="google-site-verification" content="{CFG.get('google_verify','')}"><meta name="description" content="{html.escape(desc)}"><link rel="canonical" href="{SITE}/{path}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">{og}
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="{SITE}/feed.xml">{FONTS}
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='16' fill='%230f5132'/><text x='32' y='42' font-size='28' font-family='Arial' font-weight='700' fill='%23b7f5c8' text-anchor='middle'>$0</text></svg>">
<style>{CSS}</style></head><body>
<header><div class="wrap"><a class="logo" href="{SITE}/"><span class="mark">$0</span>{NAME}</a><nav><a href="{SITE}/#guides">Guides</a><a href="{SITE}/#toolkit">Free toolkit</a><a href="{SITE}/disclosure.html">Disclosure</a></nav></div></header>
<main>{body}</main>
<footer><div class="wrap"><div><strong style="color:#fff">{NAME}</strong><br>Honest guides for starting online with no budget.</div><div style="max-width:520px">{DISCLOSURE} <a href="{SITE}/disclosure.html">Read more</a></div><div>© {datetime.now().year} {NAME}</div></div></footer></body></html>"""

def cta(label, link=None, note="Free plan · no credit card needed"):
    return (f'<div class="ctabox"><div><strong>{html.escape(label)}</strong><span>{html.escape(note)}</span></div>'
            f'<a class="btn btn-green" href="{html.escape(link or AFF)}" rel="sponsored nofollow noopener" target="_blank">{html.escape(label)} →</a></div>')

def render_body(blocks, link=None, note=None):
    out = []
    for kind, val in blocks:
        if kind == "p": out.append(f"<p>{html.escape(val)}</p>")
        elif kind == "h2": out.append(f"<h2>{html.escape(val)}</h2>")
        elif kind in ("ul", "ol"): out.append(f"<{kind}>" + "".join(f"<li>{html.escape(i)}</li>" for i in val) + f"</{kind}>")
        elif kind == "cta": out.append(cta(val, link, note) if note else cta(val, link))
        elif kind == "pros": out.append('<div class="pc"><div><h3>✅ Pros</h3><ul>' + "".join(f"<li>{html.escape(i)}</li>" for i in val) + "</ul></div>")
        elif kind == "cons": out.append('<div class="con"><h3>⚠️ Cons</h3><ul>' + "".join(f"<li>{html.escape(i)}</li>" for i in val) + "</ul></div></div>")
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
    gv = CFG.get("google_verify_file")
    if gv: open(os.path.join(OUT, gv), "w").write(f"google-site-verification: {gv}")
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
        a["_img"] = imgs[0]
    E = html.escape
    def card(a):
        return (f'<a class="card" href="{SITE}/{a["slug"]}.html"><div class="thumb t-{a["pins"][0]["theme"]}"><b>{E(a["pins"][0]["headline"])}</b></div>'
                f'<div class="body"><span class="tag">{E(a.get("tag", "Guide"))}</span><h3>{E(a["title"])}</h3><p>{E(a["description"])}</p>'
                f'<span class="more">Read the guide →</span></div></a>')
    def words(a):
        n = 0
        for k, v in a["body"]:
            n += len((" ".join(v) if isinstance(v, list) else v).split())
        return n
    for a in arts:
        mins = max(2, round(words(a) / 200))
        others = [x for x in arts if x is not a][:3]
        body = (f'<div class="ahero"><div class="wrap"><div class="crumbs"><a href="{SITE}/">Home</a> / {E(a.get("tag", "Guide"))}</div>'
                f'<h1>{E(a["title"])}</h1><p class="lede">{E(a["description"])}</p>'
                f'<div class="meta"><span>Updated {a["date"]}</span><span>· {mins} min read</span></div></div></div>'
                f'<div class="wrap layout"><article class="content"><p class="disc">{DISCLOSURE}</p>{render_body(a["body"], a.get("aff"), a.get("cta_note"))}</article>'
                f'<aside><div class="sticky"><img src="{SITE}/{a["_img"]}" alt="{E(a["title"])}">'
                f'<div class="side"><h3>{E(a.get("side_title", "Start free today"))}</h3><p>{E(a.get("side_text", "Build your page, email list and first offer on systeme.io's free plan. No credit card needed."))}</p>'
                f'<a class="btn btn-green" href="{E(a.get("aff") or AFF)}" rel="sponsored nofollow noopener" target="_blank">{E(a.get("side_btn", "Try it free →"))}</a></div></div></aside></div>'
                + (f'<div class="wrap related"><div class="sec-head"><div><span class="kicker">Keep reading</span><h2>More free guides</h2></div></div>'
                   f'<div class="grid">{"".join(card(x) for x in others)}</div></div>' if others else ""))
        open(os.path.join(OUT, a["slug"] + ".html"), "w").write(page(a["title"], a["description"], body, a["slug"] + ".html", a["_img"]))
    stack = "".join(f'<img src="{SITE}/{a["_img"]}" alt="">' for a in arts[:2])
    tools = [("🚀", "#e3f6e9", "systeme.io", "Pages, email list and a course on one free plan."),
             ("🎨", "#fff1cc", "Canva free", "Design pins, posts and simple mockups at no cost."),
             ("📌", "#ffe3e3", "Pinterest", "A free business account that sends visitors for months."),
             ("📊", "#e4ecff", "Google Sheets", "Track leads and sales before paying for a CRM.")]
    home = (f'<div class="hero"><div class="wrap"><div><span class="eyebrow">● New guides every week</span>'
            f'<h1>Start your online business with <em>$0</em>.</h1>'
            f'<p class="sub">{E(CFG["tagline"])} Real free plans, honest pros and cons, and step-by-step setups you can copy today.</p>'
            f'<div class="actions"><a class="btn btn-amber" href="#guides">Read the free guides →</a><a class="btn btn-ghost" href="#toolkit">See the $0 toolkit</a></div>'
            f'<div class="trust"><span>No credit card needed</span><span>Honest pros &amp; cons</span><span>Beginner friendly</span></div></div>'
            f'<div class="stack">{stack}</div></div></div>'
            f'<section id="guides"><div class="wrap"><div class="sec-head"><div><span class="kicker">Latest guides</span><h2>Learn it, then launch it</h2></div></div>'
            f'<div class="grid">{"".join(card(a) for a in arts)}</div></div></section>'
            f'<section id="toolkit" class="tools"><div class="wrap"><div class="sec-head"><div><span class="kicker">The $0 toolkit</span><h2>Everything you need, nothing you pay for</h2></div></div>'
            f'<div class="tgrid">' + "".join(f'<div class="tool"><div class="ic" style="background:{bg}">{ic}</div><h3>{t}</h3><p>{d}</p></div>' for ic, bg, t, d in tools) + '</div></div></section>'
            f'<section><div class="wrap"><div class="sec-head"><div><span class="kicker">How it works</span><h2>From zero to first sale</h2></div></div>'
            f'<div class="steps"><div class="step"><h3>Pick one small offer</h3><p>A checklist, template or mini course that solves one clear problem.</p></div>'
            f'<div class="step"><h3>Build it on free tools</h3><p>Landing page, email list and checkout without spending a cent.</p></div>'
            f'<div class="step"><h3>Bring free traffic</h3><p>Pinterest pins and search-friendly guides that keep sending visitors.</p></div></div>'
            f'<div style="margin-top:56px" class="band"><div><h2>Ready to start for free?</h2><p>Open a free systeme.io account. No card, no trial countdown.</p></div>'
            f'<a class="btn btn-amber" href="{E(AFF)}" rel="sponsored nofollow noopener" target="_blank">Create my free account →</a></div></div></section>')
    open(os.path.join(OUT, "index.html"), "w").write(page(NAME + " | Start an online business with $0", CFG["tagline"], home, ""))
    open(os.path.join(OUT, "disclosure.html"), "w").write(page("Affiliate disclosure", "How this site earns money",
        f'<div class="ahero"><div class="wrap"><h1>Affiliate disclosure</h1><p class="lede">How {NAME} earns money.</p></div></div>'
        f'<div class="wrap layout"><article class="content"><p>{DISCLOSURE}</p><p>I only recommend tools I\'d suggest to a friend starting with no budget. '
        "Prices and plan limits change, so always check the provider's own site before you buy.</p></article></div>", "disclosure.html"))
    items = "".join(f"<item><title>{html.escape(a['title'])}</title><link>{SITE}/{a['slug']}.html</link><guid>{SITE}/{a['slug']}.html</guid>"
                    f"<pubDate>{format_datetime(datetime.strptime(a['date'], '%Y-%m-%d'))}</pubDate><description>{html.escape(a['description'])}</description>"
                    f'<enclosure url="{SITE}/pins/{a["slug"]}-1.png" type="image/png" length="0"/></item>' for a in arts)
    open(os.path.join(OUT, "feed.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{NAME}</title>'
        f"<link>{SITE}/</link><description>{html.escape(CFG['tagline'])}</description>{items}</channel></rss>")
    urls = [f"{SITE}/"] + [f"{SITE}/{a['slug']}.html" for a in arts] + [f"{SITE}/disclosure.html"]
    open(os.path.join(OUT, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    with open(os.path.join(ROOT, "pinterest-bulk-upload.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"Built {len(arts)} articles, {len(rows)} pins -> {OUT}")

if __name__ == "__main__":
    main()
