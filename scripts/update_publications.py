#!/usr/bin/env python3

"""Update publications with safer matching and deduplication.

Goals:
- add missing arXiv entries from author page
- upgrade preprints when published metadata is found
- prevent duplicate preprint/published records
- preserve curated capitalization where possible
"""

from __future__ import annotations

import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import quote

import requests

import bibio
import news
import publications_model as model
from bibio import BibliographyData, Entry, Person
from publications_model import normalize_doi, parse_arxiv_id

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "PublicationUpdater/0.2 (+https://muellerjohannes.github.io)"})


def normalize_text(text: str) -> str:
    # Convert common BibTeX/LaTeX accent commands to plain letters.
    cleaned = text
    cleaned = re.sub(r"\\[`'\"\^~=\.uvHcdbkrt]\{?([A-Za-z])\}?", r"\1", cleaned)
    cleaned = cleaned.replace("\\ss", "ss")
    cleaned = cleaned.replace("\\i", "i")
    cleaned = cleaned.replace("\\j", "j")
    cleaned = cleaned.replace("\\_", "_")
    cleaned = cleaned.replace("{", "").replace("}", "")
    cleaned = cleaned.replace("\\", "")
    folded = unicodedata.normalize("NFKD", cleaned).encode("ascii", "ignore").decode("ascii")
    lowered = folded.lower()
    lowered = re.sub(r"[^a-z0-9\s]", " ", lowered)
    return re.sub(r"\s+", " ", lowered).strip()


def title_fingerprint(title: str) -> str:
    text = normalize_text(title)
    for drop in ["a ", "an ", "the "]:
        if text.startswith(drop):
            text = text[len(drop) :]
    return text


def clean_latex_escapes(value: str) -> str:
    return value.replace("\\\\_", "_").replace("\\_", "_").strip()


def extract_doi_from_url(url: str) -> str:
    if not url:
        return ""
    cleaned = clean_latex_escapes(url)
    m = re.search(r"10\.\d{4,9}/[^\s]+", cleaned)
    if not m:
        return ""
    return normalize_doi(m.group(0))


def request_text(url: str, timeout: int = 30) -> str:
    response = SESSION.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text


def parse_arxiv_author_page(author_id: str) -> List[str]:
    html = request_text(f"https://arxiv.org/a/{author_id}.html")
    ids = set(re.findall(r"/abs/([0-9]{4}\.[0-9]{4,5}(?:v\d+)?)", html))
    return sorted(ids)


def parse_arxiv_api_by_author(author_name: str, max_results: int = 200) -> List[Dict[str, Any]]:
    query = quote(f'au:"{author_name}"')
    xml_text = request_text(
        f"https://export.arxiv.org/api/query?search_query={query}&start=0&max_results={max_results}"
    )
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    entries: List[Dict[str, Any]] = []
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for entry in root.findall("atom:entry", ns):
        id_text = entry.findtext("atom:id", default="", namespaces=ns)
        abs_id = ""
        m = re.search(r"/abs/([0-9]{4}\.[0-9]{4,5})(v\d+)?", id_text)
        if m:
            abs_id = m.group(1)
        if not abs_id:
            continue

        authors = [
            (node.findtext("atom:name", default="", namespaces=ns) or "").strip()
            for node in entry.findall("atom:author", ns)
        ]
        title = (entry.findtext("atom:title", default="", namespaces=ns) or "").strip()
        entries.append({"arxiv_id": abs_id, "authors": authors, "title": title})
    return entries


def parse_author_last_name(author_name: str) -> str:
    parts = normalize_text(author_name).split()
    return parts[-1] if parts else ""


def known_coauthor_last_names(db: BibliographyData, variants: List[str]) -> set[str]:
    self_last_names = {normalize_text(v).split()[-1] for v in variants if normalize_text(v).split()}
    out: set[str] = set()
    for entry in db.entries.values():
        for person in entry.persons.get("author", []):
            if not person.last_names:
                continue
            last = normalize_text(person.last_names[0])
            if not last or last in self_last_names:
                continue
            out.add(last)
    return out


