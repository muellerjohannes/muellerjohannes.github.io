"""Compose the homepage from dated records. Never edit the sources."""

import re
from datetime import date, datetime
from html import escape
from zoneinfo import ZoneInfo

from render_talks import MONTHS


def today():
    return datetime.now(ZoneInfo("Europe/Berlin")).date()


def label(start, end):
    month = MONTHS[start.month - 1][:3]
    text = f"{start.day} {month} {start.year}"
    if end == start:
        return text
    if start.year == end.year:
        text = str(start.day) if start.month == end.month else f"{start.day} {month}"
    return f"{text}–{label(end, end)}"


def link(text, url):
    if url and url.startswith(("https://", "http://")):
        return f"[{text}](<{url}>)"
    return text


def event_text(event, upcoming, venues):
    venue = event.get("venue", "")
    url = event.get("url")
    if event["kind"] == "talk" and venue:
        short = venues.get(venue, f"[{escape(venue)}]")
        place = re.sub(r"\[([^\]]+)\]", lambda m: link(m[1], url), short, count=1)
        verb = "will speak" if upcoming else "spoke"
        return f"I {verb} at {place}."

    title = escape(event.get("title", ""))
    what = link(f"*{title}*", url) if title else ""
    if event["kind"] == "talk":
        verb = "will give" if upcoming else "gave"
        what = f"the talk {what}" if what else "a talk"
    else:
        verb = "am organizing" if upcoming else "organized"
        what = what or "a workshop"
    where = f" in {escape(event['location'])}" if event.get("location") else ""
    if venue:
        where = f" at {escape(venue)}"
    return f"I {verb} {what}{where}."


def render(events, papers, announcements, venues, day):
    rows = []

    def add(start, end, text, *, event=False):
        # Ongoing and imminent events first, then most recent news.
        order = (0, start.toordinal()) if event and end >= day else (1, -start.toordinal())
        rows.append((order, f"* {label(start, end)}: {text}"))

    for event in events:
        if event.get("kind", "talk") not in {"talk", "organizer"}:
            continue
        if len(str(event["date"])) != 10:  # no invented dates for older talks
            continue
        start = date.fromisoformat(str(event["date"]))
        end = date.fromisoformat(str(event.get("end_date") or start))
        text = event_text({"kind": "talk", **event}, end >= day, venues)
        add(start, end, text, event=True)
    for paper in papers:
        if paper.announced:
            when = date.fromisoformat(paper.announced)
            if when <= day:
                name = link(f"*{escape(paper.title)}*", paper.url)
                add(when, when, f"{name} was published in {escape(paper.venue)}.")
    for stamp, text in announcements.items():
        when = date.fromisoformat(str(stamp))
        if when <= day:
            add(when, when, text)
    return "\n".join(line for _, line in sorted(rows, key=lambda r: r[0])[:5])
