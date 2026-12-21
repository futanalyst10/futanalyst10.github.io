#!/usr/bin/env python3
"""Build the per-article pages, share images, sitemap and robots.txt.

Run from the repo root after adding a post or changing index.html:
    python3 tools/build.py

For every post in posts.json it writes <slug>/index.html: a copy of the app
with that article's title, description and share tags in the <head> and the
article text pre-filled, so Google and link previews (iMessage, Instagram,
WhatsApp, X) see the real article. It also renders og/<slug>.jpg (needs node +
playwright; skipped for images that already exist unless --force).
"""
import html, json, os, re, shutil, subprocess, sys
from datetime import datetime
from zoneinfo import ZoneInfo

SITE = "https://futanalyst.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORCE = "--force" in sys.argv
LEAGUE = {"ucl": "Champions League", "epl": "Premier League", "la-liga": "La Liga", "serie-a": "Serie A",
          "bundesliga": "Bundesliga", "ligue-1": "Ligue 1", "all": "Europe"}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def body_html(body):
    out = []
    for x in re.split(r"\n{2,}", body or ""):
        m = re.match(r"^(#{2,3})\s+(.+)$", x.strip())
        if m:
            out.append(('<h3 class="sub">%s</h3>' if len(m.group(1)) == 2 else '<h4 class="pick">%s</h4>') % esc(m.group(2)))
        else:
            out.append("<p>%s</p>" % esc(x).replace("\n", "<br>"))
    return "".join(out)


def describe(body, n=155):
    body = re.sub(r"(?m)^#{2,3}\s+.*$", "", body or "")
    t = re.sub(r"\s+", " ", body or "").strip()
    if len(t) <= n:
        return t
    cut = t[:n].rsplit(" ", 1)[0].rstrip(",;:.")
    return cut + "…"


def main():
    posts = json.load(open(os.path.join(ROOT, "posts.json"), encoding="utf-8"))["posts"]
    tpl = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    head_end = tpl.index("<title>")
    head_tail = tpl.index("</title>") + len("</title>")
    # strip the home page's own description/share tags from the template head
    pre = re.sub(r'<meta (name="description"|property="og:[^"]+"|name="twitter:[^"]+")[^>]*>\n?|<link rel="canonical"[^>]*>\n?', "", tpl[:head_end])
    # old article folders we generated before (so removed posts disappear)
    manifest = os.path.join(ROOT, "tools", "pages.json")
    old = json.load(open(manifest)) if os.path.exists(manifest) else []
    slugs = []
    cards = []
    for p in posts:
        slug = p.get("slug")
        if not slug or not re.fullmatch(r"[a-z0-9-]+", slug):
            sys.exit("post needs a lowercase slug: %r" % p.get("title"))
        slugs.append(slug)
        url = "%s/%s/" % (SITE, slug)
        img = "%s/og/%s.jpg" % (SITE, slug)
        title = p["title"]
        desc = describe(p.get("body"))
        league = LEAGUE.get(p.get("league"), "")
        ld = {
            "@context": "https://schema.org", "@type": "NewsArticle",
            "headline": title, "description": desc, "image": [img],
            "datePublished": p.get("date"), "dateModified": p.get("date"),
            "author": {"@type": "Person", "name": "Juan Pablo Baquero", "url": SITE + "/#about"},
            "publisher": {"@type": "Organization", "name": "futanalyst10", "url": SITE + "/"},
            "mainEntityOfPage": url, "articleSection": league,
        }
        tags = "\n".join([
            '<base href="/">',
            '<meta name="description" content="%s">' % esc(desc),
            '<link rel="canonical" href="%s">' % url,
            '<meta property="og:type" content="article">',
            '<meta property="og:site_name" content="futanalyst10">',
            '<meta property="og:title" content="%s">' % esc(title),
            '<meta property="og:description" content="%s">' % esc(desc),
            '<meta property="og:url" content="%s">' % url,
            '<meta property="og:image" content="%s">' % img,
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="630">',
            '<meta property="article:published_time" content="%s">' % esc(p.get("date")),
            '<meta property="article:author" content="Juan Pablo Baquero">',
            '<meta name="twitter:card" content="summary_large_image">',
            '<meta name="twitter:title" content="%s">' % esc(title),
            '<meta name="twitter:description" content="%s">' % esc(desc),
            '<meta name="twitter:image" content="%s">' % img,
            '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"),
            '<script>window.__SLUG__ = %s;</script>' % json.dumps(slug),
            "<title>%s · futanalyst10</title>" % esc(title),
        ])
        paras = body_html(p.get("body"))
        pre_article = ('<article class="story"><div class="meta"><span class="chip kind">Decrypting Fútbol</span>'
                       '<span class="chip">%s</span><span>By Juan Pablo Baquero</span></div>'
                       '<h1 class="story-h">%s</h1><div class="body story-body">%s</div></article>') % (esc(league), esc(title), paras)
        page = pre + tags + tpl[head_tail:]
        page = re.sub(r'(<div class="wrap" id="view">).*?(</div>\n</main>)', lambda m: m.group(1) + "\n    " + pre_article + "\n  " + m.group(2), page, count=1, flags=re.S)
        d = os.path.join(ROOT, slug)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page)
        cards.append({"slug": slug, "title": title, "league": league,
                      "date": datetime.fromisoformat(p["date"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York")).strftime("%b %-d, %Y")})

    for s in old:
        if s not in slugs and os.path.isdir(os.path.join(ROOT, s)):
            shutil.rmtree(os.path.join(ROOT, s))
    json.dump(slugs, open(manifest, "w"), indent=1)

    # sitemap + robots
    latest = max((p.get("date") or "")[:10] for p in posts)
    urls = ['  <url><loc>%s/</loc><lastmod>%s</lastmod></url>' % (SITE, latest)]
    urls += ['  <url><loc>%s/penalties/</loc></url>' % SITE]
    urls += ['  <url><loc>%s/%s/</loc><lastmod>%s</lastmod></url>' % (SITE, p["slug"], (p.get("date") or "")[:10]) for p in posts]
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
    open(os.path.join(ROOT, "robots.txt"), "w").write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE)

    # share images
    todo = [c for c in cards if FORCE or not os.path.exists(os.path.join(ROOT, "og", c["slug"] + ".jpg"))]
    if FORCE or not os.path.exists(os.path.join(ROOT, "og", "home.jpg")):
        todo.append({"slug": "home"})
    if todo:
        os.makedirs(os.path.join(ROOT, "og"), exist_ok=True)
        try:
            subprocess.run(["node", os.path.join(ROOT, "tools", "og.js"), ROOT, json.dumps(todo)], check=True)
        except Exception as e:
            print("share images skipped:", e)
    print("built %d article pages, sitemap.xml, robots.txt; %d share images" % (len(slugs), len(todo)))


if __name__ == "__main__":
    main()
