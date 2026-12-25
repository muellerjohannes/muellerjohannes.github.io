"""Check the actual static output in isolation, including old bookmarks."""

import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.ids = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for attr in ("href", "src"):
            if attr in attrs:
                self.links.append(attrs[attr])


class WebsiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        with patch.object(build, "OUT", cls.root):
            build.build()
        cls.pages = {p: Page(p) for p in cls.root.rglob("*.html")}

    def test_links_and_anchors(self):
        for path, page in self.pages.items():
            self.assertEqual(len(page.ids), len(set(page.ids)), path)
            for url in page.links:
                target = urlsplit(url)
                if target.scheme:
                    self.assertIn(target.scheme, ("http", "https", "mailto"))
                    continue
                self.assertTrue(url.startswith(("/", "#")) and not target.netloc, url)
                file = self.root / unquote(target.path).lstrip("/") if target.path else path
                if file.is_dir():
                    file /= "index.html"
                self.assertTrue(file.is_file(), (path, url))
                if target.fragment:
                    self.assertIn(target.fragment, self.pages[file].ids)

    def test_main_pages(self):
        for path in build.MENU:
            file = self.root / path.lstrip("/") / "index.html"
            self.assertTrue(set(build.MENU) <= set(self.pages[file].links))
            self.assertNotIn("tools", self.pages[file].ids)
        self.assertEqual((self.root / "index.html").read_text().count('class="dated"'), 5)
        activities = (self.root / "activities/index.html").read_text()
        self.assertNotIn("Conferences and meetings", activities)
        talks = build.talks
        events = talks.merge_calendar_talks(talks.load_talks(), talks.load_calendar_events())
        self.assertEqual(activities.split('id="poster-presentations"')[0].count('class="dated"'), len(events))

    def test_categories_have_static_pages(self):
        for url in build.CATEGORIES:
            file = self.root / url.lstrip("/") / "index.html"
            self.assertTrue(set(build.CATEGORIES) <= set(self.pages[file].links))
            self.assertIn(f'href="{url}" aria-current="page"', file.read_text())
        landing = self.pages[self.root / "activities/index.html"]
        for old in ("talks", "poster-presentations", "reviewing-services", "organization", "non-scientific-services"):
            self.assertIn(old, landing.ids)

    def test_formatting_requires_no_script(self):
        for path in self.pages:
            html = path.read_text().lower()
            self.assertNotIn("<script", html)
            self.assertNotIn("javascript:", html)
            self.assertNotRegex(html, r"<[^>]+\son\w+\s*=")
        self.assertIn('class="byline"', (self.root / "teaching/index.html").read_text())
        self.assertIn('class="dated"', (self.root / "cv/index.html").read_text())

    def test_calendar_sections_at_build_time(self):
        calendar = [{"kind": kind, "date": "2027-01-15", "title": f"Sample {kind}"}
                    for kind in ("poster", "chair", "organizer")]
        pages = {url: html for url, _, html in build.activities([], calendar)}
        self.assertIn("Sample poster", pages["/activities/posters/"])
        self.assertNotIn("Sample chair", pages["/activities/posters/"])
        self.assertIn("Sample chair", pages["/activities/organization/"])
        self.assertIn("Sample organizer", pages["/activities/organization/"])
        self.assertNotIn("Sample poster", pages["/activities/organization/"])

    def test_paper_redirects(self):
        count = sum(map(len, build.papers.publications().values()))
        self.assertGreater(count, 0)
        self.assertEqual(len(list((self.root / "publication").glob("*.html"))), count)
        self.assertEqual((self.root / "publications/index.html").read_text().count('class="byline"'), count)

    def test_no_private_documents_or_generators(self):
        for folder in ("files", "scripts", "data", "pages", ".github/workflows"):
            for path in (build.ROOT / folder).iterdir():
                self.assertNotRegex(path.name.lower(), r"(^|[_. -])(cv|resume|vitae)([_. -]|$)")
                self.assertNotIn(path.suffix.lower(), {".tex", ".typ", ".js"})
        self.assertFalse(list(build.ROOT.glob("*.pdf")))

    def test_public_files(self):
        for path in ("404.html", "about/index.html", "talks/index.html", "sitemap.xml", "robots.txt"):
            self.assertTrue((self.root / path).is_file(), path)
        for file in self.root.rglob("*"):
            if file.is_file():
                self.assertNotIn(file.name.lower(), ("cv.pdf", "cv 1.pdf", "cv 2.pdf"))
                self.assertNotIn(file.suffix, (".md", ".py", ".yml", ".bib", ".typ", ".tex", ".js", ".mjs"))