def is_high_confidence_author_hit(
    authors: Iterable[str], variants: List[str], known_coauthors: set[str]
) -> bool:
    normalized_variants = {normalize_text(v) for v in variants if v}
    normalized_authors = [normalize_text(a) for a in authors if a]
    if not normalized_authors:
        return False

    has_target_author = any(author in normalized_variants for author in normalized_authors)
    if not has_target_author:
        return False

    co_last_names = {parse_author_last_name(a) for a in normalized_authors}
    variant_last_names = {v.split()[-1] for v in normalized_variants if v.split()}
    co_last_names = {x for x in co_last_names if x and x not in variant_last_names}
    return bool(co_last_names.intersection(known_coauthors))


def collect_arxiv_ids(arxiv_author_id: str, name_variants: List[str], db: BibliographyData) -> List[str]:
    ids = set(parse_arxiv_author_page(arxiv_author_id))
    coauthors = known_coauthor_last_names(db, name_variants)
    for name in name_variants:
        try:
            candidates = parse_arxiv_api_by_author(name, max_results=200)
        except Exception:
            continue
        for item in candidates:
            if is_high_confidence_author_hit(item.get("authors", []), name_variants, coauthors):
                aid = parse_arxiv_id(item.get("arxiv_id", ""))
                if aid:
                    ids.add(aid)
    return sorted(ids)


def parse_arxiv_abs(abs_id: str) -> Optional[Dict[str, Any]]:
    try:
        html = request_text(f"https://arxiv.org/abs/{abs_id}")
    except Exception:
        return None

    def meta(name: str) -> str:
        m = re.search(rf'<meta\s+name="{name}"\s+content="([^"]+)"', html)
        return m.group(1).strip() if m else ""

    title = meta("citation_title")
    if not title:
        return None
    date_raw = meta("citation_date")
    year_match = re.match(r"(\d{4})", date_raw)
    year = year_match.group(1) if year_match else ""

    authors = re.findall(r'<meta\s+name="citation_author"\s+content="([^"]+)"', html)
    doi = clean_latex_escapes(meta("citation_doi"))
    return {
        "arxiv_id": parse_arxiv_id(abs_id),
        "title": title,
        "authors": authors,
        "year": year,
        "doi": normalize_doi(doi),
        "url": f"https://arxiv.org/abs/{parse_arxiv_id(abs_id) or abs_id}",
    }


def author_last_names_from_entry(entry: Entry) -> List[str]:
    out: List[str] = []
    for person in entry.persons.get("author", []):
        if person.last_names:
            out.append(normalize_text(person.last_names[0]))
    return [x for x in out if x]


def author_last_names_from_strings(authors: Iterable[str]) -> List[str]:
    out = []
    for author in authors:
        parts = normalize_text(author).split()
        if parts:
            out.append(parts[-1])
    return [x for x in out if x]


def is_arxiv_entry(entry: Entry) -> bool:
    return model.is_arxiv_venue(model.venue_of(entry.fields))


def is_published_entry(entry: Entry) -> bool:
    return not is_arxiv_entry(entry) and model.classify(entry.fields) == model.PUBLISHED


def matches_paper(title, last_names, candidate, authors):
    """Title searches can return namesakes. Require independent author evidence."""
    names = {normalize_text(name) for name in last_names if name}
    hits = {normalize_text(author) for author in authors if author}
    return (bool(names) and len(names & hits) >= min(2, len(names))
            and model.titles_are_close(title_fingerprint(title), title_fingerprint(candidate)))


def crossref_lookup_by_doi(doi: str) -> Optional[Dict[str, str]]:
    try:
        response = SESSION.get(f"https://api.crossref.org/works/{doi}", timeout=30)
        response.raise_for_status()
        item = response.json().get("message", {})
    except Exception:
        return None
    return crossref_to_fields(item)


def crossref_search_by_title(title: str, last_names: List[str]) -> Optional[Dict[str, str]]:
    try:
        response = SESSION.get(
            "https://api.crossref.org/works",
            params={"query.title": title, "rows": 5},
            timeout=30,
        )
        response.raise_for_status()
        items = response.json().get("message", {}).get("items", [])
    except Exception:
        return None

    for item in items:
        meta = crossref_to_fields(item)
        authors = [a.get("family", "") for a in item.get("author", [])]
        if meta and matches_paper(title, last_names, meta["title"], authors):
            return meta
    return None


