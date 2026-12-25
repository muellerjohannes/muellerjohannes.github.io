"""Build the static site in dist/."""

import json
import re
import shutil
import sys
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from string import Template
from xml.etree import ElementTree as ET

import markdown
from markdown.treeprocessors import Treeprocessor

ROOT = Path(__file__).resolve().parent
PAGES = ROOT / "pages"
OUT = ROOT / "dist"
SITE = "https://muellerjohannes.github.io"
MENU = {"/": "Home", "/publications/": "Publications", "/activities/": "Activities",
        "/teaching/": "Teaching", "/cv/": "CV"}
CATEGORIES = {"/activities/": "Talks", "/activities/posters/": "Posters",
              "/activities/organization/": "Organization", "/activities/reviewing/": "Reviewing",
              "/activities/service/": "Other service"}

sys.path.insert(0, str(ROOT / "scripts"))
import news
import publications_model as model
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


def navigation(items, current):
    links = []
    for path, label in items.items():
        attr = ' aria-current="page"' if path == current else ""
        links.append(f'<a href="{path}"{attr}>{label}</a>')
    return "\n    ".join(links)


class Entries(Treeprocessor):
    """Format dated bullets and supervised projects after Markdown parses links."""

    def run(self, root):
        for li in root.iter("li"):
            row = li[0] if len(li) and li[0].tag == "p" else li
            text = row.text or ""
            date = re.match(r"^([^:\n]{0,22}\d{4}):\s+", text)
            if date:
                body = ET.Element("div")
                body.text = text[date.end():]
                body.extend(row)
                li.clear()
                li.set("class", "dated")
                ET.SubElement(li, "span", {"class": "date"}).text = date[1].replace("-", "–")
                li.append(body)
            elif (title := row.find("em")) is not None and (title.tail or "").startswith(", Next position: "):
                next_role = title.tail.removeprefix(", Next position: ")
                title.tail = None
                li.clear()
                li.append(title)
                ET.SubElement(li, "div", {"class": "byline"}).text = text.rstrip(", ").replace(", ", " · ", 1)
                ET.SubElement(li, "div", {"class": "venue"}).text = "Next position · " + next_role


def render(source):
    md = markdown.Markdown(extensions=["toc", "smarty"])
    md.treeprocessors.register(Entries(md), "entries", 15)
    return md.convert(source)


def read(name):
    return (PAGES / f"{name}.md").read_text(encoding="utf-8")


def publications(groups):
    labels = {"preprint": "Preprints", "published": "Published papers", "workshop": "Workshop papers"}
    html = []
    for kind, entries in groups.items():
        if not entries:
            continue
        heading = labels[kind]
        html.append(f'<h2 id="{heading.lower().replace(" ", "-")}">{heading}</h2><ul class="entries">')
        for paper in entries:
            redirect(f"/publication/{paper.slug}.html", f"/publications/#{paper.slug}")
            link = escape(paper.title)
            if paper.url.startswith(("https://", "http://")):
                link = f'<a href="{escape(paper.url)}">{link}</a>'
            html.append(f'<li id="{paper.slug}">{link}\n<div class="byline">{escape(paper.authors)}</div>\n'
                        f'<div class="venue">{escape(paper.venue)}</div></li>')
        html.append("</ul>")
    return "\n".join(html)


