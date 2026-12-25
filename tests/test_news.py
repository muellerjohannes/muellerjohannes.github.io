"""News is a view of the current data, evaluated on the Berlin calendar date."""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import news
from pubsFromBib import Paper

TODAY = date(2027, 1, 12)
TALK = dict(date="2027-01-12", venue="Seminar", title="Geometry", url="https://example.org")
LABELS = {"Seminar": "Imperial College London’s [Finance and Stochastics Seminar]"}
PAPER = Paper("key", "A result", "A. Author", "Journal (2026)", "https://doi.org/10.0000/a", "2026-12-24")


def render(events=(), papers=(), extra=None, day=TODAY):
    return news.render(events, papers, extra or {}, LABELS, day)


class NewsTests(unittest.TestCase):
    def test_tense_changes_after_event(self):
        before = render([TALK])
        self.assertIn("12 Jan 2027: I will speak at Imperial College London’s [Finance", before)
        self.assertIn(TALK["url"], before)
        self.assertEqual(render([TALK], day=date(2027, 1, 13)), before.replace("will speak", "spoke"))
        self.assertNotIn("Geometry", before)

    def test_no_link(self):
        self.assertIn("London’s Finance and Stochastics Seminar.", render([{**TALK, "url": ""}]))

    def test_title_and_location_without_venue(self):
        event = dict(date="2026-09-10", title="A talk", location="Berlin")
        self.assertIn("I gave the talk *A talk* in Berlin.", render([event]))

    def test_organizer_range(self):
        workshop = dict(kind="organizer", title="Workshop", date="2027-01-10", end_date="2027-01-14")
        self.assertIn("10–14 Jan 2027: I am organizing", render([workshop]))
        self.assertIn("I organized", render([workshop], day=date(2027, 1, 15)))

    def test_cross_year_range(self):
        self.assertEqual(news.label(date(2026, 12, 31), TODAY), "31 Dec 2026–12 Jan 2027")

    def test_only_relevant_kinds(self):
        events = [dict(TALK, kind=k) for k in ("talk", "organizer", "poster", "chair", "attend")]
        self.assertEqual(len(render(events).splitlines()), 2)

    def test_no_guessed_dates(self):
        self.assertFalse(render([dict(TALK, date="2026-12")], [PAPER._replace(announced="")]))

    def test_upcoming_before_publications_then_recent_history(self):
        events = [dict(TALK, date="2026-08-01"), dict(TALK, date="2027-03-05"), TALK]
        rows = render(events, [PAPER]).splitlines()
        self.assertEqual([line.split(":")[0] for line in rows],
                         ["* 12 Jan 2027", "* 5 Mar 2027", "* 24 Dec 2026", "* 1 Aug 2026"])
        self.assertIn(PAPER.url, rows[2])
        self.assertIn(PAPER.venue, rows[2])

    def test_same_title_distinct_dates_and_five_item_limit(self):
        events = [dict(TALK, date=f"2027-01-{i:02d}") for i in range(1, 13)]
        rows = render(events).splitlines()
        self.assertEqual(len(rows), 5)
        self.assertIn("8 Jan", rows[-1])

    def test_cancellation_and_changed_link_leave_no_stale_news(self):
        self.assertIn(TALK["url"], render([TALK]))
        self.assertNotIn(TALK["url"], render([dict(TALK, url="https://new.example")]))
        self.assertEqual(render(), "")

    def test_todays_announcement_follows_upcoming_talks(self):
        rows = render([dict(TALK, date="2027-01-15")], extra={TODAY: "New result"}).splitlines()
        self.assertIn("will speak", rows[0])
        self.assertIn("New result", rows[1])

    def test_optional_announcements(self):
        result = render([TALK], [PAPER], {TODAY: "New [notes](/notes/).", "2027-01-13": "Tomorrow"})
        self.assertIn("New [notes](/notes/).", result)
        self.assertNotIn("Tomorrow", result)

    def test_later_builds_keep_publication_date(self):
        self.assertEqual(render(papers=[PAPER]), render(papers=[PAPER], day=date(2027, 2, 1)))
        self.assertFalse(render(papers=[PAPER], day=date(2026, 1, 1)))
