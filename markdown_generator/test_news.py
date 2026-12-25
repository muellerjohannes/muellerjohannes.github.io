#!/usr/bin/env python3
"""Offline tests for the event news on the About page.

Run with:  python3 markdown_generator/test_news.py
"""

from __future__ import annotations

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import update_about_news as un  # noqa: E402

TODAY = dt.date(2026, 10, 21)


def talk(date, title="A Talk", **kw):
    return {"kind": "talk", "title": title, "date": date, **kw}


class FormattingTests(unittest.TestCase):
    def test_upcoming_talk_links_the_venue(self):
        line = un.event_bullet(talk("2026-11-05", venue="Imperial College London", url="https://u"), TODAY)
        self.assertTrue(line.startswith("* 5 Nov 2026: I will speak at [Imperial College London](https://u)."))
        self.assertIn("<!-- news:talk:2026-11-05:", line)

    def test_short_venue_keeps_event_link_when_tense_changes(self):
        event = talk("2027-01-12", venue="Seminar", url="https://u",
                     news_venue="Imperial College London’s [Finance and Stochastics Seminar]")
        before = un.event_bullet(event, dt.date(2027, 1, 12))
        after = un.event_bullet(event, dt.date(2027, 1, 13))
        self.assertIn("I will speak at Imperial College London’s [Finance and Stochastics Seminar](https://u).", before)
        self.assertEqual(after, before.replace("will speak", "spoke"))
        del event["url"]
        self.assertIn("I spoke at Imperial College London’s Finance and Stochastics Seminar.",
                      un.event_bullet(event, dt.date(2027, 1, 13)))

    def test_past_talk_is_past_tense(self):
        line = un.event_bullet(talk("2026-08-13", location="Hamburg"), TODAY)
        self.assertTrue(line.startswith("* 13 Aug 2026: I gave the talk *A Talk* in Hamburg."))

    def test_today_still_counts_as_upcoming(self):
        self.assertIn("will give", un.event_bullet(talk("2026-10-21"), TODAY))

    def test_organizer_span_and_tense(self):
        ev = {"kind": "organizer", "title": "Workshop", "date": "2026-11-03", "end_date": "2026-11-07", "venue": "MFO"}
        self.assertIn("* 3–7 Nov 2026: I am organizing *Workshop* at MFO.", un.event_bullet(ev, TODAY))
        ev = {"kind": "organizer", "title": "W", "date": "2026-08-31", "end_date": "2026-09-02"}
        self.assertIn("* 31 Aug–2 Sep 2026: I organized *W*.", un.event_bullet(ev, TODAY))
        ev = {"kind": "organizer", "title": "W", "date": "2026-11-05"}
        self.assertIn("* 5 Nov 2026: I am organizing *W*.", un.event_bullet(ev, TODAY))

    def test_running_organizer_event_is_present_tense(self):
        ev = {"kind": "organizer", "title": "W", "date": "2026-10-19", "end_date": "2026-10-23"}
        self.assertIn("19–23 Oct 2026: I am organizing *W*.", un.event_bullet(ev, TODAY))

    def test_cross_year_date_range(self):
        self.assertEqual(un.news_date(dt.date(2026, 12, 31), dt.date(2027, 1, 2)), "31 Dec 2026–2 Jan 2027")

    def test_publication_has_date_column_and_link(self):
        item = {"title": "New Paper", "url": "https://paper", "venue": "Journal"}
        line = un.format_publication_bullet(item)
        self.assertTrue(line.startswith(f"* {un.news_date(dt.date.today())}: [*New Paper*](https://paper) was published in Journal."))
        self.assertEqual(un.parse_marker(line)["kind"], "pub")


