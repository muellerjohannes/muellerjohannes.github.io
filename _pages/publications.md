---
title: Publications
section: publications
permalink: /publications/
groups:
  - {type: preprint, label: Preprints}
  - {type: published, label: Published papers}
  - {type: workshop, label: Workshop papers}
---

{% assign papers = site.publications | sort: "date" | reverse %}
{% for group in page.groups %}
{% assign entries = papers | where: "type", group.type %}
{% if entries.size > 0 %}
<h2 id="{{ group.label | slugify }}">{{ group.label }}</h2>
<ul class="entries">
{% for paper in entries %}
  <li>
    <a href="{{ paper.link | default: paper.url | escape }}">{{ paper.title | escape }}</a>
    <div class="byline">{{ paper.authors | escape }}</div>
    <div class="venue">{{ paper.venue | replace: 'arXiv preprint arXiv:', 'arXiv:' | escape }} ({{ paper.date | date: "%Y" }})</div>
  </li>
{% endfor %}
</ul>
{% endif %}
{% endfor %}
