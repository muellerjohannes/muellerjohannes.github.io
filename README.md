# Johannes Müller

[muellerjohannes.github.io](https://muellerjohannes.github.io/) · Static HTML and CSS.

[Home](pages/home.md) · [Activities](pages/activities.md) · [Teaching](pages/teaching.md) · [Career](pages/career.md) · [Header](pages/layout.html) · [Style](pages/site.css)

## News and publications

Home shows five items, with upcoming events first. Each daily build updates the wording using Berlin time. Add independent announcements in [announcements.yml](data/announcements.yml).

- Tag calendar events with `[talk]`, `[poster]`, `[organizer]` or `[chair]`. Only talks and organizer roles appear in News. Use `[talk] Title @ Seminar` and set the event URL. [Short labels](data/calendar_sources.yml) are optional. [Earlier talks](data/talks.yml) with exact dates are also eligible.
- The weekly publication check uses arXiv, DBLP and Crossref. A new publication gets an `announced` date when first detected. To correct metadata, use [overrides](data/publication_overrides.yml). [Manual records](data/publications_manual.bib) take precedence over [imported records](data/publications.bib).

Both weekly imports propose changes for review. Keep the calendar URL in the GitHub secret `TALK_CALENDAR_URL`.

## Preview

Use Python 3.11 or newer. Install dependencies once with `python3 -m pip install Markdown PyYAML requests`.

```sh
python3 build.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [localhost](http://127.0.0.1:8000/). After edits, rebuild and reload. Run offline tests with `python3 -m unittest discover -s tests`.

With GitHub Pages set to GitHub Actions, the Website workflow publishes only `dist/` from `master`.
