# The crew's source catalog (knowledge/catalog.yaml) against an owner's targets.yaml: names resolve to
# boards, a survey answer rewrites only the keys it owns, a Chrome recipe becomes browser_batch
# actions, and the scouts that read a board back off on 429 and mark postings an earlier run kept.
import contextlib
import io
import json
import tempfile
import unittest
import urllib.error
from datetime import date
from email.message import Message
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

import yaml

from employmentcrew.tools.scouts import Posting, catalog, seen_before
from employmentcrew.tools import scouts
from employmentcrew.tools.scouts import sources

TARGETS = """# What the scout looks for.
sources: [greenhouse, hn]
# Company boards scouted every run.
companies: [greenhouse:acme, lever:globex,
            # a note inside the list
            ashby:somewhere-new]

queries:
  - field cto
min_fit_score: 60
"""


# The owner's companies, as <ws>/state/companies.yaml holds them.
COMPANIES = """companies:
  acme: {name: Acme, board: "greenhouse:acme", tags: [edge], added: 2026-01-15}
  globex: {name: Globex, board: "lever:globex", tags: [database], added: 2026-01-15}
  initech: {name: Initech, board: "workday:initech.wd5/InitechCareers", tags: [cloud], added: 2026-01-16}
  hooli: {name: Hooli, board: "eightfold:careers.hooli.example/hooli.example/pcsx", tags: [cloud], added: 2026-01-16, budget: 90}
"""


def owner_ws(tmp) -> Path:
    ws = Path(tmp)
    (ws / "state").mkdir(exist_ok=True)
    (ws / "state" / "companies.yaml").write_text(COMPANIES)
    return ws