def crossref_to_fields(item: Dict[str, Any]) -> Optional[Dict[str, str]]:
    doi = normalize_doi(item.get("DOI", ""))
    if not doi or doi.startswith(model.NON_PUBLISHER_DOI_PREFIXES):
        return None
    if item.get("type") not in {"journal-article", "proceedings-article", "book-chapter"}:
        return None
    if not item.get("container-title"):
        return None

    year = ""
    for key in ["published-print", "published-online", "issued"]:
        parts = item.get(key, {}).get("date-parts", [])
        if parts and parts[0]:
            year = str(parts[0][0])
            break

    venue = ""
    container = item.get("container-title", [])
    if container:
        venue = container[0]

    kind = item.get("type", "")
    out = {
        "doi": doi,
        "year": year,
        "url": item.get("URL", f"https://doi.org/{doi}"),
        "title": item.get("title", [""])[0] if item.get("title") else "",
        "kind": kind,
        "venue": venue,
    }
    return out


def dblp_search_by_title(title: str, last_names: List[str]) -> Optional[Dict[str, str]]:
    if not title:
        return None
    try:
        response = SESSION.get(
            "https://dblp.org/search/publ/api",
            params={"q": title, "h": 8, "format": "json"},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
    except Exception:
        return None

    hits = payload.get("result", {}).get("hits", {}).get("hit", [])
    if isinstance(hits, dict):
        hits = [hits]

    for hit in hits:
        info = hit.get("info", {})
        # DBLP lists CoRR alongside peer-reviewed records, sometimes first.
        venue = str(info.get("venue", "")).strip()
        if not venue or model.is_arxiv_venue(venue) or info.get("key", "").startswith("journals/corr/"):
            continue
        if normalize_text(info.get("type", "")).startswith("informal"):
            continue
        cand_title = str(info.get("title", "")).strip()
        authors = info.get("authors", {}).get("author", [])
        if isinstance(authors, (dict, str)):
            authors = [authors]
        names = [a.get("text", "") if isinstance(a, dict) else a for a in authors]
        last = [parse_author_last_name(re.sub(r" \d{4}$", "", name)) for name in names]
        if not matches_paper(title, last_names, cand_title, last):
            continue
        doi = normalize_doi(str(info.get("doi") or ""))
        if doi.startswith(model.NON_PUBLISHER_DOI_PREFIXES):
            continue
        year = str(info.get("year", "") or "")
        url = str(info.get("url", "") or "")
        if doi and not url:
            url = f"https://doi.org/{doi}"

        kind = "journal-article"
        type_hint = normalize_text(str(info.get("type", "") or ""))
        venue_hint = normalize_text(venue)
        if "conference and workshop" in type_hint or "conference" in venue_hint or "workshop" in venue_hint:
            kind = "proceedings-article"

        out = {
            "doi": doi,
            "year": year,
            "url": url,
            "title": cand_title,
            "kind": kind,
            "venue": venue,
        }
        return out
    return None


def canonicalize_title(title: str) -> str:
    result = title
    replacements = {
        " rl ": " RL ",
        " pde ": " PDE ",
        " pdes ": " PDEs ",
        " pinn ": " PINN ",
        " pinns ": " PINNs ",
        " sciml ": " SciML ",
    }
    wrapped = f" {result} "
    for src, tgt in replacements.items():
        wrapped = re.sub(src, tgt, wrapped, flags=re.IGNORECASE)
    return wrapped.strip()


def parse_meta_title(html: str) -> str:
    patterns = [
        r'<meta\s+name="citation_title"\s+content="([^"]+)"',
        r'<meta\s+property="og:title"\s+content="([^"]+)"',
        r"<title>([^<]+)</title>",
    ]
    for pattern in patterns:
        m = re.search(pattern, html, flags=re.IGNORECASE)
        if m:
            title = m.group(1).strip()
            title = re.sub(r"\s+", " ", title)
            return title
    return ""


def trusted_title_from_url(url: str) -> str:
    if not url:
        return ""
    trusted_hosts = ["proceedings.mlr.press", "openreview.net", "dblp.org"]
    if not any(host in url for host in trusted_hosts):
        return ""
    try:
        html = request_text(url, timeout=30)
    except Exception:
        return ""
    title = parse_meta_title(html)
    if "openreview.net" in url and "| OpenReview" in title:
        title = title.replace("| OpenReview", "").strip()
    if "dblp.org" in url and title.endswith("- dblp"):
        title = title.replace("- dblp", "").strip()
    return title


def find_matching_key(db: BibliographyData, incoming: Dict[str, Any]) -> Optional[str]:
    in_doi = normalize_doi(incoming.get("doi", ""))
    in_arxiv = parse_arxiv_id(incoming.get("arxiv_id", ""))
    in_title = title_fingerprint(incoming.get("title", ""))
    in_last = set(author_last_names_from_strings(incoming.get("authors", [])))

    candidates = []
    for key, entry in db.entries.items():
        fields = entry.fields
        if in_doi and in_doi == model.entry_doi(fields):
            return key
        arxiv = model.entry_arxiv_id(fields)
        if in_arxiv and arxiv:
            if in_arxiv == arxiv:
                return key
            continue
        if matches_paper(in_title, in_last, fields.get("title", ""), author_last_names_from_entry(entry)):
            candidates.append(key)

    # A title match must be unambiguous. Never select by coauthor count alone.
    return candidates[0] if len(candidates) == 1 else None


def new_key_for_item(db: BibliographyData, incoming: Dict[str, Any]) -> str:
    year = incoming.get("year") or "xxxx"
    stem = re.sub(r"[^a-z0-9]", "", normalize_text(incoming.get("title", "")))[:24]
    arx = (incoming.get("arxiv_id") or "").replace(".", "")[:8]
    key = f"jm{year}{stem}{arx}"
    while key in db.entries:
        key += "x"
    return key


def apply_published_metadata(entry: Entry, meta: Dict[str, str]) -> bool:
    changed = False
    if meta.get("doi") and normalize_doi(entry.fields.get("doi", "")) != meta["doi"]:
        entry.fields["doi"] = meta["doi"]
        changed = True
    if meta.get("year") and entry.fields.get("year") != meta["year"]:
        entry.fields["year"] = meta["year"]
        changed = True
    if meta.get("url"):
        published_url = clean_latex_escapes(meta["url"])
        current = entry.fields.get("url", "")
        if not current or "arxiv.org/abs/" in current:
            entry.fields["url"] = published_url
            changed = True

    venue = meta.get("venue", "")
    if venue:
        if "proceedings" in meta.get("kind", "") or "conference" in meta.get("kind", ""):
            if entry.fields.get("booktitle") != venue:
                entry.fields["booktitle"] = venue
                changed = True
        else:
            if entry.fields.get("journal") != venue:
                entry.fields["journal"] = venue
                changed = True

    return changed


def ingest_arxiv(db: BibliographyData, arxiv_items: List[Dict[str, Any]]) -> Tuple[int, int]:
    added = 0
    upgraded = 0

    for item in arxiv_items:
        match_key = find_matching_key(db, item)
        if match_key:
            entry = db.entries[match_key]
            if item.get("arxiv_id") and not entry.fields.get("eprint"):
                entry.fields["eprint"] = item["arxiv_id"]
            if not entry.fields.get("url"):
                entry.fields["url"] = item["url"]
            if not entry.fields.get("year") and item.get("year"):
                entry.fields["year"] = item["year"]
            if item.get("doi") and not entry.fields.get("doi"):
                entry.fields["doi"] = item["doi"]
            continue

        key = new_key_for_item(db, item)
        fields = {
            "title": canonicalize_title(item["title"]),
            "journal": f"arXiv preprint arXiv:{item['arxiv_id']}",
            "year": item.get("year") or str(dt.datetime.now().year),
            "url": item["url"],
            "eprint": item["arxiv_id"],
        }
        if item.get("doi"):
            fields["doi"] = item["doi"]
        persons = {}
        if item.get("authors"):
            persons["author"] = [Person(a) for a in item["authors"]]
        db.entries[key] = Entry("article", fields=fields, persons=persons)
        added += 1

    for entry in db.entries.values():
        if not is_arxiv_entry(entry):
            continue

        title = entry.fields.get("title", "")
        if not title:
            continue

        meta = None
        doi = normalize_doi(entry.fields.get("doi", ""))
        if doi and not doi.startswith(model.NON_PUBLISHER_DOI_PREFIXES):
            meta = crossref_lookup_by_doi(doi)
        if not meta:
            meta = dblp_search_by_title(title, author_last_names_from_entry(entry))
        if not meta:
            meta = crossref_search_by_title(title, author_last_names_from_entry(entry))
        if not meta:
            continue

        before_published = is_published_entry(entry)
        changed = apply_published_metadata(entry, meta)
        if changed and not before_published and is_published_entry(entry):
            upgraded += 1

    return added, upgraded


def normalize_titles_from_trusted_sources(db: BibliographyData) -> int:
    updated = 0
    for entry in db.entries.values():
        current = entry.fields.get("title", "")
        if not current:
            continue
        url = entry.fields.get("url", "")
        candidate = trusted_title_from_url(url)
        if not candidate:
            continue

        if current != candidate and title_fingerprint(current) == title_fingerprint(candidate):
            entry.fields["title"] = candidate
            updated += 1
    return updated


def sanitize_existing_fields(db: BibliographyData) -> int:
    updated = 0
    for entry in db.entries.values():
        doi = entry.fields.get("doi", "")
        if doi:
            normalized = normalize_doi(clean_latex_escapes(doi))
            if normalized and "/" not in normalized:
                from_url = extract_doi_from_url(entry.fields.get("url", ""))
                if from_url and "/" in from_url:
                    entry.fields["doi"] = from_url
                    updated += 1
                    continue
                repaired = crossref_search_by_title(
                    entry.fields.get("title", ""), author_last_names_from_entry(entry)
                )
                if repaired and repaired.get("doi") and "/" in repaired["doi"]:
                    if apply_published_metadata(entry, repaired):
                        updated += 1
                elif normalized != doi:
                    entry.fields["doi"] = normalized
                    updated += 1
            elif normalized and normalized != doi:
                entry.fields["doi"] = normalized
                updated += 1

        url = entry.fields.get("url", "")
        if url:
            cleaned_url = clean_latex_escapes(url)
            if cleaned_url != url:
                entry.fields["url"] = cleaned_url
                updated += 1
    return updated


def deduplicate(db):
    records = model.merge_works(db)
    return BibliographyData({r["key"]: Entry(r["type_"], r["fields"], r["persons"]) for r in records})


def published(db):
    """Index the visible, merged bibliography, including editorial corrections."""
    overrides = model.load_overrides()
    config = model.load_yaml(model.SOURCES_PATH)
    for work in model.load_works(auto=db):
        fields = model.resolved_fields(work["fields"], overrides, config)
        if fields["type"] == model.PUBLISHED and not fields.get("hide"):
            yield work["key"], fields


def mark_new_papers(db, previous, day):
    """Remember the first detection date on the record itself."""
    count = 0
    for key, fields in published(db):
        if key not in db.entries or fields.get("announced"):
            continue
        if previous.isdisjoint(model.identity_keys(fields)):
            db.entries[key].fields["announced"] = day.isoformat()
            count += 1
    return count


def main() -> int:
    config = model.load_yaml(model.SOURCES_PATH)
    arxiv_author_id = config.get("arxiv_author_id", "")
    name_variants = config.get("name_variants", [])
    if not arxiv_author_id:
        raise SystemExit("Missing arxiv_author_id in data/publication_sources.yml")
    if not isinstance(name_variants, list):
        name_variants = []
    if not name_variants:
        name_variants = ["Johannes Muller", "Johannes Mueller"]

    db = bibio.parse_file(str(model.AUTO_BIB_PATH))
    previous = {i for _, fields in published(db) for i in model.identity_keys(fields)}

    arxiv_ids = collect_arxiv_ids(arxiv_author_id, name_variants, db)
    arxiv_items = []
    for abs_id in arxiv_ids:
        item = parse_arxiv_abs(abs_id)
        if item:
            arxiv_items.append(item)

    sanitized = sanitize_existing_fields(db)
    added, upgraded = ingest_arxiv(db, arxiv_items)
    original_count = len(db.entries)
    db = deduplicate(db)
    title_updates = normalize_titles_from_trusted_sources(db)
    announcements = mark_new_papers(db, previous, news.today())
    model.AUTO_BIB_PATH.write_text(bibio.to_string(db), encoding="utf-8")

    summary = {
        "added_arxiv": added,
        "upgraded_arxiv_to_published": upgraded,
        "merged_duplicates": original_count - len(db.entries),
        "title_updates_from_trusted_sources": title_updates,
        "sanitized_fields": sanitized,
        "announcements": announcements,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
