"""Builds writing/<slug>/index.html, feed.xml and the Writing section of index.html from writing/posts/*.md.

Usage: python3 tools/build_writing.py [YYYY-MM-DD]
Posts dated after the given day (default: today) are left out, so drafts are not published early.
Each post needs an image at writing/img/<slug>.jpg (1200x627).
"""
import datetime, html, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://rauldm.github.io"
today = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
esc = html.escape

def inline(t):
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', esc(t, quote=False))

def body(md):
    out = []
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = block.splitlines()
        if all(re.match(r"\d+\. ", l) for l in lines):
            out.append("<ol>" + "".join(f"<li>{inline(l.split('. ', 1)[1])}</li>" for l in lines) + "</ol>")
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n      ".join(out)

def nice(d):
    p = [int(x) for x in d.split("-")]
    m = datetime.date(p[0], p[1], 1).strftime("%B %Y")
    return f"{p[2]} {m}" if len(p) == 3 else m

posts = []
for f in (ROOT / "writing/posts").glob("*.md"):
    head, md = f.read_text(encoding="utf-8").split("\n\n", 1)
    p = dict(l.split(": ", 1) for l in head.splitlines())
    p.update(slug=f.stem, md=md)
    if p["date"] <= today:
        posts.append(p)
    else:
        shutil.rmtree(ROOT / "writing" / f.stem, ignore_errors=True)
posts.sort(key=lambda p: p["date"], reverse=True)

index = (ROOT / "index.html").read_text(encoding="utf-8")
css = re.search(r"<style>.*?</style>", index, re.S).group(0)
fonts = "\n".join(re.findall(r'<link rel="(?:preconnect|icon)".*?>|<link href="https://fonts.*?>', index))

for p in posts:
    url = f"{SITE}/writing/{p['slug']}/"
    page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(p["title"])} | Raúl Delgado</title>
<meta name="description" content="{esc(p["summary"])}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(p["title"])}">
<meta property="og:description" content="{esc(p["summary"])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/writing/img/{p["slug"]}.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/rss+xml" title="Raúl Delgado" href="/feed.xml">
{fonts}
{css}
</head>
<body>
<header class="bar"><div class="wrap">
  <a class="mark" href="../../" aria-label="Raúl Delgado, home"><i></i>RDM</a>
  <nav class="mono" aria-label="Sections"><a class="cta" href="../../#writing">Writing</a></nav>
</div></header>
<div class="ruler" aria-hidden="true"></div>
<main class="article">
  <p class="eyebrow mono">{esc(p["series"])} / {nice(p["date"])}</p>
  <h1>{esc(p["title"])}</h1>
  <img src="../img/{p["slug"]}.jpg" width="1200" height="627" alt="">
  <div class="text">
      {body(p["md"])}
  </div>
  <div class="actions"><a class="btn btn--solid" href="https://www.linkedin.com/in/rauldm">Discuss it on LinkedIn <span aria-hidden="true">→</span></a><a class="btn btn--ghost" href="../../#writing">More writing</a></div>
</main>
<footer><div class="wrap mono"><span>© Raúl Delgado</span><span>Talent / Operations / AI</span></div></footer>
<script data-goatcounter="https://rauldm.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</body>
</html>
'''
    d = ROOT / "writing" / p["slug"]
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(page, encoding="utf-8")

cards = "\n".join(f'''          <a class="card" href="writing/{p["slug"]}/">
            <img src="writing/img/{p["slug"]}.jpg" width="1200" height="627" alt="" loading="lazy">
            <span class="mono">{esc(p["series"])} / {nice(p["date"])}</span>
            <h3>{esc(p["title"])}</h3>
          </a>''' for p in posts[:6])
index = re.sub(r"(<!-- writing:start -->).*?(<!-- writing:end -->)", lambda m: f"{m[1]}\n{cards}\n          {m[2]}", index, flags=re.S)
(ROOT / "index.html").write_text(index, encoding="utf-8")

def rfc(d):
    p = [int(x) for x in d.split("-")] + [1]
    return datetime.datetime(*p[:3], 9, tzinfo=datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
items = "".join(f'<item><title>{esc(p["title"])}</title><link>{SITE}/writing/{p["slug"]}/</link><guid>{SITE}/writing/{p["slug"]}/</guid><pubDate>{rfc(p["date"])}</pubDate><description>{esc(p["summary"])}</description></item>' for p in posts)
(ROOT / "feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Raúl Delgado</title><link>{SITE}/</link><description>AI, strategy and people</description>{items}</channel></rss>\n', encoding="utf-8")
print(len(posts), "posts:", ", ".join(p["slug"] for p in posts))
