# Website data

## Publications

The Monday publication workflow reads arXiv, DBLP and Crossref. It proposes changes to `publications.bib`, `_data/publication_updates.yml` and the news list.

- Add a missing record in [publications_manual.bib](publications_manual.bib). Include the arXiv ID in `eprint` to match a conference version to its preprint.
- Correct a title, venue or section in [publication_overrides.yml](../_data/publication_overrides.yml). Overrides take precedence over manual BibTeX, which takes precedence over harvested records.
- [publications_model.py](publications_model.py) matches records by DOI, arXiv ID or title, and classifies them once for the site and CV.

## Calendar

Only events tagged `[talk]`, `[poster]`, `[organizer]` or `[chair]` enter the public calendar file. The feed address stays in the GitHub secret `TALK_CALENDAR_URL`. Check the proposed changes before merging.

The site and CV read verified talks and calendar talks directly. They also share the poster and organization lists in [activities.md](../_pages/activities.md). The calendar job refreshes only the marked blocks there. For a test with a local calendar file, run these commands from the repository root in a disposable checkout.

```sh
python3 markdown_generator/fetch_calendar_events.py --file sample.ics
python3 markdown_generator/render_talks.py
python3 markdown_generator/update_about_news.py --events
python3 build.py
```

[calendar_sources.yml](../_data/calendar_sources.yml) controls short venue labels and news retention. A title can appear on several dates. The news markers distinguish the events and allow the calendar job to change tense when a talk has passed.