class Catalog(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = owner_ws(tmp.name)
        self.cat = catalog.load(ws=self.ws)

    def test_the_crew_catalog_names_no_company(self):
        self.assertEqual(catalog.load()["companies"], {})

    def test_companies_come_from_the_owners_workspace(self):
        self.assertEqual(sorted(self.cat["companies"]), ["acme", "globex", "hooli", "initech"])
        self.assertEqual(self.cat["companies"]["hooli"]["budget"], 90)
        self.assertIn("greenhouse", self.cat["boards"])  # the crew's mechanics stay
        self.assertEqual(catalog.load(ws=Path(self.ws) / "nowhere")["companies"], {})

    def test_the_survey_lists_the_owners_companies(self):
        from employmentcrew.tools.scouts import __main__ as cli
        (self.ws / "state" / "targets.yaml").write_text(TARGETS)
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            cli.main(["catalog", "--ws", str(self.ws)])
        got = json.loads(out.getvalue())
        self.assertTrue(next(c for c in got["groups"]["edge"] if c["name"] == "acme")["chosen"])
        self.assertEqual(got["unknown"], ["ashby:somewhere-new"])

    def test_every_company_names_a_board_the_scouts_read(self):
        for name, c in self.cat["companies"].items():
            ats = c["board"].split(":", 1)[0]
            self.assertIn(ats, sources.SOURCES, name)
            self.assertTrue(c.get("tags"), name)

    def test_every_chrome_source_has_a_recipe_and_its_script(self):
        for name, s in self.cat["sources"].items():
            if s.get("kind") == "chrome":
                self.assertTrue((catalog.BROWSER / s["recipe"]["script"]).exists(), name)
                self.assertIn("{q}", s["recipe"]["url"], name)

    def test_names_resolve_and_boards_pass_through(self):
        self.assertEqual(catalog.resolve("Initech", self.cat), "workday:initech.wd5/InitechCareers")
        self.assertEqual(catalog.resolve("ashby:x", self.cat), "ashby:x")
        self.assertEqual(catalog.name_of("lever:globex", self.cat), "globex")

    def test_choices_mark_what_the_owner_chose_and_what_the_crew_lacks(self):
        got = catalog.choices(yaml.safe_load(TARGETS), self.cat)
        self.assertTrue(next(s for s in got["sources"] if s["name"] == "hn")["chosen"])
        self.assertTrue(next(c for c in got["groups"]["edge"] if c["name"] == "acme")["chosen"])
        self.assertEqual(got["unknown"], ["ashby:somewhere-new"])
        self.assertEqual(got["decided"], "")

    def test_select_rewrites_only_its_keys(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "targets.yaml"
            path.write_text(TARGETS)
            catalog.select(path, add=["meta", "initech"], remove=["lever:globex", "hn"], cat=self.cat,
                           today=date(2026, 10, 27))
            text = path.read_text()
            got = yaml.safe_load(text)
            self.assertEqual(got["sources"], ["greenhouse", "meta"])
            self.assertEqual(got["companies"], ["acme", "ashby:somewhere-new", "initech"])
            self.assertEqual(str(got["sources_decided"]), "2026-10-27")
            self.assertEqual(got["queries"], ["field cto"])
            self.assertEqual(got["min_fit_score"], 60)
            for comment in ("# What the scout looks for.", "# Company boards scouted every run.", "# a note inside the list"):
                self.assertIn(comment, text)

    def test_batch_follows_the_recipe(self):
        qs = ["field cto", "cto", "head of solutions engineering"]
        got = catalog.batch("greenhouse", qs, tab=7, cat=self.cat, fresh=True)
        self.assertEqual(len(got["actions"]), 6)  # two queries a batch, three steps each
        nav, wait, js = got["actions"][:3]
        self.assertEqual(nav["input"]["url"], "https://my.greenhouse.io/jobs/search?query=field%20cto")
        self.assertEqual(wait["input"]["duration"], 6)
        self.assertTrue(js["input"]["text"].startswith("sessionStorage.removeItem('__cards');"))
        self.assertNotIn("removeItem", got["actions"][5]["input"]["text"])
        self.assertEqual(got["next"], 2)
        self.assertIsNone(catalog.batch("greenhouse", qs, tab=7, start=2, cat=self.cat)["next"])
        with self.assertRaises(SystemExit):
            catalog.batch("hn", qs, tab=7, cat=self.cat)

    def test_hiringcafe_recipe_puts_the_query_in_its_search_state(self):
        got = catalog.batch("hiringcafe", ["vp sales ai"], tab=7, cat=catalog.load(), fresh=True)
        url = got["actions"][0]["input"]["url"]
        self.assertEqual(unquote(url.split("searchState=")[1].split("&page=")[0]), '{"searchQuery":"vp sales ai"}')
        self.assertIn("hiringcafe", got["actions"][2]["input"]["text"])

    def test_glassdoor_recipe_searches_the_united_states(self):
        got = catalog.batch("glassdoor", ["vp sales ai"], tab=7, cat=catalog.load(), fresh=True)
        self.assertEqual(got["actions"][0]["input"]["url"],
                         "https://www.glassdoor.com/Job/jobs.htm?sc.keyword=vp%20sales%20ai&locT=N&locId=1")
        self.assertIn("Show more jobs", got["actions"][2]["input"]["text"])

    def test_hiringcafe_cards_filter_as_postings(self):
        from employmentcrew.tools.scouts.sources import cards
        row = {"title": "VP, Sales", "company": "Zus Health", "source": "hiringcafe", "id": "vp-sales-zus-health",
               "url": "https://hiringcafe.com/job/vp-sales-zus-health", "locations": ["United States"],
               "remote": False, "salary": "$200k-$240k/yr", "posted": "2026-08-29"}
        p, = cards([row], "hiringcafe")
        self.assertEqual((p.source, p.company, p.salary), ("hiringcafe", "Zus Health", "$200k-$240k/yr"))


class SeenBefore(unittest.TestCase):
    def evidence(self, d, day, rows, name="x"):
        old = Path(d) / "evidence" / day
        old.mkdir(parents=True, exist_ok=True)
        (old / f"{name}.jsonl").write_text("".join(json.dumps(r.__dict__) + "\n" for r in rows))

    def test_drops_what_an_earlier_run_kept(self):
        with tempfile.TemporaryDirectory() as d:
            self.evidence(d, "2026-10-20", [Posting(title="Field CTO", company="A", url="https://a.example/1", source="t"),
                                            Posting(title="Field CTO", company="B", url="https://b.example/2", source="t",
                                                    drop="level")])
            now = [Posting(title="Field CTO", company="A", url="https://a.example/1/", source="t"),
                   Posting(title="Field CTO", company="B", url="https://b.example/2", source="t"),
                   Posting(title="Field CTO", company="C", url="https://c.example/3", source="t")]
            seen_before(Path(d), now, today=date(2026, 10, 27))
            self.assertEqual([p.drop for p in now], ["seen 2026-10-20", "", ""])
            later = [Posting(title="Field CTO", company="A", url="https://a.example/1", source="t")]
            seen_before(Path(d), later, today=date(2026, 12, 27))  # outside the window
            self.assertEqual(later[0].drop, "")

    def test_the_same_role_on_another_source_is_seen(self):
        with tempfile.TemporaryDirectory() as d:
            self.evidence(d, "2026-10-20", [Posting(title="Vice President, Solutions Engineering", company="Tyrell",
                                                    url="https://hiring.cafe/job/1", source="hiringcafe")])
            now = [Posting(title="VP Solutions Engineering", company="Tyrell", url="https://tyrell.wd1/job/9", source="workday")]
            seen_before(Path(d), now, today=date(2026, 10, 27))
            self.assertEqual(now[0].drop, "seen 2026-10-20")

    def test_rescore_keeps_them_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            self.evidence(d, "2026-10-20", [Posting(title="Field CTO", company="A", url="https://a.example/1", source="t")])
            now = [Posting(title="Field CTO", company="A", url="https://a.example/1", source="t")]
            seen_before(Path(d), now, today=date(2026, 10, 27), rescore=True)
            self.assertEqual((now[0].drop, now[0].flags), ("", ["seen 2026-10-20"]))

    def test_seen_hashes_read_only_that_source(self):
        from employmentcrew.tools.scouts import _b36, _role_key, fnv1a, seen_hashes
        with tempfile.TemporaryDirectory() as d:
            self.evidence(d, "2026-10-20", [Posting(title="Senior Director, FDE", company="Acme", url="u1", source="hiringcafe")],
                          "hiringcafe")
            self.evidence(d, "2026-10-20", [Posting(title="Field CTO", company="Other", url="u2", source="glassdoor")],
                          "glassdoor")
            self.assertEqual(seen_hashes(Path(d), "hiringcafe", today=date(2026, 10, 27)),
                             [_b36(fnv1a(_role_key("Acme", "Senior Director, FDE")))])


class LastRun(unittest.TestCase):
    def test_records_each_source_and_the_newest_mail(self):
        from datetime import datetime, timezone
        from employmentcrew.tools.scouts import last_runs, record_run
        with tempfile.TemporaryDirectory() as d:
            now = datetime(2026, 11, 4, 16, 0, tzinfo=timezone.utc)
            ps = [Posting(title="Field CTO", company="A", url="u", source="linkedin"),
                  Posting(title="Field CTO", company="B", url="v", source="linkedin", drop="seen 2026-11-03"),
                  Posting(title="Intern", company="C", url="w", source="linkedin", drop="title")]
            record_run(Path(d), "linkedin", ps, [{"date": "2026-11-04T15:00:00Z"}, {"date": "2026-11-04T12:00:00Z"}], now=now)
            record_run(Path(d), "hn", ps[:1], now=now)
            runs = last_runs(Path(d))
            self.assertEqual({k: runs["linkedin"][k] for k in ("read", "new", "seen", "mail_newest")},
                             {"read": 3, "new": 1, "seen": 1, "mail_newest": "2026-11-04T15:00:00Z"})
            self.assertEqual(runs["linkedin"]["gmail_after"], int(datetime(2026, 11, 4, 14, tzinfo=timezone.utc).timestamp()))
            self.assertNotIn("gmail_after", runs["hn"])
            # a later run that read no mail keeps the newest it knew
            record_run(Path(d), "linkedin", [], [], now=now)
            self.assertEqual(last_runs(Path(d), ["linkedin", "indeed"]),
                             {"linkedin": {**last_runs(Path(d))["linkedin"]}, "indeed": {"last_run": None}})
            self.assertEqual(last_runs(Path(d))["linkedin"]["mail_newest"], "2026-11-04T15:00:00Z")
            # a Chrome board's gate drops cards in the page; they were read, and its seen drops are seen
            record_run(Path(d), "hiringcafe", ps, now=now, gated={"title": 437, "level": 176, "seen": 28})
            self.assertEqual({k: last_runs(Path(d))["hiringcafe"][k] for k in ("read", "new", "seen")},
                             {"read": 644, "new": 1, "seen": 29})


class Throttle(unittest.TestCase):
    def test_eightfold_backs_off_on_429_and_honours_retry_after(self):
        calls, waits = [], []
        def get(url):
            calls.append(url)
            if len(calls) < 3:
                h = Message()
                if len(calls) == 1:
                    h["Retry-After"] = "7"
                raise urllib.error.HTTPError(url, 429, "Too Many Requests", h, None)
            return {"positions": [], "count": 0}
        real = sources.time.sleep
        sources.time.sleep = waits.append
        try:
            sources.eightfold("apply.example.com/example.com", ["cto"], get=get)
        finally:
            sources.time.sleep = real
        self.assertEqual(len(calls), 3)
        self.assertEqual(waits[:2], [7.0, 10.0])

    def test_eightfold_skips_a_query_still_refused_and_keeps_the_rest(self):
        def get(url):
            if "query=cto" in url:
                raise urllib.error.HTTPError(url, 429, "Too Many Requests", Message(), None)
            return {"positions": [{"id": 1, "name": "Field CTO", "positionUrl": "/j/1"}], "count": 1}
        got = sources.eightfold("apply.example.com/example.com", ["cto", "field cto"], get=get, sleep=lambda s: None)
        self.assertEqual([p.title for p in got], ["Field CTO"])
        self.assertEqual(got.unread, ["cto"])
        self.assertIn("skipped: cto", " ".join(got.notes))

    def test_eightfold_stops_at_its_budget_and_names_what_it_left(self):
        clock = Clock()
        def get(url):
            clock.t += 400
            return {"positions": [], "count": 0}
        got = sources.eightfold("apply.example.com/example.com", ["a", "b"], budget=300, get=get,
                                clock=clock, sleep=clock.sleep)
        self.assertEqual((list(got), got.unread), ([], ["b"]))
        self.assertIn("not read: b", " ".join(got.notes))

    def test_a_429_wait_never_sleeps_past_the_deadline(self):
        clock = Clock()
        def get(url):
            clock.t += 1
            raise urllib.error.HTTPError(url, 429, "Too Many Requests", Message(), None)
        got = sources.eightfold("apply.example.com/example.com", ["a", "b"], budget=30, get=get,
                                clock=clock, sleep=clock.sleep)
        self.assertLessEqual(clock.t, 30)
        self.assertEqual(got.unread, ["a", "b"])


class Clock:
    """A monotonic clock a test moves: sleeping advances it."""

    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


class Rotation(unittest.TestCase):
    """A board with more queries than its budget reads a slice a run from a cursor, so every query is read
    over successive runs (one Eightfold board once left 24 of 36 queries unread on every run)."""
    QUERIES = ["q0", "q1", "q2", "q3", "q4"]

    def reader(self, clock, seconds=10):
        read = []
        def fn(slug, queries, get=None, deadline=None, clock=clock):
            read.extend(queries)
            clock.t += seconds
            return sources.Read([scouts.Posting(title=q, company="X", url=f"https://x/{q}", source="eightfold")
                                 for q in queries])
        return fn, read

    def test_a_slice_fits_the_budget_and_the_next_run_starts_where_it_stopped(self):
        clock = Clock()
        fn, read = self.reader(clock)
        got = sources.rotation(fn, "x", self.QUERIES, start=0, budget=25, clock=clock)
        self.assertEqual(read, ["q0", "q1", "q2"])
        self.assertEqual(got.rotation, {"from": "q0", "read": 3, "of": 5, "next": "q3"})
        got = sources.rotation(fn, "x", self.QUERIES, start=3, budget=25, clock=clock)
        self.assertEqual(read[3:], ["q3", "q4", "q0"])  # wraps round
        self.assertEqual(got.rotation["next"], "q1")

    def test_a_query_left_unfinished_is_read_first_next_time(self):
        clock = Clock()
        def fn(slug, queries, deadline=None, clock=clock):
            clock.t += 5
            return sources.Read([], unread=queries if queries == ["q1"] else [])
        got = sources.rotation(fn, "x", self.QUERIES, start=0, budget=100, clock=clock)
        self.assertEqual((got.rotation["read"], got.rotation["next"]), (1, "q1"))

    def test_the_cursor_lives_in_scout_runs_and_a_full_read_keeps_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            scouts.record_run(ws, "eightfold-x", [], rotation={"from": "q0", "read": 3, "of": 5, "next": "q3"})
            self.assertEqual(scouts.last_runs(ws)["eightfold-x"]["rotation"]["next"], "q3")
            scouts.record_run(ws, "eightfold-x", [])  # a full read on demand
            self.assertEqual(scouts.last_runs(ws)["eightfold-x"]["rotation"]["next"], "q3")

    def test_run_reads_a_budgeted_board_in_rotation_from_its_cursor(self):
        from employmentcrew.tools.scouts import __main__ as cli
        with tempfile.TemporaryDirectory() as tmp:
            ws = owner_ws(tmp)
            (ws / "applications").mkdir()
            (ws / "applications/log.json").write_text("[]")
            (ws / "state/targets.yaml").write_text(json.dumps({"sources": [], "companies": ["hooli"],
                                                                "queries": self.QUERIES, "title_include": ["q0"]}))
            clock, seen = Clock(), []
            def fake(slug, queries, get=None, deadline=None, clock=None):
                seen.append(queries[0])
                return sources.Read([])
            cat = catalog.load(ws=ws)
            name = cli.run_name(catalog.resolve("hooli", cat))
            self.assertTrue(catalog.budget_of(catalog.resolve("hooli", cat), cat))
            scouts.record_run(ws, name, [], rotation={"from": "q0", "read": 2, "of": 5, "next": "q2"})
            with mock.patch.dict(cli.SOURCES, {"eightfold": fake}), mock.patch("sys.stdout", io.StringIO()), \
                    mock.patch("sys.stderr", io.StringIO()):
                cli.main(["run", "--quiet", "--ws", tmp])
            self.assertEqual(seen, ["q2", "q3", "q4", "q0", "q1"])  # a fake that takes no time reads the lap
            self.assertEqual(scouts.last_runs(ws)[name]["rotation"]["next"], "q2")
            seen.clear()
            with mock.patch.dict(cli.SOURCES, {"eightfold": fake}), mock.patch("sys.stdout", io.StringIO()), \
                    mock.patch("sys.stderr", io.StringIO()):
                cli.main(["run", "hooli", "--full", "--ws", tmp])
            self.assertEqual(seen, ["q0"])  # --full hands the reader every query at once


if __name__ == "__main__":
    unittest.main()
