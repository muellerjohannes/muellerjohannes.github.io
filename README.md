# Johannes Müller

[muellerjohannes.github.io](https://muellerjohannes.github.io/) · Static HTML built with Python.

## Edit

- [Introduction](_pages/home.md) · [News](_pages/news.md) · [Header and links](_pages/layout.html)
- [Activities](_pages/activities.md) · [Teaching](_pages/teaching.md) · [CV](_pages/cv.md)
- [Talks](_data/talks.yml) · [Bibliography](markdown_generator/publications_manual.bib) · [Corrections](_data/publication_overrides.yml)

The first five news items appear on the homepage. The calendar and publication workflows propose updates for review. The [data guide](markdown_generator/README.md) explains how to add or correct a record.

## Preview

Use Python 3.11 or newer. Install dependencies once with `python3 -m pip install Markdown PyYAML requests`.

```sh
python3 build.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [localhost](http://127.0.0.1:8000/). After an edit, run the build again and reload. Run the offline tests with `python3 -m unittest discover -s markdown_generator`.

## Publish

The Website workflow tests pull requests. With GitHub Pages set to **GitHub Actions**, a push to `master` publishes only `dist/`. The source files stay in Git. Keep private CV material outside this public repository.
