# Johannes Müller’s website

GitHub Pages builds this Jekyll site from the root of `master`. The output is static HTML, one stylesheet and a small script for Activities, dates and the return link. Each page works without JavaScript.

## Editing the site

| Content | Source |
| --- | --- |
| Research introduction | [`_includes/introduction.md`](_includes/introduction.md) |
| Affiliation | [`_layouts/default.html`](_layouts/default.html) |
| Menu and profile links | [`_data/navigation.yml`](_data/navigation.yml) |
| News | [`_pages/about.md`](_pages/about.md) displays the first five bullets. Keep the News heading, Liquid tags and generated comments intact. |
| Short seminar names | [`_data/calendar_sources.yml`](_data/calendar_sources.yml) under `news.talk_venues`. Brackets mark the words that link to the event. |
| Publications | [Manual BibTeX](markdown_generator/publications_manual.bib) and [overrides](_data/publication_overrides.yml). See the [publication workflow](docs/automation/publications-pipeline.md). |
| Talks | [`_data/talks.yml`](_data/talks.yml) and the calendar import |
| Posters, organization and reviewing | [`_pages/activities.md`](_pages/activities.md) outside the generated blocks |
| Teaching and academic CV | [Teaching](_pages/teaching.md) and [CV](_pages/cv.md). Preserve section headings used by the private CV reader. |

Use one bullet per announcement, for example `* 12 Jan 2027: I will speak at [a seminar](https://example.org/).`
The calendar and publication workflows propose updates through pull requests. The calendar run updates tense and puts scheduled events ahead of publications. A change becomes public after the update is merged. Full talk titles live in Activities. The talk candidate workflow runs on demand.

The website contains a short HTML CV. The full CV is built privately from the same data. Keep application documents, private contact details and calendar credentials outside this repository.

## Preview and check

Use Ruby 3.3 with Bundler and Python 3.11 or later. Run these commands in the repository root.

```sh
bundle config set --local path vendor/bundle
bundle install
bundle exec jekyll serve --host 127.0.0.1
```

Open [the local site](http://127.0.0.1:4000/). Jekyll rebuilds when a source file changes. Reload the page to see the result.

For the offline checks, install PyYAML and requests in your Python environment and run the following.

```sh
python3 -m unittest discover -s markdown_generator
python3 markdown_generator/render_talks.py --check
JEKYLL_ENV=production bundle exec jekyll build --safe
bundle exec ruby tests/check_site.rb
```

After editing the underlying data, run `python3 markdown_generator/render_talks.py` for Activities, `python3 markdown_generator/update_about_news.py --events` for calendar news or `python3 markdown_generator/pubsFromBib.py` for publications. Commit the generated Markdown with the data. The Check website workflow checks these outputs and the built HTML without publishing.

## Release

Review the production build and merge into `master` to publish. Verify the Pages build for the merged commit and check the five menu links. The old About, Research and Talks URLs redirect to their replacements. For a rollback, revert the release merge and let Pages rebuild.
