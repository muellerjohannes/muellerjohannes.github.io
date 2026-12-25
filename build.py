"""Build the public files in dist/ from the same sources as the CV."""

import json
import re
import shutil
import sys
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from string import Template

import markdown

ROOT = Path(__file__).resolve().parent
PAGES = ROOT / "_pages"
OUT = ROOT / "dist"
SITE = "https://muellerjohannes.github.io"
MENU = {"/": "Home", "/publications/": "Publications", "/activities/": "Activities",
        "/teaching/": "Teaching", "/cv/": "CV"}

sys.path.insert(0, str(ROOT / "markdown_generator"))
import pubsFromBib as papers
import render_talks as talks


def write(path, content):
    target = OUT / path.lstrip("/")
    if path.endswith("/"):
        target /= "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def redirect(old, new):
    write(old, f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={new}">'
               f'<link rel="canonical" href="{SITE}{new}"><title>Moved</title><a href="{new}">Continue</a>')


def publications():
    groups = papers.publications()
    labels = {"preprint": "Preprints", "published": "Published papers", "workshop": "Workshop papers"}
    html = []
    for kind, entries in groups.items():
        if not entries:
            continue
        heading = labels[kind]
        html.append(f'<h2 id="{heading.lower().replace(" ", "-")}">{heading}</h2><ul class="entries">')
        for slug, title, authors, venue, url in entries:
            # Preserve the old paper URLs without maintaining one source file per paper.
            redirect(f"/publication/{slug}.html", f"/publications/#{slug}")
            link = escape(title)
            if url.startswith(("https://", "http://")):
                link = f'<a href="{escape(url)}">{link}</a>'
            html.append(f'<li id="{slug}">{link}\n<div class="byline">{escape(authors)}</div>\n'
                        f'<div class="venue">{escape(venue)}</div></li>')
        html.append("</ul>")
    return "\n".join(html)


def content(name):
    if name == "publications":
        return publications()
    source = (PAGES / f"{name}.md").read_text(encoding="utf-8")
    if name == "home":
        news = (PAGES / "news.md").read_text(encoding="utf-8").splitlines()
        items = [line for line in news if line.startswith("* ")][:5]
        source += "\n## News\n\n" + "\n".join(items)
    if name == "activities":
        events = talks.merge_calendar_talks(talks.load_talks(), talks.load_calendar_events())
        source = source.replace("## Talks\n", "## Talks\n\n" + talks.render_block(events) + "\n")
    # Hide the calendar and news editors' markers.
    source = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    return markdown.markdown(source, extensions=["toc", "smarty"])


def build():
    layout = Template((PAGES / "layout.html").read_text(encoding="utf-8"))
    pages = {**MENU, "/notes/": "Notes", "/terms/": "About this site", "/404.html": "Page not found"}
    for path, title in pages.items():
        name = path.strip("/").removesuffix(".html") or "home"
        menu = []
        for url, label in MENU.items():
            current = ' aria-current="page"' if path == url else ""
            menu.append(f'<a href="{url}"{current}>{label}</a>')
        write(path, layout.substitute(title=title, canonical=SITE + path, section=name if path in MENU else "other",
                                      menu="\n    ".join(menu), content=content(name)))

    redirects = {"/about/": "/", "/about.html": "/", "/research/": "/", "/talks/": "/activities/"}
    for path, target in redirects.items():
        redirect(path, target)
    write("redirects.json", json.dumps({k: SITE + v for k, v in redirects.items()}))

    # Preserve the previous empty Atom feed for existing readers.
    updated = datetime.now(timezone.utc).isoformat(timespec="seconds")
    write("feed.xml", f'<feed xmlns="http://www.w3.org/2005/Atom"><title>Johannes Müller</title>'
                      f'<link href="{SITE}/feed.xml" rel="self"/><id>{SITE}/feed.xml</id>'
                      f'<updated>{updated}</updated></feed>')
    paths = [path for path in pages if path != "/404.html"]
    paths.extend("/files/" + p.name for p in sorted((ROOT / "files").glob("*.pdf")))
    urls = "".join(f"<url><loc>{SITE}{escape(path)}</loc></url>\n" for path in paths)
    write("sitemap.xml", f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    write("robots.txt", f"Sitemap: {SITE}/sitemap.xml\n")
    write(".nojekyll", "")
    for asset in ("site.css", "site.js"):
        write("assets/" + asset, (PAGES / asset).read_text(encoding="utf-8"))
    (OUT / "files").mkdir(exist_ok=True)
    for pdf in (ROOT / "files").glob("*.pdf"):
        shutil.copyfile(pdf, OUT / "files" / pdf.name)


if __name__ == "__main__":
    build()
    print("Built dist/")