def activities(lectures, events):
    sections = {"Talks": talks.render_block(lectures)}
    for block in re.split(r"^## ", read("activities"), flags=re.M):
        if block.strip():
            title, _, body = block.partition("\n")
            sections[title] = body.strip()
    for title, kinds in [("Poster presentations", {"poster"}), ("Organization", {"organizer", "chair"})]:
        rows = [talks.render_calendar_event(e) for e in sorted(events, key=talks.sort_key, reverse=True)
                if e["kind"] in kinds]
        sections[title] = "\n".join(rows + [sections[title]])

    blocks = {}
    names = {"Posters": "Poster presentations", "Reviewing": "Reviewing Services",
             "Other service": "Non scientific services"}
    for path, label in CATEGORIES.items():
        title = names.get(label, label)
        body = sections.pop(title)
        anchor = title.lower().replace(" ", "-")
        blocks[path] = f'<section id="{anchor}" aria-label="{CATEGORIES[path]}">{render(body)}</section>'
    if sections:
        raise ValueError(f"Activities sections missing from navigation: {list(sections)}")
    # Keep old /activities/#... bookmarks working on the landing page.
    for path, label in CATEGORIES.items():
        nav = f'<nav id="categories" aria-label="Activities">{navigation(CATEGORIES, path)}</nav>'
        content = "\n".join(blocks.values()) if path == "/activities/" else blocks[path]
        yield path, label + " — Activities", nav + "\n" + content


def build():
    layout = Template((PAGES / "layout.html").read_text(encoding="utf-8"))
    events = talks.load_calendar_events()
    lectures = talks.merge_calendar_talks(talks.load_talks(), events)
    groups = papers.publications()
    headlines = news.render(lectures + [e for e in events if e["kind"] == "organizer"],
                            groups[model.PUBLISHED], model.load_yaml(ROOT / "data/announcements.yml"),
                            model.load_yaml(ROOT / "data/calendar_sources.yml")["talk_venues"], news.today())
    home = read("home") + ("\n## News\n\n" + headlines if headlines else "")
    pages = [
        ("/", "Home", render(home)),
        ("/publications/", "Publications", publications(groups)),
        *activities(lectures, events),
        ("/teaching/", "Teaching", render(read("teaching"))),
        ("/cv/", "CV", render(read("career"))),
        ("/notes/", "Notes", render(read("notes"))),
        ("/terms/", "About this site", render(read("terms"))),
        ("/404.html", "Page not found", render(read("404"))),
    ]
    for path, title, content in pages:
        current = "/activities/" if path in CATEGORIES else path
        section = (current.strip("/") or "home") if current in MENU else "other"
        footer = '<footer><a href="#top" id="return">Back to top</a></footer>' if content.count("<li") >= 7 else ""
        write(path, layout.substitute(title=title, canonical=SITE + path, section=section,
                                      menu=navigation(MENU, current), content=content, footer=footer))

    redirects = {"/about/": "/", "/about.html": "/", "/research/": "/", "/talks/": "/activities/"}
    for path, target in redirects.items():
        redirect(path, target)
    write("redirects.json", json.dumps({k: SITE + v for k, v in redirects.items()}))

    updated = datetime.now(timezone.utc).isoformat(timespec="seconds")
    write("feed.xml", f'<feed xmlns="http://www.w3.org/2005/Atom"><title>Johannes Müller</title>'
                      f'<link href="{SITE}/feed.xml" rel="self"/><id>{SITE}/feed.xml</id>'
                      f'<updated>{updated}</updated></feed>')
    paths = [path for path, _, _ in pages if path != "/404.html"]
    # Publish linked documents plus the two historical thesis URLs.
    filenames = {"thesis-jm.pdf", "MSc-thesis.pdf"}
    for _, _, content in pages:
        filenames.update(re.findall(r'href="/files/([^/"]+\.pdf)"', content))
    pdfs = [ROOT / "files" / name for name in sorted(filenames)]
    paths.extend("/files/" + p.name for p in pdfs)
    urls = "".join(f"<url><loc>{SITE}{escape(path)}</loc></url>\n" for path in paths)
    write("sitemap.xml", f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    write("robots.txt", f"Sitemap: {SITE}/sitemap.xml\n")
    write(".nojekyll", "")
    write("assets/site.css", (PAGES / "site.css").read_text(encoding="utf-8"))
    (OUT / "files").mkdir(exist_ok=True)
    for pdf in pdfs:
        shutil.copyfile(pdf, OUT / "files" / pdf.name)


if __name__ == "__main__":
    build()
    print("Built dist/")