class SyncTests(unittest.TestCase):
    def sync(self, items, events, today=TODAY):
        return un.sync_events(items, events, today, 183)

    def test_publication_batch_keeps_upcoming_talks_visible(self):
        later = un.event_bullet(talk("2027-01-12"), TODAY)
        sooner = un.event_bullet(talk("2026-11-05"), TODAY)
        papers = [f"* Paper {n} <!-- news:pub:2026-10-21 -->" for n in range(5)]
        result = un.prioritize_upcoming(papers + [later, sooner, "* manual"], TODAY)
        self.assertEqual(result, [later, sooner] + papers + ["* manual"])

    def test_new_event_is_added_on_top(self):
        items, changed, removed = self.sync(["* hand written"], [talk("2026-11-05")])
        self.assertEqual(changed, 1)
        self.assertIn("will give", items[0])
        self.assertEqual(items[1], "* hand written")

    def test_sync_is_idempotent(self):
        items, _, _ = self.sync(["* x"], [talk("2026-11-05")])
        again, changed, removed = self.sync(items, [talk("2026-11-05")])
        self.assertEqual((again, changed, removed), (items, 0, 0))

    def test_tense_flips_after_the_event(self):
        items, _, _ = self.sync([], [talk("2026-11-05")])
        later, changed, _ = self.sync(items, [talk("2026-11-05")], today=dt.date(2026, 11, 6))
        self.assertEqual(changed, 1)
        self.assertIn("gave", later[0])

    def test_event_already_written_by_hand_is_not_duplicated(self):
        hand = "* On November 5th, I will give the talk *A Talk* at Seminar."
        items, changed, _ = self.sync([hand], [talk("2026-11-05")])
        self.assertEqual((items, changed), ([hand], 0))

    def test_compact_handwritten_news_matches_date_and_url(self):
        manual = "* 2 Oct 2026: I spoke at [Seminar](https://series)."
        events = [talk(date, url="https://series") for date in ("2026-10-02", "2026-11-02")]
        items, changed, _ = self.sync([manual], events)
        self.assertEqual(changed, 1)
        self.assertEqual(items, [un.event_bullet(events[1], TODAY), manual])

    def test_same_title_on_three_dates_survives_repeated_syncs(self):
        manual = "* On October 2nd, I gave the talk *A Talk* in Leipzig."
        berlin = talk("2026-12-10", venue="Berlin")
        london = talk("2027-01-12", venue="London")
        events = [talk("2026-10-02"), berlin, london]
        items, changed, _ = self.sync([manual], events)
        self.assertEqual(changed, 2)
        self.assertEqual(items, [un.event_bullet(london, TODAY), un.event_bullet(berlin, TODAY), manual])
        self.assertEqual(self.sync(items, events), (items, 0, 0))

    def test_backfilled_talk_follows_a_more_recent_talk_with_same_title(self):
        later = talk("2026-12-21")
        earlier = talk("2026-12-10")
        items, _, _ = self.sync([un.event_bullet(later, TODAY)], [earlier, later])
        self.assertEqual(items, [un.event_bullet(later, TODAY), un.event_bullet(earlier, TODAY)])

    def test_handwritten_date_and_title_must_match_in_one_bullet(self):
        manual = ["* On November 5th, I gave a different talk.", "* My paper *A Talk* appeared."]
        self.assertEqual(self.sync(manual, [talk("2026-11-05")])[1], 1)
        old = "* On November 5, 2025, I gave *A Talk*."
        self.assertEqual(self.sync([old], [talk("2026-11-05")])[1], 1)

    def test_cancelled_upcoming_event_is_removed_but_past_one_is_kept(self):
        upcoming = un.event_bullet(talk("2026-11-05"), TODAY)
        past = un.event_bullet(talk("2026-09-05", title="Old"), TODAY)
        items, _, removed = self.sync([upcoming, past], [])
        self.assertEqual((items, removed), ([past], 1))

    def test_ancient_events_are_not_added(self):
        items, changed, _ = self.sync([], [talk("2025-01-05")])
        self.assertEqual((items, changed), ([], 0))

    def test_only_talks_and_organizer_events_become_news(self):
        events = [{"kind": "poster", "title": "P", "date": "2026-11-05"}, {"kind": "attend", "title": "A", "date": "2026-11-05"}]
        self.assertEqual(self.sync([], events)[0], [])


class PruningTests(unittest.TestCase):
    def marked(self, date, tag="x"):
        return f"* {tag} <!-- news:pub:{date} -->"

    def test_hand_written_bullets_are_never_removed(self):
        items = ["* hand"] * 20
        self.assertEqual(un.prune(items, TODAY, 183, 12, 5), (items, 0))

    def test_older_manual_news_does_not_displace_recent_events(self):
        recent = [self.marked(f"2026-10-{day:02d}") for day in range(20, 15, -1)]
        items = recent + ["* older manual item"] * 8
        self.assertEqual(un.prune(items, TODAY, 183, 12, 5), (items, 0))

    def test_old_marked_items_are_dropped(self):
        items = [self.marked("2026-10-01", "new")] + [self.marked("2026-01-01", f"old{i}") for i in range(2)] + ["* h"] * 5
        out, dropped = un.prune(items, TODAY, 183, 12, 5)
        self.assertEqual(dropped, 2)
        self.assertEqual(len(out), 6)

    def test_floor_keeps_at_least_min_items(self):
        items = [self.marked("2025-01-01", f"old{i}") for i in range(6)]
        out, dropped = un.prune(items, TODAY, 183, 12, 5)
        self.assertEqual((len(out), dropped), (5, 1))

    def test_cap_drops_oldest_past_items_even_if_recent(self):
        items = [self.marked(f"2026-10-{d:02d}", f"n{d}") for d in range(20, 1, -1)]  # 18 recent items
        out, dropped = un.prune(items, TODAY, 183, 12, 5)
        self.assertEqual(len(out), 12)
        self.assertIn("n20", out[0])
        self.assertNotIn("n2 ", " ".join(out))

    def test_upcoming_items_are_never_pruned(self):
        items = [self.marked(f"2027-0{m}-01", f"f{m}") for m in range(1, 9)]
        self.assertEqual(un.prune(items, TODAY, 183, 3, 1), (items, 0))

    def test_end_date_counts_for_multi_day_events(self):
        line = "* w <!-- news:organizer:2026-10-19:0123abcd:2026-10-23 -->"  # still running
        self.assertEqual(un.prune([line] * 20, TODAY, 183, 3, 1)[1], 0)


class RepositoryTests(unittest.TestCase):
    def test_about_page_has_a_news_list(self):
        lines = un.ABOUT_PATH.read_text(encoding="utf-8").splitlines()
        block = un.split_news(lines)
        self.assertIsNotNone(block)
        self.assertGreater(block[1] - block[0], 0)

    def test_news_settings_are_sane(self):
        s = un.load_news_settings()
        self.assertGreaterEqual(s["max_items"], s["min_items"])
        self.assertGreater(s["max_age_days"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
