"""Read and format public activities."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

import yaml

ROOT = Path(__file__).resolve().parents[1]
TALKS_PATH = ROOT / "data" / "talks.yml"
CALENDAR_PATH = ROOT / "data" / "calendar_events.yml"
PUBLISHABLE = {"verified", "published"}

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def load_talks() -> List[Dict[str, Any]]:
    data = yaml.safe_load(TALKS_PATH.read_text(encoding="utf-8")) or {}
    talks = data.get("talks") or []
    return [t for t in talks if str(t.get("status", "")).lower() in PUBLISHABLE]


def sort_key(talk: Dict[str, Any]) -> str:
    """Sort by date; a month-precision date sorts after the days of that month."""

    date = str(talk.get("date", "")).strip()
    parts = date.split("-")
    year = parts[0] if parts else "0000"
    month = parts[1] if len(parts) > 1 else "00"
    day = parts[2] if len(parts) > 2 else "99"
    return f"{year}-{month}-{day}"


def month_label(talk: Dict[str, Any]) -> str:
    parts = str(talk.get("date", "")).split("-")
    if not parts or not parts[0]:
        return ""
    year = parts[0]
    if len(parts) < 2:
        return year
    try:
        return f"{MONTHS[int(parts[1]) - 1]} {year}"
    except (ValueError, IndexError):
        return year


def render_talk(talk: Dict[str, Any]) -> str:
    pieces: List[str] = []
    title = str(talk.get("title", "") or "").strip()
    venue = str(talk.get("venue", "") or "").strip()
    location = str(talk.get("location", "") or "").strip()
    url = str(talk.get("url", "") or "").strip()
    note = str(talk.get("note", "") or "").strip()

    if title:
        # without a venue to carry the link, the title carries it
        pieces.append(f"[*{title}*]({url})" if url and not venue else f"*{title}*")
    if note:
        pieces.append(note)
    if venue:
        pieces.append(f"[{venue}]({url})" if url else venue)
    elif url and not title:
        pieces.append(url)
    if location:
        pieces.append(location.replace("Vereinigte Staaten", "United States"))

    label = month_label(talk)
    body = ", ".join(pieces)
    return f"* {label}: {body}" if label else f"* {body}"


def render_block(talks):
    return "\n".join(render_talk(t) for t in sorted(talks, key=sort_key, reverse=True))


def load_calendar_events() -> List[Dict[str, Any]]:
    if not CALENDAR_PATH.exists():
        return []
    data = yaml.safe_load(CALENDAR_PATH.read_text(encoding="utf-8")) or {}
    return list(data.get("events") or [])


def _norm(text: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).strip()


def merge_calendar_talks(talks: List[Dict[str, Any]], events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Add calendar [talk] events that are not already in talks.yml (same day and title)."""

    seen = {(str(t.get("date", ""))[:10], _norm(t.get("title"))) for t in talks}
    merged = list(talks)
    for event in events:
        if event.get("kind") != "talk":
            continue
        key = (str(event.get("date", ""))[:10], _norm(event.get("title")))
        if key in seen:
            continue
        seen.add(key)
        merged.append(event)
    return merged


def _place(event: Dict[str, Any]) -> str:
    venue = str(event.get("venue", "") or "").strip()
    url = str(event.get("url", "") or "").strip()
    return f"[{venue}]({url})" if venue and url else venue


def render_calendar_event(event: Dict[str, Any]) -> str:
    kind = event.get("kind")
    title = str(event.get("title", "") or "").strip()
    location = str(event.get("location", "") or "").strip()
    url = str(event.get("url", "") or "").strip()
    label = month_label(event)
    place = _place(event)
    linked = bool(url) and not place  # no venue to carry the link: the title carries it
    if kind == "poster":
        shown = f"**{title}**" if title else ""
        if shown and linked:
            shown = f"[{shown}]({url})"
        pieces = [shown, place or (url if not title else ""), location]
    elif kind == "chair":
        shown = f"*{title}*" if title else ""
        if shown and linked:
            shown = f"[{shown}]({url})"
        pieces = [f"Session chair: {shown}" if shown else "Session chair", place, location]
    elif kind == "organizer":
        shown = f"*{title}*" if title else ""
        if shown and linked:
            shown = f"[{shown}]({url})"
        pieces = [f"Organizer of {shown}" if shown else "Organizer", place, location]
    else:
        raise ValueError(f"Unsupported calendar event kind: {kind}")
    body = ", ".join(p for p in pieces if p)
    return f"* {label}: {body}" if label else f"* {body}"
