"""Resolve visible papers and format citations."""

import re
from time import strptime
from typing import NamedTuple

import publications_model as model


def clean_bibtex(text: str) -> str:
    """Convert BibTeX escapes to Unicode."""

    replacements = [
        (r'{\"u}', "ü"), (r'{\"{u}}', "ü"), (r'{\-"u}', "ü"),
        (r'{\"o}', "ö"), (r'{\"{o}}', "ö"),
        (r'{\"a}', "ä"), (r'{\"{a}}', "ä"),
        (r"{\ss}", "ß"), (r"{\ s}", "ß"), (r"{\ss{}}", "ß"),
        (r'{\"U}', "Ü"), (r'{\"{U}}', "Ü"),
        (r'{\"O}', "Ö"), (r'{\"{O}}', "Ö"),
        (r'{\"A}', "Ä"), (r'{\"{A}}', "Ä"),
        (r"{\'a}", "á"), (r"{\'e}", "é"), (r"{\'i}", "í"), (r"{\'o}", "ó"), (r"{\'u}", "ú"),
        (r"{\'{a}}", "á"), (r"{\'{e}}", "é"), (r"{\'{i}}", "í"), (r"{\'{o}}", "ó"), (r"{\'{u}}", "ú"),
        (r"{\`a}", "à"), (r"{\`e}", "è"), (r"{\`i}", "ì"), (r"{\`o}", "ò"), (r"{\`u}", "ù"),
        (r"{\c{C}}", "Ç"), (r"{\c{c}}", "ç"),
        (r"{\~n}", "ñ"), (r"{\~a}", "ã"), (r"{\~o}", "õ"),
        (r"{\.z}", "ż"), (r"{\.a}", "ą"),
        (r"{\i}", "ı"), (r"{\\i}", "ı"),
        (r"{ff}", "ff"), (r"{fi}", "fi"), (r"{fl}", "fl"), (r"{ffi}", "ffi"), (r"{ffl}", "ffl"),
        ("---", "—"), ("--", "–"),
        (r"\_", "_"), (r"\&", "&"), (r"\%", "%"),
    ]
    result = text or ""
    for pattern, replacement in replacements:
        result = result.replace(pattern, replacement)
    return result.replace("{", "").replace("}", "")


def pub_date_from(fields) -> str:
    year = str(fields.get("year", "") or "1900")
    month = "01"
    day = "01"
    raw_month = str(fields.get("month", "") or "")
    if raw_month:
        if raw_month.isdigit():
            month = f"{int(raw_month):02d}"
        else:
            try:
                month = "{:02d}".format(strptime(raw_month[:3], "%b").tm_mon)
            except ValueError:
                month = "01"
    raw_day = str(fields.get("day", "") or "")
    if raw_day.isdigit():
        day = f"{int(raw_day):02d}"
    return f"{year}-{month}-{day}"


def author_names(persons, name_fixes=None) -> list:
    """Author list for the citation, with configured display-name fixes."""

    name_fixes = name_fixes or {}
    names = []
    for person in persons.get("author", []):
        name = clean_bibtex(person.full_name()).strip()
        if not name:
            continue
        names.append(name_fixes.get(model.normalize(name), name))
    return names


def load_name_fixes(config) -> dict:
    raw = (config or {}).get("author_name_fixes") or {}
    return {model.normalize(str(k)): str(v) for k, v in raw.items()}


def paper_url(fields) -> str:
    url = str(fields.get("url", "") or "").strip()
    if len(url) > 5:
        return clean_bibtex(url)
    doi = clean_bibtex(str(fields.get("doi", "") or "")).strip()
    if len(doi) > 5:
        return doi if doi.startswith("http") else f"https://doi.org/{doi}"
    arxiv_id = model.entry_arxiv_id(fields)
    if arxiv_id:
        return f"https://arxiv.org/abs/{arxiv_id}"
    return ""


def slug_for(title: str, pub_date: str) -> str:
    clean_title = clean_bibtex(title).replace(" ", "-")
    url_slug = re.sub(r"\[.*\]|[^a-zA-Z0-9_-]", "", clean_title)
    url_slug = url_slug.replace("--", "-")
    return f"{pub_date}-{url_slug}".replace("--", "-")


class Paper(NamedTuple):
    slug: str
    title: str
    authors: str
    venue: str
    url: str
    announced: str


def publications():
    """Group visible papers and keep the original URLs for old bookmarks."""
    config = model.load_yaml(model.SOURCES_PATH)
    overrides = model.load_overrides()
    fixes = load_name_fixes(config)
    groups = {model.PREPRINT: [], model.PUBLISHED: [], model.WORKSHOP: []}
    for record in model.load_works():
        fields = model.resolved_fields(record["fields"], overrides, config)
        if fields.get("hide") == "true":
            continue
        title = clean_bibtex(fields["title"]).strip()
        date = pub_date_from(fields)
        slug = slug_for(title, date)
        authors = ", ".join(author_names(record["persons"], fixes))
        venue = clean_bibtex(fields.get("venue", "")).replace("arXiv preprint arXiv:", "arXiv:")
        groups[fields["type"]].append(Paper(slug, title, authors, f"{venue} ({date[:4]})",
                                          paper_url(fields), fields.get("announced", "")))
    for entries in groups.values():
        entries.sort(reverse=True)
    return groups
