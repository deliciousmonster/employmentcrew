import json
from datetime import date
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from employmentcrew.tools import outreach

FIX = Path(__file__).parent / "fixtures"
SCRIPTS = Path(__file__).parent.parent / "skills" / "employ" / "flows" / "browser"


def workspace() -> Path:
    """A throwaway workspace: the fixture bank, a log with two applications at one company and one
    closed, and their folders."""
    ws = Path(tempfile.mkdtemp())
    (ws / "facts").mkdir()
    shutil.copy(FIX / "workdir" / "facts" / "facts.yaml", ws / "facts" / "facts.yaml")
    (ws / "AGENTS.md").write_text("employmentcrew workspace\n")
    log = [{"company": "Globex", "role": "Field CTO", "date": "2026-11-01", "applied": "2026-11-01",
            "status": "applied 2026-11-01", "folder": "2026-11-01 Globex - Field CTO", "url": "https://x/1"},
           {"company": "Globex", "role": "VP Solutions", "date": "2026-11-05", "applied": "2026-11-05",
            "status": "applied", "folder": "applications/2026-11-05 Globex - VP Solutions", "url": "https://x/2"},
           {"company": "Hooli", "role": "CTO", "date": "2026-11-02", "status": "rejected 2026-11-03",
            "folder": "2026-11-02 Hooli - CTO"}]
    (ws / "applications").mkdir()
    (ws / "applications" / "log.json").write_text(json.dumps(log))
    for a in log:
        (ws / "applications" / a["folder"].replace("applications/", "")).mkdir()
    return ws


def person(**kw) -> dict:
    p = {"slug": "pat", "name": "Pat Doe", "title": "VP Field Engineering", "company": "Globex",
         "linkedin": "https://www.linkedin.com/in/pat/", "degree": "2nd", "mutual_count": 4,
         "relevance": "function_leader", "seniority": "vp", "company_size": "1K-5K employees",
         "shared": [{"kind": "employer", "what": "Acme Data", "role": "acme", "their_start": "2020-01", "their_end": "2022-06"}],
         "activity": "monthly", "activity_source": "https://example.org/talk", "interests": [{"what": "talks on edge caching", "source": "https://example.org/talk"}],
         "email": {"address": "pat@globex.example.com", "status": "inferred", "source": "https://example.org/format"},
         "channel": "email", "opener": {"text": "your edge caching talk", "source": "https://example.org/talk", "specific": True,
                                        "date": f"{date.today():%Y-%m}"},
         "verify": {"verdict": "pass"}}
    p.update(kw)
    return p


DRAFT = """---
person: pat
name: Pat Doe
channel: email
to: pat@globex.example.com
email_status: inferred
facts: [acme-winrate]
---
## Email
Subject: Field CTO at Globex, from an Acme Data alum

Pat, I recently applied for the Field CTO role at Globex (on November 5), and I'm writing because
you're the person there whose path crosses mine: we were both at Acme Data in 2020 and 2021, though I don't think we ever met. At Acme I
won 75% of competitive evaluations against two hyperscalers, which is most of what the role asks
for. I also caught your talk on edge caching, and the point about cache keys stuck with me. Would you
have fifteen minutes in the next couple of weeks to tell me how the field team works with product?
If you're not the right person, a name would help just as much.

Kindest regards,
Alex Example
linkedin.com/in/alexexample

## Connection note
Pat, I recently applied for Globex's Field CTO role (on November 5), and I'd value fifteen minutes since we overlapped at Acme Data.
"""

# A second person's draft at the same company, written apart from DRAFT: a second pick's.
SAM_DRAFT = """---
person: sam
name: Sam Roe
channel: email
to: sam@globex.example.com
email_status: inferred
facts: [initech-cache]
---
## Email
Subject: A caching question from a Globex applicant

Sam, I recently applied for the Field CTO role at Globex (on November 5), and I wanted to ask about the
platform side of it. Before Acme Data I was at Initech, where I built a cache that held responses under
20 ms for 5M users, and the hard part was never the cache itself but agreeing on what could go stale.
I'd guess your group argues about the same thing. Could you spare a written line on how field
engineers there bring product questions back to your team? Even a short answer would help.

Kindest regards,
Alex Example
linkedin.com/in/alexexample

## Connection note
Sam, I recently applied for Globex's Field CTO role (on November 5), and I'd like to hear how your team handles stale data.
"""


class Score(unittest.TestCase):
    def setUp(self):
        self.roles = {"acme": {"id": "acme", "start": "2019-03", "end": "present"},
                      "initech": {"id": "initech", "start": "2014-01", "end": "2019-03"}}

    def test_overlap_reads_their_dates_against_his_role(self):
        self.assertTrue(outreach.overlap({"role": "acme", "their_start": "2020-01", "their_end": "2022-06"}, self.roles))
        self.assertFalse(outreach.overlap({"role": "initech", "their_start": "2020-01", "their_end": "2022-06"}, self.roles))
        self.assertTrue(outreach.overlap({"overlap": True}, self.roles))

    def test_an_overlapping_second_degree_function_leader_beats_a_cold_executive(self):
        warm = outreach.score(person(), self.roles)
        cold = outreach.score(person(degree="3rd", shared=[], relevance="executive", seniority="c_suite",
                                     company_size="10,001+ employees", mutual_count=0, channel="inmail", opener={}), self.roles)
        self.assertEqual(warm["base"], 15)
        self.assertGreater(warm["estimate"], cold["estimate"])
        self.assertLessEqual(cold["estimate"], 3)
        self.assertEqual(cold["band"], "low")

    def test_estimates_are_capped(self):
        s = outreach.score(person(degree="1st", relevance="hiring_manager", activity="weekly", channel="intro",
                                  email={"status": "published"}), self.roles)
        self.assertEqual(s["estimate"], round(outreach.CAP * 100))
        self.assertTrue(s["capped"])

    def test_a_customer_overlap_is_warm_only_with_a_sourced_contact(self):
        umbrella = {"kind": "customer", "what": "Umbrella", "role": "acme", "their_start": "2020-01", "their_end": "2021-01",
                   "owner_start": "2019-06", "owner_end": "2021-06"}
        name_only = outreach.score(person(shared=[umbrella]), self.roles)
        worked = outreach.score(person(shared=[{**umbrella, "contact": True, "source": "https://example.org"}]), self.roles)
        self.assertEqual(name_only["base"], 10)
        self.assertEqual(worked["base"], 15)

    def test_an_unsourced_degree_and_activity_are_not_counted(self):
        guessed = outreach.score(person(linkedin=None, shared=[]), self.roles)
        self.assertEqual(guessed["base"], 3)
        self.assertIn("unsourced", guessed["base_why"])
        self.assertEqual(outreach.score(person(linkedin=None, degree_source="owner", shared=[]), self.roles)["base"], 6)
        self.assertNotIn("activity", [f["factor"] for f in outreach.score(person(activity_source=None), self.roles)["factors"]])

    def test_page_prints_each_hit_between_its_neighbours(self):
        from unittest import mock
        html = b"<div>Ada Lee</div><div>VP, Field CTO</div><div>Globex</div><script>x='Field CTO'</script>"
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = html
        import tempfile
        with tempfile.TemporaryDirectory() as d, mock.patch("urllib.request.urlopen", return_value=resp):
            r = outreach.page(Path(d), "https://globex.example.com/speakers/", ["Field CTO"])
            self.assertTrue(Path(r["evidence"]).is_file())
        self.assertEqual(r["hits"], ["Ada Lee | [VP, Field CTO] | Globex"])

    def test_a_bare_first_degree_tie_is_not_warm(self):
        self.assertEqual(outreach.score(person(degree="1st", shared=[]), self.roles)["base"], 15)
        self.assertEqual(outreach.score(person(degree="1st"), self.roles)["base"], 30)
        self.assertEqual(outreach.score(person(degree="1st", shared=[], tie="worked together at Initech"), self.roles)["base"], 30)

    def test_segment_via_and_activity_from_latest_post(self):
        s = outreach.score(person(segment="other", activity_source=None, activity=None, latest_post="3w", via="Sam Roe",
                                  via_confirmed=True, channel="inmail", mutual_count=3,
                                  mutual_names=["Sam Roe", "A B", "C D"]), self.roles)
        f = {x["factor"]: x for x in s["factors"]}
        self.assertEqual(f["relevance"]["x"], 1.0)
        self.assertEqual(f["channel"]["x"], .9)  # the fallback; the introduction is the other path
        self.assertIn("2 mutual", f["mutual"]["why"])  # Sam is the introduction, not also a mutual
        self.assertIn("Sam Roe", s["via"]["why"])
        self.assertEqual(s["via"]["contact_replies"], 15)
        self.assertGreater(s["estimate"], s["via"]["fallback"])
        self.assertEqual(f["activity"]["x"], 1.05)
        self.assertEqual(outreach.score(person(activity_source=None, activity=None, latest_post="2d"), self.roles)
                         ["factors"][-3]["x"], 1.05)  # one recent post is recency, not weekly
        self.assertIn("3w", f["activity"]["why"])
        self.assertEqual(outreach._activity("8mo"), "none")
        self.assertEqual(outreach._activity("6mo"), "none")
        self.assertIsNone(outreach._activity(""))

    def test_a_via_counts_only_once_the_owner_knows_the_contact(self):
        pending = outreach.score(person(via="Sam Roe", channel="inmail"), self.roles)
        cold = outreach.score(person(channel="inmail"), self.roles)
        self.assertTrue(pending["via"]["pending"])
        self.assertEqual(pending["estimate"], cold["estimate"])

    def test_an_undated_or_posting_opener_is_not_fresh(self):
        op = lambda **o: [x for x in outreach.score(person(opener={"text": "x", "source": "u", "specific": True, **o},
                                                           interests=[]), self.roles)["factors"] if x["factor"] == "opener"][0]["x"]
        self.assertEqual(op(), 1.0)
        self.assertEqual(op(source="https://job-boards.greenhouse.io/acme/jobs/1"), .9)
        dated = outreach.score(person(opener={"text": "x", "source": "https://t", "specific": True},
                                      interests=[{"what": "t", "source": "https://t", "date": "2022-01"}]), self.roles)
        self.assertEqual([x for x in dated["factors"] if x["factor"] == "opener"][0]["x"], .9)

    def test_an_old_opener_counts_less(self):
        f = lambda d: [x for x in outreach.score(person(opener={"text": "x", "source": "u", "specific": True, "date": d}),
                                                  self.roles)["factors"] if x["factor"] == "opener"][0]["x"]
        self.assertEqual(f("2023-01"), .9)
        self.assertEqual(f("2025-01"), 1.0)
        self.assertEqual(f("2026-09"), 1.2)

    def test_mutual_lines_parse(self):
        self.assertEqual(outreach._mutual("Lee Moss, Stu Larkin & 31 other mutual connections"), (33, ["Lee Moss", "Stu Larkin"]))
        self.assertEqual(outreach._mutual("J.C. Granger is a mutual connection"), (1, ["J.C. Granger"]))
        self.assertEqual(outreach._mutual("Ann Gray & Dee Jones are mutual connections"), (2, ["Ann Gray", "Dee Jones"]))
        self.assertEqual(outreach._mutual(""), (0, []))
        # LinkedIn's mask for a hidden name counts as a mutual and is never a name.
        self.assertEqual(outreach._mutual("LinkedIn Member is a mutual connection"), (1, []))
        self.assertEqual(outreach._mutual("LinkedIn Member, Sid Jansen & 2 other mutual connections"), (4, ["Sid Jansen"]))

    def test_a_first_degree_partner_overlap_without_contact(self):
        megadyne = {"kind": "partner", "what": "Megadyne", "role": "acme", "their_start": "2019-01", "their_end": "2026-03",
                  "owner_start": "2022-06"}
        s = outreach.score(person(degree="1st", shared=[megadyne]), self.roles)
        self.assertEqual(s["base"], 20)
        self.assertNotIn("nothing shared", s["base_why"])

    def test_an_undated_partnership_waits_for_the_owner(self):
        megadyne = {"kind": "partner", "what": "Megadyne", "role": "acme", "their_start": "2011-01", "their_end": "2021-05"}
        s = outreach.score(person(shared=[megadyne]), self.roles)
        self.assertEqual(s["base"], 6)
        self.assertIn("Megadyne undated", s["base_why"])
        dated = outreach._with_dates(person(shared=[megadyne]), {"megadyne": {"name": "Megadyne", "start": "2022-06"}})
        self.assertEqual(outreach.score(dated, self.roles)["base"], 6)  # she left before their Megadyne years
        self.assertEqual(outreach.score(outreach._with_dates(person(shared=[{**megadyne, "their_end": "2023-01"}]),
                                                             {"megadyne": {"start": "2022-06"}}), self.roles)["base"], 10)

    def test_a_partnership_dated_apart_from_the_tenure(self):
        megadyne = {"kind": "partner", "what": "Megadyne", "role": "acme", "their_start": "2011-01", "their_end": "2021-05"}
        self.assertTrue(outreach.overlap(megadyne, self.roles))
        self.assertFalse(outreach.overlap({**megadyne, "owner_start": "2022-06", "owner_end": "2025-08"}, self.roles))

    def test_a_partner_written_as_an_employer_is_not_strong(self):
        roles = {"acme": {"id": "acme", "company": "Acme Data", "start": "2019-03", "end": "present"}}
        partner = {"kind": "employer", "what": "Megadyne", "role": "acme", "their_start": "2020-01", "their_end": "2022-06"}
        self.assertEqual(outreach.score(person(shared=[partner]), roles)["base"], 10)
        self.assertEqual(outreach.score(person(), roles)["base"], 15)

    def test_address_patterns(self):
        self.assertEqual(outreach.pattern_of("Dana Lapid", "dlapid"), "flast")
        self.assertEqual(outreach.pattern_of("Felix Hanau", "felix"), "first")
        self.assertEqual(outreach.pattern_of("José Núñez", "jose.nunez"), "first.last")
        self.assertIsNone(outreach.pattern_of("Pat", "pat"))
        self.assertIsNone(outreach.pattern_of("Pat Doe", "ops"))

    def test_size_bands(self):
        self.assertEqual(outreach._size("1K-5K employees"), 5000)
        self.assertEqual(outreach._size("10,001+ employees"), 10001)
        self.assertEqual(outreach._size("51-200 employees"), 200)
        self.assertEqual(outreach._size(""), 0)

    def _factor(self, s, name):
        return next((x for x in s["factors"] if x["factor"] == name), None)

    def test_a_sibling_scores_as_a_peer(self):
        s = outreach.score(person(relevance="sibling", relevance_source="posting: Member of Technical Staff"), self.roles)
        self.assertEqual(self._factor(s, "relevance")["x"], 1.0)
        self.assertIn("sibling", self._factor(s, "relevance")["why"])
        self.assertLess(s["estimate"], outreach.score(person(), self.roles)["estimate"])

    def test_an_opener_read_from_a_summary_or_title_is_general(self):
        op = {"text": "x", "source": "https://t", "specific": True, "date": f"{date.today():%Y-%m}"}
        quoted = {"verdict": "pass", "quotes": {"opener": "We moved the cache to the edge.", "interests": []}}
        for read, x in ((None, 1.2), ("page", 1.2), ("summary", 1.0), ("title", 1.0)):
            f = self._factor(outreach.score(person(opener={**op, **({"read": read} if read else {})}, verify=quoted),
                                            self.roles), "opener")
            self.assertEqual(f["x"], x, read)
        self.assertIn("title only", self._factor(outreach.score(person(opener={**op, "read": "title"}), self.roles), "opener")["why"])

    def test_a_page_opener_verify_could_not_quote_is_general(self):
        op = {"text": "x", "source": "https://t", "specific": True, "date": f"{date.today():%Y-%m}", "read": "page"}
        # an opener Verify called "lightly verified", with no sentence behind it.
        f = self._factor(outreach.score(person(opener=op, verify={"verdict": "pass", "notes": "lightly verified"}), self.roles), "opener")
        self.assertEqual(f["x"], 1.0)
        self.assertIn("verify.quotes", f["why"])
        # Before Verify runs, and on a record from before `read` existed, nothing changes.
        self.assertEqual(self._factor(outreach.score(person(opener=op, verify=None), self.roles), "opener")["x"], 1.2)
        old = {k: v for k, v in op.items() if k != "read"}
        self.assertEqual(self._factor(outreach.score(person(opener=old), self.roles), "opener")["x"], 1.2)

    def test_a_recent_appearance_is_recency_and_rare_needs_a_window(self):
        from datetime import timedelta
        twelve = (date.today() - timedelta(days=12)).isoformat()
        base = dict(activity_source=None, activity=None, latest_post=None)
        # one podcast 12 days old once scored "posts rare" ×0.85.
        harry = outreach.score(person(activity="rare", activity_source=f"https://x/podcasts (one dated appearance, {twelve}; "
                                                                     "nothing else dated in six months)"), self.roles)
        self.assertEqual(self._factor(harry, "activity")["x"], 1.05)
        self.assertIn("12 days ago", self._factor(harry, "activity")["why"])
        self.assertIsNone(self._factor(outreach.score(person(activity="rare", activity_source="https://x/feed"), self.roles), "activity"))
        counted = outreach.score(person(activity="rare", activity_source="https://x/feed, counted over six months: two posts"), self.roles)
        self.assertEqual(self._factor(counted, "activity")["x"], .85)
        self.assertIsNone(self._factor(outreach.score(person(**{**base, "latest_post": "2mo"}), self.roles), "activity"))
        talk = outreach.score(person(**base, interests=[{"what": "a talk on edge caching", "source": "https://t", "date": twelve}]),
                              self.roles)
        self.assertEqual(self._factor(talk, "activity")["x"], 1.05)
        about = outreach.score(person(**base, interests=[{"what": "platforms", "kind": "about", "source": "https://t",
                                                          "date": date.today().isoformat()}]), self.roles)
        self.assertIsNone(self._factor(about, "activity"))
        self.assertEqual(outreach._window("latest post 11 months ago"), 0)
        self.assertEqual(outreach._window("the past year"), 12)

    def test_private_covers_military_and_veteran_status(self):
        for x in ("Headline says military veteran", "veteran status", "a Navy veteran", "served in the U.S. Navy",
                  "served in the army"):
            self.assertTrue(outreach.PRIVATE.search(x), x)
        for x in ("a veteran of three startups", "veterans of the cloud wars", "my work with the Navy"):
            self.assertFalse(outreach.PRIVATE.search(x), x)

    def test_experience_lines_against_employers_and_related(self):
        orgs = [{"kind": "employer", "what": "Acme Data", "role": "acme", "names": {"Acme Data"}},
                {"kind": "customer", "what": "Cyberdyne", "role": "acme", "names": {"Cyberdyne"}},
                {"kind": "partner", "what": "Megadyne", "role": "acme", "names": {"Megadyne"}, "owner_start": "2022-06"}]
        lines = ["Vice President, Site Reliability Engineering", "Globex · Full-time", "Jul 2024 - Present · 2 yrs 5 mos",
                 "Openshift Consultant", "Cyberdyne · Full-time", "Aug 2017 - May 2019 · 1 yr 10 mos",
                 "Acme Data", "3 yrs", "Engineer", "Jan 2020 - Jun 2021 · 1 yr 6 mos", "Senior Engineer", "Full-time",
                 "Jul 2021 - Dec 2022 · 1 yr 6 mos", "Megadyne Partner Lead", "Initrode · Contract", "2012 - 2013",
                 "Engineer", "Megadyne Technologies", "2023 - Present"]
        got = {s["what"]: s for s in outreach._experience_shared(lines, orgs)}
        self.assertEqual((got["Cyberdyne"]["their_start"], got["Cyberdyne"]["their_end"]), ("2017-08", "2019-05"))
        self.assertEqual((got["Acme Data"]["their_start"], got["Acme Data"]["their_end"]), ("2020-01", "2022-12"))
        self.assertEqual(got["Megadyne"]["their_start"], "2023-01")  # the title "Megadyne Partner Lead" is not an employer
        self.assertNotIn("their_end", got["Megadyne"])
        self.assertEqual(got["Megadyne"]["owner_start"], "2022-06")
        self.assertTrue(all(s["provisional"] for s in got.values()))

    def test_a_search_or_read_date_is_not_an_appearance(self):
        from datetime import timedelta
        today, five = date.today().isoformat(), (date.today() - timedelta(days=5)).isoformat()
        quiet = dict(latest_post=None, interests=[])
        # "web search <today> found no talk" once scored a dated appearance 0 days ago.
        s = outreach.score(person(**quiet, activity=None, activity_source=f"web search {today} found no talk, post or "
                                                                          "interview by them after Dec 2023"), self.roles)
        self.assertIsNone(self._factor(s, "activity"))
        for src in (f"linkedin activity page, read {today}: nothing in six months",
                    f"searched {five}: nothing in six months", f"as of {five}, nothing in the past six months"):
            self.assertEqual(self._factor(outreach.score(person(**quiet, activity="none", activity_source=src), self.roles),
                                          "activity")["x"], .8, src)
        s = outreach.score(person(**quiet, activity="rare", activity_source=f"https://x/podcasts (one episode, {five})"), self.roles)
        self.assertEqual(self._factor(s, "activity")["x"], 1.05)

    def test_a_window_in_days_weeks_half_years_or_since_a_month(self):
        n = date.today().year * 12 + date.today().month - 1 - 6
        since = f"posts since {date(n // 12, n % 12 + 1, 1):%B %Y}: one"
        for t in ("two posts in the past 180 days", "one post in 26 weeks", "counted over half a year: one talk", since,
                  f"posts since {n // 12}-{n % 12 + 1:02d}"):
            self.assertEqual(outreach._window(t), 6, t)
        for t in ("Head of SRE for 6 years; latest post 11 months ago", "spent 3 years at Acme", "4 years as a VP"):
            self.assertEqual(outreach._window(t), 0, t)

    def test_private_reads_a_military_status_not_a_career(self):
        for x in ("As a 20-year infrastructure veteran", "veteran SRE leaders", "a veteran engineering team",
                  "an industry veteran of edge computing", "a veteran of three startups"):
            self.assertFalse(outreach.PRIVATE.search(x), x)
        for x in ("served in the United States Army", "Thank you for your service in the Navy", "a former Marine",
                  "U.S. Air Force (retired)", "his military service", "served eight years in the Navy", "USMC",
                  "a disabled veteran"):
            self.assertTrue(outreach.PRIVATE.search(x), x)

    def test_undated_reads_the_kind_and_else_the_what(self):
        for k in ("about", "linkedin About", "About line", "LinkedIn headline", "headline (LinkedIn)",
                  "bio, conference page", "profile", "title", "linkedin About, read 2026-11-10; undated"):
            self.assertTrue(outreach._undated(k), k)
        for k in ("talk title", "talk", "episode", "talk bio"):
            self.assertFalse(outreach._undated(k), k)
        self.assertTrue(outreach._undated(None, "About line: platforms that hold"))
        self.assertTrue(outreach._undated(None, "LinkedIn headline: builder of data planes"))
        self.assertFalse(outreach._undated(None, "a talk at KubeCon on caching"))
        self.assertFalse(outreach._undated(None, "spoke about cache keys"))

    def test_a_malformed_quotes_field_scores_and_does_not_crash(self):
        op = {"text": "your edge caching talk", "source": "https://example.org/talk", "specific": True, "read": "page",
              "date": f"{date.today():%Y-%m}"}
        for q in (["a sentence"], "a sentence", {"interests": ["x"]}):
            s = outreach.score(person(opener=op, verify={"verdict": "pass", "quotes": q}), self.roles)
            self.assertEqual(self._factor(s, "opener")["x"], 1.0, q)
        s = outreach.score(person(opener=op, verify={"verdict": "pass", "quotes": {"opener": "Cache keys are the API."}}), self.roles)
        self.assertEqual(self._factor(s, "opener")["x"], 1.2)
        self.assertIn("estimate", outreach.score(person(verify="pass"), self.roles))
        s = outreach.score(person(opener={**op, "read": "unrecorded"}), self.roles)
        self.assertEqual(self._factor(s, "opener")["x"], 1.0)
        self.assertIn("no opener.read", self._factor(s, "opener")["why"])

    def test_a_group_ends_at_its_tenure_and_a_single_position_needs_its_company_slot(self):
        orgs = [{"kind": "partner", "what": "Megadyne", "role": "acme", "names": {"Megadyne"}},
                {"kind": "employer", "what": "Acme Data", "role": "acme", "names": {"Acme Data"}}]
        # the single positions after the Megadyne group carry no employment type.
        nia = ["Megadyne Technologies", "10 yrs 1 mo", "Director Solutions Engineering", "Jul 2019 - May 2021 · 1 yr 11 mos",
               "Greater Springfield Area", "Technical Project Manager", "May 2011 - Mar 2013 · 1 yr 11 mos",
               "Council Member", "Springfield Pre-Sales Community", "Jan 2020 - Dec 2020 · 1 yr", "Springfield, Illinois",
               "Technology Consultant", "Initech Consulting", "Jul 2008 - May 2011 · 2 yrs 11 mos",
               "Teaching Assistant", "A State Faculty Association", "2006 – 2008"]
        got = [(s["what"], s["their_start"], s.get("their_end")) for s in outreach._experience_shared(nia, orgs)]
        self.assertEqual(got, [("Megadyne", "2011-05", "2021-05")])
        emp = ["Acme Data", "3 yrs", "Engineer", "Jan 2020 - Dec 2022 · 3 yrs", "Consultant", "Globex", "Jan 2012 - Dec 2016 · 5 yrs"]
        got = [(s["their_start"], s.get("their_end")) for s in outreach._experience_shared(emp, orgs)]
        self.assertEqual(got, [("2020-01", "2022-12")])
        # A description line naming a customer is not a company slot; an alias the owner set is.
        cust = [{"kind": "customer", "what": "Umbrella", "role": "acme", "names": {"Umbrella", "Umbrella Global Tech"}}]
        desc = ["Globex", "6 yrs", "Principal Architect", "Jan 2021 - Present · 5 yrs", "Key accounts:", "Umbrella",
                "Senior Architect", "Jan 2019 - Dec 2020 · 2 yrs"]
        self.assertEqual(outreach._experience_shared(desc, cust), [])
        got = outreach._experience_shared(["Staff Engineer", "Umbrella Global Tech · Full-time", "Jan 2019 - Present · 7 yrs"], cust)
        self.assertEqual([(s["what"], s["their_start"]) for s in got], [("Umbrella", "2019-01")])

    def test_a_name_key_drops_honorifics_credentials_and_the_degree(self):
        for a, b in (("Dr. Zed Gantry", "Zed Gantry"), ("Rod Corwin PhD • 2nd", "Rod Corwin"),
                     ("Rhea Maddox, PMP", "Rhea Maddox"), ("Sam Roe Jr.", "Sam Roe")):
            self.assertEqual(outreach._name_key(a), outreach._name_key(b), a)
        d = Path(tempfile.mkdtemp())
        (d / "map.md").write_text("name: Zed Gantry\nname: Rod Corwin\n")
        (d / "linkedin.json").write_text(json.dumps({"people": [
            {"slug": "z", "searches": ["leaders-dis"], "card": {"name": "Dr. Zed Gantry"}},
            {"slug": "r", "searches": ["leaders-cto"], "card": {"name": "Rod Corwin PhD • 2nd"}}]}))
        self.assertEqual(outreach._unreached(d), [])
        shutil.rmtree(d)

    def test_map_leads_are_people_under_any_heading_or_bold_key(self):
        d = Path(tempfile.mkdtemp())
        for text, want in (("recruiter: Unnamed\nrecruiter: Nobody named on the posting\nrecruiter: TBD\n"
                            "recruiter: Talent Acquisition (no name given)\nName: Soylent Holdings Ltd (the parent)\n", []),
                           ("## Recruiter\n- Jo Pike, Recruiter, Greenhouse metadata\n\n## Leaders\n- Ann Bee, VP\n",
                            [("recruiter", "Jo Pike")]),
                           ("**Recruiter**: Jo Pike\n", [("recruiter", "Jo Pike")]),
                           ("name: Dr. Zed Gantry, Head of Distribution\nname: Ana de la Cruz (likely)\n",
                            [("name", "Zed Gantry"), ("name", "Ana de la Cruz")])):
            (d / "map.md").write_text(text)
            self.assertEqual([(x["kind"], x["who"]) for x in outreach._map_leads(d)], want, text)
        shutil.rmtree(d)

    # The scorer's rules for a 35-person company.
    COLD = dict(degree="3rd", shared=[], mutual_count=0, channel="inmail", opener={})

    def test_the_executive_discount_applies_only_above_200_people(self):
        small = outreach.score(person(relevance="executive", seniority="c_suite", company_size="35"), self.roles)
        self.assertEqual(self._factor(small, "relevance")["x"], 1.0)
        self.assertIn("only above 200", self._factor(small, "relevance")["why"])
        for size in ("201-500 employees", "1K-5K employees", ""):
            big = outreach.score(person(relevance="executive", seniority="c_suite", company_size=size), self.roles)
            self.assertEqual(self._factor(big, "relevance")["x"], .8, size)

    def test_the_cards_degree_stands_where_the_records_disagrees(self):
        s = outreach.score(person(**{**self.COLD, "degree": "2nd"}, degree_card="3rd+", degree_source="profile"), self.roles)
        self.assertEqual(s["base"], 3)
        self.assertIn("the card says 3rd, the record 2nd: the card's taken", s["base_why"])
        owner = outreach.score(person(**{**self.COLD, "degree": "2nd"}, degree_card="3rd+", degree_source="owner"), self.roles)
        self.assertEqual(owner["base"], 6)
        same = outreach.score(person(**{**self.COLD, "degree": "2nd"}, degree_card="2nd"), self.roles)
        self.assertNotIn("card", same["base_why"])

    def test_an_unconfirmed_role_scores_seven_tenths(self):
        s = outreach.score(person(currency="unconfirmed"), self.roles)
        self.assertEqual((self._factor(s, "currency")["x"], self._factor(s, "currency")["why"]), (.7, "role unconfirmed"))
        self.assertIsNone(self._factor(outreach.score(person(currency="confirmed"), self.roles), "currency"))
        self.assertLess(s["estimate"], outreach.score(person(), self.roles)["estimate"])

    def test_an_invited_address_and_a_tiny_companys_cold_base_are_labelled_priors(self):
        invited = outreach.score(person(email={"address": "pat@globex.example.com", "status": "published", "invited": True,
                                               "source": "https://globex.example.com/contact"}), self.roles)
        ch = self._factor(invited, "channel")
        self.assertEqual(ch["x"], 1.5)
        self.assertIn("a prior until 20 outcomes", ch["why"])
        published = outreach.score(person(email={"address": "pat@globex.example.com", "status": "published", "source": "u"}), self.roles)
        self.assertEqual(self._factor(published, "channel")["x"], 1.2)
        tiny = outreach.score(person(**self.COLD, company_size="35"), self.roles)
        self.assertEqual(tiny["base"], 5)
        self.assertIn("cold, at a company of 35, a prior until 20 outcomes", tiny["base_why"])
        self.assertEqual(outreach.score(person(**self.COLD, company_size="51"), self.roles)["base"], 3)
        self.assertEqual(outreach.score(person(**self.COLD), self.roles)["base"], 3)
        later = outreach.score(person(**self.COLD, company_size="35"), self.roles, settled=24)
        self.assertIn("calibrate has 24 outcomes", later["base_why"])

    def test_a_title_keeps_the_job_and_drops_private_and_affinity_fragments(self):
        self.assertEqual(outreach._clean_title("Vandelay | Army Veteran"), "Vandelay")
        self.assertEqual(outreach._clean_title("VP Field Engineering | USMC"), "VP Field Engineering")
        self.assertEqual(outreach._clean_title("CTO (she/her) · Women in Tech · Globex"), "CTO · Globex")
        self.assertEqual(outreach._clean_title("Senior Software Engineer at Globex"), "Senior Software Engineer at Globex")
        for t in ("Proud Navy veteran", "Follower of Christ | CTO", "Women in AI", "Dad of 3 | VP Sales", "he/him"):
            self.assertTrue(outreach._title_fragments(t), t)
        for t in ("Founding Engineer", "VP Field Engineering", "Head of Developer Relations", "a veteran of three startups",
                  "Partner Solutions Architect", "Christian Lopez's team lead"):
            self.assertFalse(outreach._title_fragments(t), t)


class Workspace(unittest.TestCase):
    def setUp(self):
        self.ws = workspace()

    def tearDown(self):
        shutil.rmtree(self.ws)

    def test_list_groups_a_company_newest_first_and_drops_closed(self):
        rows = outreach.open_apps(self.ws)
        self.assertEqual([r["company"] for r in rows], ["Globex"])
        self.assertEqual(rows[0]["folder"], "2026-11-05 Globex - VP Solutions")  # the prefix is stripped
        self.assertEqual([a["role"] for a in rows[0]["also"]], ["Field CTO"])
        self.assertEqual(outreach.open_apps(self.ws, "hooli"), [])
        self.assertEqual(len(outreach.open_apps(self.ws, "hooli", everything=True)), 1)

    def test_ids_are_cached_and_the_header_kept(self):
        (self.ws / "state").mkdir()
        (self.ws / "state" / "outreach.yaml").write_text("# owner's note\nrelated:\n- name: Initrode\n")
        outreach.set_ids(self.ws, ["company:Globex=123", 'school:"State U"=9'])
        text = (self.ws / "state" / "outreach.yaml").read_text()
        self.assertTrue(text.startswith("# owner's note\n"))
        data = yaml.safe_load(text)
        self.assertEqual(data["linkedin_ids"], {"companies": {"Globex": 123}, "schools": {"State U": 9}})
        self.assertEqual(outreach.context(self.ws)["related"], [{"name": "Initrode"}])

    def test_merge_folds_cards_profiles_and_experience_per_person(self):
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        recs = [{"kind": "card", "search": "first-degree", "slug": "pat", "name": "Pat Doe", "degree": "2nd", "url": "u#a"},
                {"kind": "card", "search": "shared-employer", "slug": "pat", "name": "Pat Doe", "degree": "2nd", "url": "u#b"},
                {"kind": "profile", "slug": "pat", "name": "Pat Doe", "followers": "900", "url": "u#p"},
                {"kind": "experience", "slug": "pat", "lines": ["VP", "Globex · Full-time", "Jan 2024 - Present"], "url": "u#e"}]
        dump = self.ws / "dump.txt"
        dump.write_text("CARDSDUMP " + " ".join(json.dumps(r) for r in recs) + " CARDSEND")
        out = outreach.merge(self.ws, folder, [dump])
        self.assertEqual(out["people"], 1)
        p = json.loads((folder / "outreach" / "linkedin.json").read_text())["people"][0]
        self.assertEqual(p["searches"], ["first-degree", "shared-employer"])
        self.assertEqual(p["experience"][2], "Jan 2024 - Present")
        self.assertEqual(p["profile"]["followers"], "900")
        self.assertTrue(Path(out["evidence"]).is_file())
        self.assertNotIn("not_rendered", out)

    def test_merge_keeps_a_search_pages_filters_and_says_which_never_rendered(self):
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        recs = [{"kind": "search", "search": "first-degree", "slug": "search:first-degree", "cards": 0, "results": "", "empty": False,
                 "filters": {"currentCompany": "[\"7\"]", "network": "[\"F\"]"}},
                {"kind": "search", "search": "leaders", "slug": "search:leaders", "cards": 0, "results": "", "empty": True, "filters": {"keywords": "VP"}}]
        dump = self.ws / "dump.json"
        dump.write_text(json.dumps(recs))
        out = outreach.merge(self.ws, folder, [dump])
        self.assertEqual(out["not_rendered"], ["first-degree"])
        held = {s["search"]: s for s in json.loads((folder / "outreach" / "linkedin.json").read_text())["searches"]}
        self.assertEqual(held["first-degree"]["filters"]["network"], "[\"F\"]")
        self.assertIs(held["leaders"]["empty"], True)

    def _folder(self, draft=DRAFT, **kw):
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        (folder / "outreach" / "people").mkdir(parents=True)
        (folder / "outreach" / "drafts").mkdir()
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(**kw)))
        (folder / "outreach" / "drafts" / "pat.md").write_text(draft)
        return folder

    def test_a_good_draft_passes_check_and_renders(self):
        folder = self._folder(relevance_source="posting: reports to the VP Field Engineering")
        res = outreach.check(self.ws, folder)
        self.assertTrue(res[0]["ok"], [g for g in res[0]["gates"] if not g["ok"]])
        out = outreach.render(self.ws, folder)
        self.assertEqual(out["people"], 1)
        md = (folder / "outreach" / "targets.md").read_text()
        self.assertIn("Pat Doe", md)
        self.assertIn("priors", md)
        self.assertEqual(json.loads((folder / "outreach" / "targets.json").read_text())["people"][0]["draft"], "pat.md")
        self.assertIn("Provisional", md)
        self.assertIsNone(outreach.open_apps(self.ws)[0]["outreach"])
        outreach.set_relate(folder, "ok", None, "6,14,2")
        outreach.render(self.ws, folder)
        self.assertNotIn("Provisional", (folder / "outreach" / "targets.md").read_text())
        self.assertEqual(outreach.open_apps(self.ws)[0]["outreach"], json.loads((folder / "outreach" / "targets.json").read_text())["date"])

    def test_an_empty_run_renders_nothing_and_stays_pending(self):
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        (folder / "outreach").mkdir()
        self.assertEqual(outreach.render(self.ws, folder)["people"], 0)
        self.assertFalse((folder / "outreach" / "targets.json").exists())
        (folder / "outreach" / "targets.json").write_text(json.dumps({"date": "2026-11-09", "people": []}))
        self.assertIsNone(outreach.open_apps(self.ws)[0]["outreach"])
        res = outreach.check(self.ws, folder)
        self.assertFalse(res[0]["ok"])

    def test_the_pick_needs_a_draft_and_nobody_else_does(self):
        folder = self._folder()
        (folder / "outreach" / "people" / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe")))
        res = {r["slug"]: r for r in outreach.check(self.ws, folder)}
        self.assertTrue(res["pat"]["ok"])
        self.assertNotIn("sam", res)  # nobody picked: a person with no draft is research
        outreach.pick(self.ws, folder, "sam")
        res = {r["slug"]: r for r in outreach.check(self.ws, folder)}
        self.assertFalse(res["sam"]["ok"])  # the pick is written to, so its draft must exist
        self.assertEqual(res["sam"]["gates"][0]["gate"], "exists")
        self.assertNotIn("pat", res)  # archived, not checked

    def test_a_role_id_is_not_a_fact(self):
        folder = self._folder(draft=DRAFT.replace("facts: [acme-winrate]", "facts: [acme]"))
        res = outreach.check(self.ws, folder)[0]
        self.assertIn("role id", next(g for g in res["gates"] if g["gate"] == "facts")["detail"])

    def test_map_size_overrides_the_records(self):
        folder = self._folder(company_size="5K-10K")
        (folder / "outreach" / "map.md").write_text("# Map\n\nsize: 150\n")
        outreach.render(self.ws, folder)
        why = json.loads((folder / "outreach" / "targets.json").read_text())["people"][0]["factors"]
        self.assertIn("small", next(f["why"] for f in why if f["factor"] == "seniority"))

    def test_merge_is_additive(self):
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        a, b = self.ws / "a.txt", self.ws / "b.txt"
        a.write_text("CARDSDUMP " + json.dumps({"kind": "card", "search": "leaders", "slug": "pat", "name": "Pat"}) + " CARDSEND")
        b.write_text("CARDSDUMP " + json.dumps({"kind": "card", "search": "leaders", "slug": "sam", "name": "Sam"}) + " CARDSEND")
        outreach.merge(self.ws, folder, [a])
        self.assertEqual(outreach.merge(self.ws, folder, [b])["people"], 2)

    def test_applied_companies_are_not_past_employers(self):
        (self.ws / "state").mkdir(exist_ok=True)
        (self.ws / "state" / "outreach.yaml").write_text(yaml.safe_dump({
            "related": [{"name": "Megadyne", "kind": "partner", "role": "acme"}],
            "linkedin_ids": {"companies": {"Acme Data": 1, "Megadyne": 2, "Globex": 3}, "schools": {"State U": 9}}}))
        k = outreach.ids_by_kind(self.ws)
        self.assertEqual(k["employers"], {"Acme Data": 1})
        self.assertEqual(k["related"], {"Megadyne": 2})
        self.assertEqual(k["applied"], {"Globex": 3})
        self.assertEqual(k["past_company"], ["1", "2"])

    def test_relate_counts_the_budget_across_runs(self):
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        outreach.set_relate(folder, "ok", None, "6,14,4")
        self.assertTrue(outreach.budget(folder)["spent"])
        with self.assertRaises(SystemExit):
            outreach.set_relate(folder, "ok", None, "2,6,0")
        self.assertTrue(outreach.set_relate(folder, "ok", None, "0,0,0")["over"] is None)
        r = outreach.set_relate(folder, "ok", None, "2,6,0", approved="2026-11-10")
        self.assertEqual(outreach.set_relate(folder, "ok", None, "0,0,0")["approved"], "2026-11-10")
        self.assertEqual(len(r["runs"]), 3)
        self.assertEqual(r["total"]["profile"], 20)
        self.assertEqual(r["over"], {"search": 2, "profile": 6})

    def test_drafts_at_one_company_are_read_together(self):
        folder = self._folder()
        (folder / "outreach" / "people" / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe")))
        (folder / "outreach" / "drafts" / "sam.md").write_text(DRAFT.replace("person: pat", "person: sam"))
        company = outreach.check(self.ws, folder)[-1]
        self.assertEqual(company["slug"], "(company)")
        bad = {g["gate"] for g in company["gates"] if not g["ok"]}
        self.assertIn("same-sentence", bad)
        self.assertIn("same-subject", bad)

    def test_the_shared_sign_off_is_not_a_shared_sentence(self):
        folder = self._folder()
        sign = "\n\nKindest regards,\nAlex Example\nlinkedin.com/in/alexexample\n"
        one = DRAFT.replace("Alex Example\nlinkedin.com/in/alexexample", sign.strip())
        two = ("---\nperson: sam\nname: Sam Roe\nchannel: inmail\nfacts: [acme-winrate]\n---\n## InMail\n"
               "Sam, a different note entirely about the platform team and its hiring this quarter." + sign)
        (folder / "outreach" / "drafts" / "pat.md").write_text(one)
        # Two drafts remain only as the pick and the introduction to them (owner, 2026-11-10).
        (folder / "outreach" / "people" / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe", channel="inmail",
                                                                                  intro_for="Pat Doe")))
        (folder / "outreach" / "drafts" / "sam.md").write_text(two)
        company = outreach.check(self.ws, folder)[-1]
        self.assertTrue(company["ok"], company["gates"])

    def test_render_orders_the_case_lists_paths_and_waits_for_a_pick(self):
        folder = self._folder(mutual_names=["Chris R"], relevance="function_leader")
        peo = folder / "outreach" / "people"
        (peo / "hm.json").write_text(json.dumps(person(slug="hm", name="Hana M", relevance="hiring_manager",
                                                       relevance_source="the posting: reports to the Head of SA",
                                                       mutual_names=["Chris R"], degree="3rd")))
        (peo / "cro.json").write_text(json.dumps(person(slug="cro", name="Cal R", relevance="executive", seniority="c_suite")))
        outreach.render(self.ws, folder)
        md = (folder / "outreach" / "targets.md").read_text()
        self.assertLess(md.index("Hana M"), md.index("Pat Doe"))
        self.assertLess(md.index("Pat Doe"), md.index("Cal R"))
        self.assertNotIn("## Send order", md)  # one person per application: no order of sends
        self.assertIn("Nobody is picked yet", md.split("## Write to")[1])
        self.assertIn("Chris R: on 2 cards", md)

    def test_the_role_title_is_not_a_shared_sentence(self):
        folder = self._folder()
        (folder / "posting.md").write_text("# Senior Director Digital Native Customer Engineering Platform Lead\n")
        line = "I applied for the Senior Director Digital Native Customer Engineering Platform Lead role. "
        for slug, body in (("pat", "We met at Acme long ago and I kept your talk notes."),
                           ("sam", "Your team's work on edge caching is the reason I am writing.")):
            (folder / "outreach" / "drafts" / f"{slug}.md").write_text(
                f"---\nperson: {slug}\nname: X\nchannel: inmail\nfacts: [acme-winrate]\n---\n## InMail\n{line}{body}\n")
        (folder / "outreach" / "people" / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe")))
        company = outreach.check(self.ws, folder)[-1]
        self.assertTrue([g for g in company["gates"] if g["gate"] == "same-sentence"][0]["ok"])

    def test_a_title_read_opener_leaves_the_next_drafts_letter_gate_working(self):
        # The opener-read loop reused the name holding the letter's shingles, and
        # the next draft's letter gate raised TypeError (set & str).
        talk = {"text": "your Soylent Signals episode on banks coming onchain", "source": "https://x.com/podcasts",
                "specific": True, "read": "title", "date": f"{date.today():%Y-%m}"}
        folder = self._folder(opener=talk, channel="inmail", email=None)
        (folder / "cover-letter.md").write_text("I have spent ten years building the data layer under real time systems.\n")
        (folder / "outreach" / "people" / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe")))
        drafts = folder / "outreach" / "drafts"
        (drafts / "pat.md").write_text("---\nperson: pat\nname: Pat Doe\nchannel: inmail\nfacts: [acme-winrate]\n"
                                       "owner_reads: https://x.com/podcasts/1\n---\n## InMail\n"
                                       "You've been talking about banks coming onchain.\n")
        (drafts / "sam.md").write_text("---\nperson: sam\nname: Sam Roe\nchannel: inmail\nfacts: [acme-cycle]\n---\n"
                                       "## InMail\nI have spent ten years building the data layer under real time systems.\n")
        res = {r["slug"]: {g["gate"]: g for g in r["gates"]} for r in outreach.check(self.ws, folder)}
        self.assertFalse(res["sam"]["letter"]["ok"])
        self.assertIn("(company)", res)

    def test_the_company_pass_compares_what_follows_the_dated_clause(self):
        # Rewrite, 2026-11-10: two drafts naming the role alike shared "recently applied for ... (on
        # November 5), and I", and Write reworded the role in each draft to get past the gate.
        folder = self._folder()
        (folder / "posting.md").write_text("# VP Field CTO\n")
        (folder / "outreach" / "people" / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe")))
        drafts = folder / "outreach" / "drafts"
        clause = "I recently applied for Acme's VP Field CTO position (on November 5), and I "
        (drafts / "pat.md").write_text("---\nperson: pat\nname: Pat Doe\nchannel: email\nfacts: [acme-winrate]\n---\n"
                                       "## Email\nSubject: Acme's field\n\nHi Pat,\n\n" + clause
                                       + "wanted you to hear it from me first.\n\n"
                                       "## Connection note\nPat, " + clause + "think we overlapped.\n")
        (drafts / "sam.md").write_text("---\nperson: sam\nname: Sam Roe\nchannel: inmail\nfacts: [acme-cycle]\n---\n"
                                       "## InMail\nHi Sam,\n\n" + clause + "hear your platform team is the reason.\n")
        gate = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}
        self.assertTrue(gate["same-sentence"]["ok"], gate["same-sentence"]["detail"])
        # What follows the clause still counts.
        (drafts / "sam.md").write_text((drafts / "sam.md").read_text().replace(
            "hear your platform team is the reason.", "wanted you to hear it from me first."))
        gate = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}
        self.assertFalse(gate["same-opening"]["ok"])
        self.assertEqual(outreach._after_opening("Subject: Hi\nHi Pat,\n\n" + clause + "hear it."),
                         "Subject: Hi\nhear it.")
        # A note to forward opens on the clause mid-section; it is the clause there too.
        self.assertEqual(outreach._after_opening("Hi Dee,\n\n" + clause + "hoped you know Sam. A note to forward:\n\n\"Sam, I'm Alex. "
                                                 + clause + "would value fifteen minutes.\""),
                         "hoped you know Sam. A note to forward:\n\n\"Sam, I'm Alex. would value fifteen minutes.\"")

    def test_every_section_is_gated_not_only_the_first(self):
        folder = self._folder()
        (folder / "cover-letter.md").write_text("I have spent ten years building the data layer under real time systems.\n")
        (folder / "outreach" / "drafts" / "pat.md").write_text(
            "---\nperson: pat\nname: Pat Doe\nchannel: email\nfacts: [acme-winrate]\n---\n## Email\nSubject: Hello\n\n"
            + "I applied for the role and would love a word. " * 8 + "\n\nKindest regards,\nAlex Example\nhttps://x\n\n"
            "## InMail\nI have spent ten years building the data layer under real time systems.\n")
        gates = {g["gate"]: g for g in outreach.check(self.ws, folder, ["pat"])[0]["gates"]}
        self.assertFalse(gates["letter"]["ok"])

    def test_a_fact_that_ends_unresolved_needs_accepts_open(self):
        folder = self._folder()
        bank = yaml.safe_load((self.ws / "facts" / "facts.yaml").read_text())
        bank["roles"][0]["facts"].append({"id": "acme-lost", "text": "Built a cost model. The figure is retired."})
        (self.ws / "facts" / "facts.yaml").write_text(yaml.safe_dump(bank))
        body = "---\nperson: pat\nname: Pat Doe\nchannel: inmail\nfacts: [acme-lost]\n{extra}---\n## InMail\nI applied for the role.\n"
        d = folder / "outreach" / "drafts" / "pat.md"
        d.write_text(body.format(extra=""))
        self.assertFalse({g["gate"]: g for g in outreach.check(self.ws, folder, ["pat"])[0]["gates"]}["unresolved"]["ok"])
        d.write_text(body.format(extra="accepts_open: [acme-lost]\n"))
        self.assertTrue({g["gate"]: g for g in outreach.check(self.ws, folder, ["pat"])[0]["gates"]}["unresolved"]["ok"])

    def test_relate_ok_waits_for_every_leader_card_to_be_tagged(self):
        folder = self._folder(relevance_source="posting: reports to the VP Field Engineering")
        cand = folder / "outreach" / "candidates"
        cand.mkdir(exist_ok=True)
        (cand / "vp.json").write_text(json.dumps({"name": "Val P", "title": "VP Presales"}))
        with self.assertRaises(SystemExit):
            outreach.set_relate(folder, "ok", None, "0,0,0")
        (cand / "vp.json").write_text(json.dumps({"name": "Val P", "title": "VP Presales", "relevance": "function_leader",
                                                  "seniority": "vp", "relevance_source": "posting: reports to the VP Presales"}))
        self.assertEqual(outreach.set_relate(folder, "ok", None, "0,0,0")["status"], "ok")

    def test_the_workspace_sets_its_own_opening_and_closing(self):
        folder = self._folder()
        (self.ws / "state").mkdir(exist_ok=True)
        (self.ws / "state" / "outreach.yaml").write_text(
            "drafts:\n  opening: \"Last week I applied for {position}, and I\"\n  closing: \"Best,\"\n")
        d = folder / "outreach" / "drafts" / "pat.md"
        gates = {g["gate"]: g for g in outreach.check(self.ws, folder, ["pat"])[0]["gates"]}
        self.assertFalse(gates["closing"]["ok"])
        self.assertIn("Best,", gates["closing"]["detail"])
        self.assertFalse(gates["opening"]["ok"])
        d.write_text(DRAFT.replace("Kindest regards,", "Best,")
                     .replace("I recently applied for the Field CTO role at Globex (on November 5), and I'm",
                              "Last week I applied for the Field CTO role at Globex, and I'm")
                     .replace("I recently applied for Globex's Field CTO role (on November 5), and I'd",
                              "Last week I applied for Globex's Field CTO role, and I'd"))
        gates = {g["gate"]: g for g in outreach.check(self.ws, folder, ["pat"])[0]["gates"]}
        self.assertTrue(gates["closing"]["ok"], gates["closing"]["detail"])
        self.assertTrue(gates["opening"]["ok"], gates["opening"]["detail"])

    def test_outreach_closes_with_kindest_regards(self):
        folder = self._folder()
        d = folder / "outreach" / "drafts" / "pat.md"
        d.write_text(DRAFT.replace("Kindest regards,\n", ""))
        gates = {g["gate"]: g for g in outreach.check(self.ws, folder, ["pat"])[0]["gates"]}
        self.assertFalse(gates["closing"]["ok"])

    def test_a_draft_cannot_claim_what_the_bank_rules_out(self):
        folder = self._folder()
        bank = yaml.safe_load((self.ws / "facts" / "facts.yaml").read_text())
        bank.setdefault("person", {})["gpu_infrastructure"] = False
        (self.ws / "facts" / "facts.yaml").write_text(yaml.safe_dump(bank))
        (folder / "outreach" / "drafts" / "pat.md").write_text(
            "---\nperson: pat\nname: Pat Doe\nchannel: inmail\nfacts: [acme-winrate]\n---\n## InMail\n"
            "I applied for the role. At Acme I ran GPU clusters for inference and I'd love fifteen minutes.\n")
        gates = {g["gate"]: g for g in outreach.check(self.ws, folder, ["pat"])[0]["gates"]}
        self.assertFalse(gates["limits"]["ok"])

    def test_a_note_naming_a_broker_is_not_a_citation(self):
        folder = self._folder(verify={"verdict": "pass", "notes": "RocketReach and PowerToFly pages not read"})
        res = outreach.check(self.ws, folder, ["pat"])[0]
        self.assertNotIn("brokers", {g["gate"] for g in res["gates"] if not g["ok"]})

    def test_candidates_and_the_merge_budget(self):
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        (folder / "outreach").mkdir(parents=True)
        people = [{"slug": f"p{i}", "url": f"https://www.linkedin.com/in/p{i}/", "searches": [f"leaders-{i % 7}"],
                   "card": {"name": f"P {i}", "degree": "2nd" if i else "1st", "headline": "VP Sales at Globex",
                            "mutual": "A B is a mutual connection"},
                   "profile": {"name": f"P {i}"} if i < 7 else {}, "experience": ["x"] if i < 7 else [], "education": []}
                  for i in range(9)]
        (folder / "outreach" / "linkedin.json").write_text(json.dumps({"date": "2026-11-10", "people": people}))
        rows = outreach.candidates(self.ws, folder)
        self.assertEqual(len(rows), 9)
        self.assertTrue((folder / "outreach" / "candidates" / "p3.json").exists())
        self.assertEqual(outreach.budget(folder)["total"], {"search": 7, "profile": 14})
        self.assertTrue(outreach.budget(folder)["spent"])
        dump = self.ws / "dump.json"
        dump.write_text(json.dumps([{"kind": "profile", "slug": "p8", "name": "P 8", "headline": "VP"}]))
        with self.assertRaises(SystemExit):
            outreach.merge(self.ws, folder, [str(dump)])
        self.assertEqual(outreach.merge(self.ws, folder, [str(dump)], approved="2026-11-10")["pages_held"]["profile"], 15)
        dump.write_text(json.dumps([{"kind": "search", "search": "shared-employer", "slug": "search:shared-employer", "cards": 0}]))
        self.assertEqual(outreach.merge(self.ws, folder, [str(dump)], approved="2026-11-10")["pages_held"]["search"], 8)

    def test_brokers_and_the_intermediary_are_caught(self):
        folder = self._folder(via="Dee Jones",
                              interests=[{"what": "x", "source": "https://rocketreach.co/pat"}])
        res = outreach.check(self.ws, folder, ["pat"])[0]
        bad = {g["gate"] for g in res["gates"] if not g["ok"]}
        self.assertIn("brokers", bad)
        self.assertNotIn("via", bad)
        d = DRAFT.replace("If you're not the right person", "Dee suggested you; if you're not the right person")
        (folder / "outreach" / "drafts" / "pat.md").write_text(d)
        self.assertIn("via", {g["gate"] for g in outreach.check(self.ws, folder, ["pat"])[0]["gates"] if not g["ok"]})

    def test_a_draft_may_not_repeat_the_cover_letter(self):
        folder = self._folder()
        body = DRAFT.split("## Email")[1].split("\n\n")[1]
        (folder / "cover-letter.md").write_text("Dear team,\n\n" + body + "\n")
        res = outreach.check(self.ws, folder, ["pat"])[0]
        self.assertFalse(next(g for g in res["gates"] if g["gate"] == "letter")["ok"])

    def test_check_catches_dashes_private_lines_unknown_facts_figures_and_personal_mail(self):
        bad = (DRAFT.replace("acme-winrate", "acme-nope").replace("75%", "90%").replace("though I", "— I")
               .replace("pat@globex.example.com", "pat@gmail.com").replace("caught your talk", "saw your kids at church after your talk"))
        folder = self._folder(bad, email={"address": "pat@gmail.com", "status": "inferred", "source": "x"})
        gates = {g["gate"]: g for g in outreach.check(self.ws, folder)[0]["gates"]}
        for name in ("facts", "figures", "dashes", "address", "private"):
            self.assertFalse(gates[name]["ok"], name)

    def test_check_holds_channel_lengths(self):
        long_note = DRAFT.replace("I'd value fifteen minutes", "I'd value fifteen minutes " + "really " * 30)
        folder = self._folder(long_note)
        gates = {g["gate"]: g for g in outreach.check(self.ws, folder)[0]["gates"]}
        self.assertFalse(gates["note-length"]["ok"])
        self.assertTrue(gates["email-length"]["ok"])

    def _gates(self, folder, slug="pat"):
        return {g["gate"]: g for g in outreach.check(self.ws, folder, [slug])[0]["gates"]}

    def test_render_ranks_siblings_after_leaders_and_before_peers(self):
        folder = self._folder(relevance="executive", seniority=None)
        peo = folder / "outreach" / "people"
        (peo / "sid.json").write_text(json.dumps(person(slug="sid", name="Sid Sibling", relevance="sibling", seniority=None,
                                                        degree="1st", relevance_source="posting: Member of Technical Staff")))
        (peo / "pete.json").write_text(json.dumps(person(slug="pete", name="Pete Peer", relevance="peer", seniority=None,
                                                         degree="1st")))
        outreach.render(self.ws, folder)
        md = (folder / "outreach" / "targets.md").read_text()
        table = md.split("## Why each estimate")[0]
        self.assertLess(table.index("Pat Doe"), table.index("Sid Sibling"))
        self.assertLess(table.index("Sid Sibling"), table.index("Pete Peer"))
        self.assertIn("| sibling |", table)

    def test_an_unsourced_hiring_manager_ranks_ahead_of_function_leaders(self):
        folder = self._folder(degree="1st")
        hm = person(slug="hm", name="Hana M", relevance="hiring_manager", degree="3rd", shared=[], mutual_count=0)
        (folder / "outreach" / "people" / "hm.json").write_text(json.dumps(hm))
        outreach.render(self.ws, folder)
        md = (folder / "outreach" / "targets.md").read_text()
        rows = {r["slug"]: r for r in json.loads((folder / "outreach" / "targets.json").read_text())["people"]}
        self.assertGreater(rows["pat"]["estimate"], rows["hm"]["estimate"])
        self.assertLess(md.index("[Hana M]"), md.index("[Pat Doe]"))
        self.assertIn("likely hiring manager (unsourced)", md)
        self.assertEqual(rows["hm"]["relevance"], "function_leader")
        self.assertEqual(rows["hm"]["estimate"], outreach.score({**hm, "relevance": "function_leader"},
                                                                outreach._roles(self.ws))["estimate"])

    def test_paths_list_every_named_mutual_when_nothing_else_connects(self):
        folder = self._folder(shared=[], mutual_names=["LinkedIn Member", "Rory Jett"])
        cand = folder / "outreach" / "candidates"
        cand.mkdir()
        for slug, rec in (("mo", {"name": "Mo Park", "title": "Engineering Leader | Platform",
                                    "mutual_names": ["Sid Jansen", "LinkedIn Member"]}),
                          ("jay", {"name": "Jay Usher", "title": "Global Co-Head, Digital Assets", "relevance": "executive",
                                     "mutual_names": ["Tad Bixby"]}),
                          ("ivy", {"name": "Ivy Chen", "title": "Software Engineer", "mutual_names": ["Una Ure"]})):
            (cand / f"{slug}.json").write_text(json.dumps(rec))
        outreach.render(self.ws, folder)
        paths = (folder / "outreach" / "targets.md").read_text().split("## Paths to ask about")[1]
        self.assertNotIn("LinkedIn Member", paths)
        self.assertIn("- Sid Jansen: on the card of Mo Park (Engineering Leader | Platform).", paths)
        self.assertIn("Una Ure", paths)  # one card, not a target, and still listed
        self.assertLess(paths.index("Tad Bixby"), paths.index("Una Ure"))  # leader cards first
        self.assertLess(paths.index("Rory Jett"), paths.index("Una Ure"))

    def test_an_opener_read_from_a_title_is_never_the_reason_or_quoted(self):
        talk = {"text": "your Soylent Signals episode on banks coming onchain", "source": "https://x.com/podcasts",
                "specific": True, "read": "title", "date": f"{date.today():%Y-%m}"}
        folder = self._folder(opener=talk, channel="inmail", email=None)
        d = folder / "outreach" / "drafts" / "pat.md"
        body = "---\nperson: pat\nname: Pat Doe\nchannel: inmail\nfacts: [acme-winrate]\n{extra}---\n## InMail\n{text}\n"
        d.write_text(body.format(extra="", text="Your Soylent Signals conversation on banks coming onchain is why I'm writing."))
        g = self._gates(folder)
        self.assertFalse(g["opener-read"]["ok"])
        self.assertFalse(g["owner-reads"]["ok"])
        d.write_text(body.format(extra="owner_reads: https://x.com/podcasts/1\n",
                                 text="Banks coming onchain is the reason I’m writing."))
        self.assertFalse(self._gates(folder)["opener-read"]["ok"])
        d.write_text(body.format(extra="", text="You said banks would come onchain within the year."))
        self.assertFalse(self._gates(folder)["opener-read"]["ok"])
        d.write_text(body.format(extra="owner_reads: https://x.com/podcasts/1\n",
                                 text="You've been talking about banks coming onchain."))
        g = self._gates(folder)
        self.assertTrue(g["opener-read"]["ok"])
        self.assertTrue(g["owner-reads"]["ok"])
        d.write_text(body.format(extra="opener: true\nowner_reads: https://x.com/podcasts/1\n",
                                 text="You've been talking about banks coming onchain."))
        outreach.render(self.ws, folder)
        row = [x for x in (folder / "outreach" / "targets.md").read_text().splitlines() if x.startswith("| 1 |")][0]
        self.assertIn("listen before sending", row)
        # Read on the page, the opener is the reader's own and neither gate applies.
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(opener={**talk, "read": "page"},
                                                                                   channel="inmail", email=None)))
        self.assertNotIn("opener-read", self._gates(folder))

    def test_drafts_opening_alike_fail_and_every_shared_sentence_is_listed(self):
        folder = self._folder()
        (folder / "posting.md").write_text("# VP Field CTO\n")
        peo, drafts = folder / "outreach" / "people", folder / "outreach" / "drafts"
        (peo / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe", channel="inmail")))
        pat = ("---\nperson: pat\nname: Pat Doe\nchannel: inmail\nfacts: [acme-winrate]\n---\n## InMail\n"
               "Pat, I've applied for the VP Field CTO role this week and wanted you to hear it from me.\n\n"
               "## Connection note\nPat, I've applied for the VP Field CTO role; we overlapped at Acme.\n")
        sam = ("---\nperson: sam\nname: Sam Roe\nchannel: inmail\nfacts: [acme-cycle]\n---\n## InMail\n"
               "Hi Sam,\n\nI've applied for the VP Field CTO role, and your platform team is the reason.\n")
        (drafts / "pat.md").write_text(pat)
        (drafts / "sam.md").write_text(sam)
        gate = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}
        self.assertFalse(gate["same-opening"]["ok"])
        for x in ("pat (inmail)", "pat (connection note)", "sam (inmail)", "3 sections"):
            self.assertIn(x, gate["same-opening"]["detail"])
        (drafts / "sam.md").write_text(sam.replace("I've applied for", "Last week I applied for"))
        gate = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}
        self.assertTrue(gate["same-opening"]["ok"], gate["same-opening"]["detail"])
        # The owner's dated clause is the same in every draft by rule; only what follows it counts.
        clause = "I recently applied for the VP Field CTO role (on November 5), and I "
        (drafts / "pat.md").write_text(pat.replace("I've applied for the VP Field CTO role this week and", clause + "wanted you to know;")
                                          .replace("I've applied for the VP Field CTO role;", clause + "think"))
        (drafts / "sam.md").write_text(sam.replace("I've applied for the VP Field CTO role, and", clause + "hear"))
        res = outreach.check(self.ws, folder)
        gate = {g["gate"]: g for g in res[-1]["gates"]}
        self.assertTrue(gate["same-opening"]["ok"], gate["same-opening"]["detail"])
        self.assertTrue({g["gate"]: g for g in res[0]["gates"]}["opening"]["ok"])
        (drafts / "sam.md").write_text(sam.replace("I've applied for the VP Field CTO role, and", clause.replace("5", "3") + "hear"))
        bad = {g["gate"]: g for g in outreach.check(self.ws, folder, ["sam"])[0]["gates"]}["opening"]
        self.assertFalse(bad["ok"])
        self.assertIn("dated November 3, applied November 5", bad["detail"])
        # Four sentences shared, each listed once, with the count.
        s = ["the platform team carries every migration through the quarter without a pause",
             "we rebuilt the data layer twice before it held under real load",
             "every evaluation we won came down to latency measured at the edge",
             "most of the work is saying no to the wrong accounts early on"]
        a = "## InMail\n" + " Alpha one two. ".join(x.capitalize() + "." for x in s) + "\n"
        b = "## InMail\n" + " Zulu nine eight. ".join(x.capitalize() + "." for x in s) + "\n"
        (drafts / "pat.md").write_text("---\nperson: pat\nname: Pat Doe\nfacts: [acme-winrate]\n---\n" + a)
        (drafts / "sam.md").write_text("---\nperson: sam\nname: Sam Roe\nfacts: [acme-cycle]\n---\n" + b)
        detail = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}["same-sentence"]["detail"]
        self.assertTrue(detail.startswith("4 shared"), detail)
        for x in s:
            self.assertIn(x, detail)

    def test_a_veteran_of_startups_passes_and_a_status_fails(self):
        folder = self._folder(draft=DRAFT.replace("I also caught", "As a veteran of three startups, I also caught"))
        self.assertTrue(self._gates(folder)["private"]["ok"])
        (folder / "outreach" / "drafts" / "pat.md").write_text(DRAFT.replace("I also caught", "As a military veteran, I also caught"))
        self.assertFalse(self._gates(folder)["private"]["ok"])

    def test_brokers_are_caught_as_bare_domains_and_named_sources(self):
        folder = self._folder(verify={"verdict": "pass", "notes": "theorg.com/org/globex/org-chart/pat lists an older title"})
        self.assertFalse(self._gates(folder)["brokers"]["ok"])
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(
            interests=[{"what": "x", "source": "theorg"}])))
        self.assertIn("theorg", self._gates(folder)["brokers"]["detail"])
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(
            verify={"verdict": "pass", "notes": "theorg and RocketReach were not opened"})))
        self.assertTrue(self._gates(folder)["brokers"]["ok"])

    def test_an_undated_interest_may_not_carry_the_day_it_was_read(self):
        about = {"what": "About line: platforms that hold", "source": "https://www.linkedin.com/in/pat/", "kind": "about"}
        folder = self._folder(interests=[{**about, "date": f"{date.today():%Y-%m}"}])
        self.assertFalse(self._gates(folder)["interest-dates"]["ok"])
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(interests=[about])))
        self.assertTrue(self._gates(folder)["interest-dates"]["ok"])
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(
            interests=[{**about, "kind": "talk", "date": f"{date.today():%Y-%m}"}])))
        self.assertTrue(self._gates(folder)["interest-dates"]["ok"])
        # An older record's free-text kind that says it is undated.
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(
            interests=[{**about, "kind": f"linkedin About, read {date.today()}; undated", "date": f"{date.today():%Y-%m}"}])))
        self.assertFalse(self._gates(folder)["interest-dates"]["ok"])

    def test_merge_strips_the_degree_from_names(self):
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        dump = self.ws / "d.json"
        dump.write_text(json.dumps([
            {"kind": "card", "search": "leaders", "slug": "pt", "name": "Pat Doe • 2nd"},
            {"kind": "card", "search": "leaders", "slug": "rm", "name": "Rhea Maddox, PMP • 3rd+", "degree": "3rd+"},
            {"kind": "card", "search": "leaders", "slug": "rk", "name": "Rafi K. · 1st", "mutual_names": ["LinkedIn Member", "A B"]}]))
        outreach.merge(self.ws, folder, [str(dump)])
        cards = {p["slug"]: p["card"] for p in json.loads((folder / "outreach" / "linkedin.json").read_text())["people"]}
        self.assertEqual(cards["pt"], {"name": "Pat Doe", "degree": "2nd"})
        self.assertEqual(cards["rm"]["name"], "Rhea Maddox, PMP")
        self.assertEqual(cards["rk"]["name"], "Rafi K.")

    def test_candidates_read_experience_against_related_and_render_asks_for_dates(self):
        (self.ws / "state").mkdir()
        (self.ws / "state" / "outreach.yaml").write_text(yaml.safe_dump({"related": [{"name": "Cyberdyne", "kind": "customer",
                                                                                      "role": "acme"}]}))
        folder = self._folder()
        people = [{"slug": "patt", "url": "https://www.linkedin.com/in/patt/", "searches": ["leaders-sre"],
                   "card": {"name": "Patrick T", "degree": "2nd", "headline": "VP, SRE at Globex",
                            "mutual": "LinkedIn Member, Sid Jansen & 2 other mutual connections"},
                   "profile": {"name": "Patrick T"}, "education": [],
                   "experience": ["VP, SRE", "Globex · Full-time", "Jul 2024 - Present · 2 yrs 5 mos",
                                  "Openshift Consultant", "Cyberdyne · Full-time", "Aug 2017 - May 2019 · 1 yr 10 mos",
                                  "Engineer", "Acme Data · Full-time", "Jan 2020 - Jun 2022 · 2 yrs 6 mos"]}]
        (folder / "outreach" / "linkedin.json").write_text(json.dumps({"date": "2026-11-10", "people": people}))
        (folder / "outreach" / "candidates").mkdir()
        (folder / "outreach" / "candidates" / "patt.json").write_text(json.dumps({"slug": "patt", "name": "Patrick T • 2nd",
                                                                                 "degree": "2nd", "linkedin": "u", "mutual_count": 4,
                                                                                 "mutual_names": ["LinkedIn Member", "Sid Jansen"]}))
        row = outreach.candidates(self.ws, folder)[0]
        self.assertEqual(row["name"], "Patrick T")  # a record an older script wrote is cleaned on the rerun
        self.assertEqual(row["shared"], ["Cyberdyne", "Acme Data"])
        self.assertIn("overlapped at Acme Data", row["base_why"])
        rec = json.loads((folder / "outreach" / "candidates" / "patt.json").read_text())
        self.assertEqual(rec["mutual_names"], ["Sid Jansen"])
        self.assertEqual(rec["mutual_count"], 4)
        red = next(s for s in rec["shared"] if s["what"] == "Cyberdyne")
        self.assertEqual((red["kind"], red["their_start"], red["their_end"]), ("customer", "2017-08", "2019-05"))
        outreach.candidates(self.ws, folder)  # a rerun adds nothing twice
        self.assertEqual(len(json.loads((folder / "outreach" / "candidates" / "patt.json").read_text())["shared"]), 2)
        outreach.render(self.ws, folder)
        owner = (folder / "outreach" / "targets.md").read_text().split("## For the owner")[1]
        self.assertIn("When did their work with Cyberdyne begin and end?", owner)

    def test_render_asks_for_the_linkedin_tier_and_marks_inmail_past_the_credits(self):
        folder = self._folder(channel="inmail", email=None)
        outreach.render(self.ws, folder)
        self.assertIn("InMail credits", (folder / "outreach" / "targets.md").read_text().split("## For the owner")[1])
        peo = folder / "outreach" / "people"
        (peo / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe", channel="inmail", email=None,
                                                        relevance="peer", seniority=None)))
        (peo / "fd.json").write_text(json.dumps(person(slug="fd", name="Fay Dee", channel="inmail", email=None, degree="1st")))
        other = self.ws / "applications" / "2026-11-01 Globex - Field CTO" / "outreach" / "people"
        other.mkdir(parents=True)
        (other / "zed.json").write_text(json.dumps(person(slug="zed", name="Zed Z", channel="inmail", estimate=9)))
        closed = self.ws / "applications" / "2026-11-02 Hooli - CTO" / "outreach" / "people"
        closed.mkdir(parents=True)
        (closed / "hal.json").write_text(json.dumps(person(slug="hal", name="Hal H", channel="inmail", estimate=60)))
        (self.ws / "state").mkdir()
        (self.ws / "state" / "outreach.yaml").write_text(yaml.safe_dump({"linkedin": {"tier": "premium_career",
                                                                                      "inmail_credits_month": 2}}))
        outreach.render(self.ws, folder)
        md = (folder / "outreach" / "targets.md").read_text()
        rows = {x.split(" | ")[1]: x for x in md.splitlines() if x.startswith("| ") and "%" in x}
        self.assertNotIn("needs credits", next(v for k, v in rows.items() if "Pat Doe" in k))
        self.assertNotIn("needs credits", next(v for k, v in rows.items() if "Fay Dee" in k))  # first-degree
        self.assertIn("needs credits; a connection note", next(v for k, v in rows.items() if "Sam Roe" in k))
        self.assertIn("3 InMail targets across 2 open applications wait on 2 credits", md)
        self.assertNotIn("Which LinkedIn account", md)
        flags = {r["slug"]: r["needs_credits"] for r in json.loads((folder / "outreach" / "targets.json").read_text())["people"]}
        self.assertEqual(flags, {"pat": None, "sam": True, "fd": None})
        (self.ws / "state" / "outreach.yaml").write_text(yaml.safe_dump({"linkedin": {"tier": "free"}}))
        outreach.render(self.ws, folder)
        self.assertIn("needs credits", next(x for x in (folder / "outreach" / "targets.md").read_text().splitlines()
                                            if "Pat Doe" in x and x.startswith("| ")))

    def test_emails_reads_the_org_profile_and_marks_an_unconfirmed_org(self):
        from unittest import mock

        def fake(blog):
            def urlopen(req, timeout=None):
                url = req.full_url
                body = ({"name": "Soylent Labs", "blog": blog, "is_verified": False, "public_repos": 1}
                        if url.endswith("/orgs/soylentlabs") else
                        [{"name": "oauth2-facebook", "fork": True, "pushed_at": "2020-07-20T12:00:00Z"}])
                resp = mock.MagicMock()
                resp.__enter__.return_value.read.return_value = json.dumps(body).encode()
                return resp
            return urlopen
        with mock.patch("urllib.request.urlopen", side_effect=fake("")):
            r = outreach.emails(self.ws, "soylent.com", "soylentlabs")
        self.assertEqual(r["org_status"], "org unconfirmed")
        self.assertEqual((r["org"]["public_repos"], r["org"]["last_push"]), (1, "2020-07-20T12:00:00Z"))
        self.assertIn("org unconfirmed", r["note"])
        with mock.patch("urllib.request.urlopen", side_effect=fake("https://www.soylent.com/")):
            r = outreach.emails(self.ws, "soylent.com", "soylentlabs")
        self.assertEqual((r["org_status"], r["org"]["matches"]), ("confirmed", ["soylent.com"]))
        self.assertNotIn("org", outreach.emails(self.ws, "soylent.com", None))

    def test_budget_lists_map_leads_no_search_reached_and_relate_warns(self):
        folder = self._folder(relevance_source="posting: reports to the VP Field Engineering")
        (folder / "outreach" / "map.md").write_text(
            "# Map\n\nrecruiter: Bea Lark (Wellfound mirror, title unconfirmed)\n"
            "name: Zed Gantry, Global Head of Distribution\n- Rod Corwin, CTO: hand Relate `name:Rod Corwin`.\n"
            "name: <who>\n")
        (folder / "outreach" / "linkedin.json").write_text(json.dumps({"date": "2026-11-10",
            "searches": [{"search": "name:Zed Gantry", "cards": 0}],
            "people": [{"slug": "rc", "searches": ["leaders-cto"], "card": {"name": "Rod Corwin • 2nd"}}]}))
        leads = outreach.budget(folder)["leads"]
        self.assertEqual([(x["kind"], x["who"]) for x in leads], [("recruiter", "Bea Lark")])
        rec = outreach.set_relate(folder, "ok", None, "1,0,0")
        self.assertEqual(rec["status"], "ok")
        self.assertIn("Bea Lark", rec["warnings"][0])
        (folder / "outreach" / "map.md").write_text("# Map\n\nrecruiter: none named\n")
        self.assertIsNone(outreach.set_relate(folder, "ok", None, "0,0,0")["warnings"])

    def test_a_dropped_person_is_left_out_and_outcomes_calibrate(self):
        folder = self._folder()
        outreach.render(self.ws, folder)
        outreach.outcome(folder, "pat", "sent", "2026-11-10", None)
        outreach.outcome(folder, "pat", "replied", "2026-11-12", None)
        cal = outreach.calibrate(self.ws)
        self.assertEqual(cal[0]["sent"], 1)
        self.assertEqual(cal[0]["observed"], 100)
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(verify={"verdict": "drop"})))
        self.assertEqual(outreach.render(self.ws, folder)["people"], 0)

    TALK = {"text": "your Soylent Signals episode on banks coming onchain", "source": "https://x.com/podcasts",
            "specific": True, "read": "title", "date": f"{date.today():%Y-%m}"}
    INMAIL = "---\nperson: pat\nname: Pat Doe\nchannel: inmail\nfacts: [acme-winrate]\n{extra}---\n## InMail\n{text}\n"

    def test_the_opener_gates_follow_the_draft_and_read_sentence_by_sentence(self):
        folder = self._folder(opener=self.TALK, channel="inmail", email=None)
        d = folder / "outreach" / "drafts" / "pat.md"
        # The draft leaves the opener out: the draft decides, as render does.
        d.write_text(self.INMAIL.format(extra="opener: false\n", text="I applied for the VP Solutions role last week."))
        g = self._gates(folder)
        self.assertNotIn("opener-read", g)
        self.assertNotIn("owner-reads", g)
        reads = "opener: true\nowner_reads: https://x.com/podcasts/1\n"
        for text in ("I applied for the VP Solutions role, which is why I'm writing. You've been talking about banks coming onchain.",
                     "Our Acme Data overlap is why I'm writing. You've been talking about banks coming onchain."):
            d.write_text(self.INMAIL.format(extra=reads, text=text))
            self.assertTrue(self._gates(folder)["opener-read"]["ok"], text)
        for text in ("I'm reaching out because of your Soylent Signals episode on banks coming onchain.",
                     "Your Soylent Signals episode is what made me write.",
                     "Your episode on banks coming onchain is why I wanted to get in touch.",
                     "I'm writing because your episode on banks coming onchain stuck with me."):
            d.write_text(self.INMAIL.format(extra=reads, text=text))
            self.assertFalse(self._gates(folder)["opener-read"]["ok"], text)

    def test_a_record_merged_since_the_field_says_how_far_its_opener_was_read(self):
        page = {**self.TALK, "read": None}
        folder = self._folder(opener=page, draft=DRAFT.replace("facts: [acme-winrate]", "facts: [acme-winrate]\nopener: true"))
        lj = folder / "outreach" / "linkedin.json"
        lj.write_text(json.dumps({"date": outreach.READ_SINCE, "people": []}))
        self.assertFalse(self._gates(folder)["opener-recorded"]["ok"])
        outreach.render(self.ws, folder)
        f = {x["factor"]: x for x in json.loads((folder / "outreach" / "targets.json").read_text())["people"][0]["factors"]}
        self.assertEqual(f["opener"]["x"], 1.0)
        self.assertIn("no opener.read", f["opener"]["why"])
        lj.write_text(json.dumps({"date": "2026-11-01", "people": []}))  # before the field: counted as page
        self.assertNotIn("opener-recorded", self._gates(folder))
        outreach.render(self.ws, folder)
        f = {x["factor"]: x for x in json.loads((folder / "outreach" / "targets.json").read_text())["people"][0]["factors"]}
        self.assertEqual(f["opener"]["x"], 1.2)

    def test_a_page_opener_needs_its_quote_and_a_summary_note_fails(self):
        op = {"text": "your enablement work at NEAR", "source": "https://x/berlin", "specific": True, "read": "page",
              "date": f"{date.today():%Y-%m}"}
        folder = self._folder(opener=op, verify={"verdict": "pass"})
        self.assertFalse(self._gates(folder)["opener-quote"]["ok"])
        quoted = {"verdict": "pass", "quotes": {"opener": "Pat led enablement at NEAR."}}
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(opener=op, verify=quoted)))
        g = self._gates(folder)
        self.assertTrue(g["opener-quote"]["ok"])
        self.assertNotIn("opener-summary", g)
        noted = {**quoted, "notes": "The enablement claim reached me only through a search summary; lightly verified."}
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(opener=op, verify=noted)))
        self.assertFalse(self._gates(folder)["opener-summary"]["ok"])

    def test_private_reads_the_notes_and_the_title_and_passes_a_career_veteran(self):
        folder = self._folder(draft=DRAFT.replace("I also caught", "As a 20-year infrastructure veteran, I also caught"))
        self.assertTrue(self._gates(folder)["private"]["ok"])
        (folder / "outreach" / "people" / "pat.md").write_text("# Pat Doe\n\nHeadline says military veteran.\n")
        self.assertFalse(self._gates(folder)["private"]["ok"])
        (folder / "outreach" / "people" / "pat.md").unlink()
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(title="VP Field Engineering | USMC")))
        self.assertFalse(self._gates(folder)["private"]["ok"])

    def test_brokers_without_a_path_and_a_site_left_unopened(self):
        folder = self._folder()
        rec = folder / "outreach" / "people" / "pat.json"
        for note in ("title confirmed on theorg.com", "per zoominfo.com, Director", "RocketReach.co shows pat@globex.example.com"):
            rec.write_text(json.dumps(person(verify={"verdict": "pass", "notes": note})))
            self.assertFalse(self._gates(folder)["brokers"]["ok"], note)
        for note in ("did not open theorg.com/org/globex", "theorg.com was never opened", "zoominfo.com: not consulted"):
            rec.write_text(json.dumps(person(verify={"verdict": "pass", "notes": note})))
            self.assertTrue(self._gates(folder)["brokers"]["ok"], note)

    def test_any_date_on_an_undated_interest_fails(self):
        folder = self._folder(interests=[{"what": "platforms that hold", "kind": "LinkedIn headline", "source": "https://l/in/pat/",
                                          "date": "2025-03"}])
        self.assertFalse(self._gates(folder)["interest-dates"]["ok"])
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(
            interests=[{"what": "About line: platforms that hold", "source": "https://l/in/pat/", "date": "2025-03"}])))
        self.assertFalse(self._gates(folder)["interest-dates"]["ok"])

    def test_a_book_clause_holds_to_its_thesis(self):
        bank = yaml.safe_load((self.ws / "facts" / "facts.yaml").read_text())
        bank["publications"] = [{"title": "The Patient Widget: From Widget Gravity to Widget Velocity", "kind": "book",
                                 "thesis": "Widget velocity in general, with AI workloads as one major theme."}]
        bank.setdefault("positioning", {})["finance_book"] = "The book argues finance's oldest problems yield to first principles."
        (self.ws / "facts" / "facts.yaml").write_text(yaml.safe_dump(bank))
        line = "My book, The Patient Widget, argues that finance's oldest problems yield to first principles."
        folder = self._folder(draft=DRAFT.replace("I also caught", line + " I also caught"))
        self.assertFalse(self._gates(folder)["book"]["ok"])
        d = folder / "outreach" / "drafts" / "pat.md"
        d.write_text(DRAFT.replace("I also caught", "My book, The Patient Widget, is about widget velocity. I also caught"))
        self.assertNotIn("book", self._gates(folder))
        d.write_text(DRAFT.replace("I also caught", line + " I also caught").replace("facts: [acme-winrate]",
                                                                                    "facts: [acme-winrate]\npositioning: [finance_book]"))
        self.assertNotIn("book", self._gates(folder))

    def test_drafts_open_alike_by_readers_not_sections_and_share_no_ask(self):
        folder = self._folder()
        peo, drafts = folder / "outreach" / "people", folder / "outreach" / "drafts"
        (peo / "sam.json").write_text(json.dumps(person(slug="sam", name="Samuel Roe", channel="inmail")))
        pat = ("---\nperson: pat\nname: Pat Doe\nchannel: inmail\nfacts: [acme-winrate]\n---\n## InMail\n"
               "Hi Pat\n\nWe overlapped at Acme Data, and I applied here this week. Could you spare fifteen minutes?\n\n"
               "## Connection note\nPat, we overlapped at Acme Data, and I applied here this week.\n")
        (drafts / "pat.md").write_text(pat)
        (drafts / "sam.md").write_text("---\nperson: sam\nname: Samuel Roe\nchannel: inmail\nfacts: [acme-cycle]\n---\n## InMail\n"
                                       "Sam, my platform years run through the same problems yours do. Would you send a line?\n")
        gate = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}
        self.assertTrue(gate["same-opening"]["ok"], gate["same-opening"]["detail"])  # one reader, two of their own sections
        self.assertTrue(gate["same-ask"]["ok"], gate["same-ask"]["detail"])
        # Two readers, a nickname vocative and a greeting with no comma: the same opening.
        (drafts / "sam.md").write_text("---\nperson: sam\nname: Samuel Roe\nchannel: inmail\nfacts: [acme-cycle]\n---\n## InMail\n"
                                       "Sam, we overlapped at Acme Data, and I applied here this week. Would you have fifteen "
                                       "minutes this month?\n")
        gate = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}
        self.assertFalse(gate["same-opening"]["ok"])
        self.assertIn("3 sections", gate["same-opening"]["detail"])
        # A plain fifteen minutes is the recipe's ask and may repeat.
        self.assertTrue(gate["same-ask"]["ok"], gate["same-ask"]["detail"])
        # Three readers offered the same two ways out read as a mail merge.
        ask = "Would you have fifteen minutes, or a written line, on what you need?"
        (peo / "lee.json").write_text(json.dumps(person(slug="lee", name="Lee Poe", channel="inmail")))
        for slug, name in (("pat", "Pat Doe"), ("sam", "Samuel Roe"), ("lee", "Lee Poe")):
            (drafts / f"{slug}.md").write_text(f"---\nperson: {slug}\nname: {name}\nchannel: inmail\nfacts: [acme-cycle]\n---\n"
                                               f"## InMail\nHi {name.split()[0]},\n\nA line of my own for {slug}. {ask}\n")
        gate = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}
        self.assertFalse(gate["same-ask"]["ok"])
        self.assertIn("fifteen minutes or written", gate["same-ask"]["detail"])

    def test_relate_refuses_an_unsourced_function_leader_without_a_head_title(self):
        folder = self._folder(title="VP, Architect & Member of Tech Staff")
        with self.assertRaises(SystemExit) as e:
            outreach.set_relate(folder, "ok", None, "0,0,0")
        self.assertIn("sibling", str(e.exception))
        for kw in ({"title": "Head of Edge Engineering"}, {"relevance_source": "posting: reports to the VP, Architect"},
                   {"relevance": "sibling", "relevance_source": "posting: Member of Technical Staff"}):
            (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(**{"title": "VP, Architect", **kw})))
            self.assertEqual(outreach.set_relate(folder, "ok", None, "0,0,0")["status"], "ok", kw)
        self.assertEqual(outreach.set_relate(folder, "ok", None, "0,0,0", approved="2026-11-10")["status"], "ok")

    def test_relate_holds_the_first_degree_search_to_the_company_page(self):
        (self.ws / "state").mkdir()
        (self.ws / "state" / "outreach.yaml").write_text(yaml.safe_dump({"linkedin_ids": {"companies": {"Globex": 4242}}}))
        folder = self._folder(relevance_source="posting: reports to the VP Field Engineering")
        dump = self.ws / "d.json"
        page = {"kind": "company", "slug": "company:globex", "url": "https://www.linkedin.com/company/globex/#company-page",
                "id": "4242", "name": "Globex", "connections": "Lindsay & 2 other connections work here",
                "connection_names": ["Lindsay"], "connection_count": 3, "connection_ids": "4242"}
        dump.write_text(json.dumps([page, {"kind": "search", "search": "first-degree", "slug": "search:first-degree", "cards": 0,
                                           "empty": True, "filters": {"currentCompany": "[\"4242\"]", "network": "[\"F\"]"}}]))
        outreach.merge(self.ws, folder, [str(dump)])
        held = json.loads((folder / "outreach" / "linkedin.json").read_text())
        self.assertEqual(held["companies"]["4242"]["connection_count"], 3)
        with self.assertRaises(SystemExit) as e:
            outreach.set_relate(folder, "ok", None, "1,0,0")
        self.assertIn("Lindsay", str(e.exception))
        (folder / "outreach" / "discovery.md").write_text(
            "# Discovery\n\n## Paths\n\n- possible tie: Lindsay (company page, \"connections work here\"; first-degree search empty)\n")
        self.assertEqual(outreach.set_relate(folder, "ok", None, "1,0,0")["status"], "ok")
        # The connections link searched another id: a namesake's page.
        dump.write_text(json.dumps([{**page, "connection_ids": "9999"}]))
        outreach.merge(self.ws, folder, [str(dump)])
        self.assertTrue(any("namesake" in w for w in outreach.set_relate(folder, "ok", None, "1,0,0")["warnings"]))
        # No record of the company's own page while first-degree ran: a warning.
        held = json.loads((folder / "outreach" / "linkedin.json").read_text())
        (folder / "outreach" / "linkedin.json").write_text(json.dumps({k: v for k, v in held.items() if k != "companies"}))
        self.assertTrue(any("no company record" in w for w in outreach.set_relate(folder, "ok", None, "1,0,0")["warnings"]))

    def test_relate_warns_when_leaders_variants_ran_before_the_named_leads(self):
        folder = self._folder(relevance_source="posting: reports to the VP Field Engineering")
        (folder / "outreach" / "map.md").write_text("# Map\n\nname: Zed Gantry, Head of Distribution\n")
        (folder / "outreach" / "linkedin.json").write_text(json.dumps({"date": "2026-11-10", "searches": [
            {"search": x, "cards": 3} for x in ("leaders-dn", "leaders-chain", "leaders-sre")], "people": []}))
        warn = outreach.set_relate(folder, "ok", None, "3,0,0")["warnings"]
        self.assertTrue(any("3 leaders searches" in w and "Zed Gantry" in w for w in warn), warn)

    def _credits(self, n):
        (self.ws / "state").mkdir(exist_ok=True)
        (self.ws / "state" / "outreach.yaml").write_text(yaml.safe_dump({"linkedin": {"tier": "premium_career",
                                                                                      "inmail_credits_month": n}}))

    def test_inmail_credits_tie_by_folder_and_this_months_sends_spend_first(self):
        self._credits(1)
        a = self._folder(channel="inmail", email=None)
        b = self.ws / "applications" / "2026-11-01 Globex - Field CTO" / "outreach" / "people"
        b.mkdir(parents=True)
        (b / "zed.json").write_text(json.dumps(person(slug="zed", name="Zed Z", channel="inmail", email=None)))
        for f in (a, b.parent.parent) * 2:  # the second round reads the estimates the first wrote: a tie
            outreach.render(self.ws, f)
        flags = [json.loads((f / "outreach" / "targets.json").read_text())["people"][0]["needs_credits"] for f in (a, b.parent.parent)]
        self.assertEqual(sorted(map(bool, flags)), [False, True])  # one credit, one InMail planned
        # Two InMails sent this month elsewhere spend both credits; both targets here wait.
        self._credits(2)
        (b / "zed.json").unlink()
        (self.ws / "applications" / "2026-11-02 Hooli - CTO" / "outreach").mkdir(parents=True)
        (self.ws / "applications" / "2026-11-02 Hooli - CTO" / "outreach" / "outcomes.json").write_text(json.dumps(
            [{"slug": x, "what": "sent", "channel": "inmail", "date": date.today().isoformat()} for x in ("h1", "h2")]))
        (a / "outreach" / "people" / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe", channel="inmail",
                                                                              email=None)))
        outreach.render(self.ws, a)
        rows = json.loads((a / "outreach" / "targets.json").read_text())["people"]
        self.assertEqual({r["slug"]: r["needs_credits"] for r in rows}, {"pat": True, "sam": True})
        md = (a / "outreach" / "targets.md").read_text()
        self.assertIn("2 of them spent this month already", md)
        # A picked folder sends one message: the pick alone waits on a credit, and says which month's.
        outreach.pick(self.ws, a, "pat")
        rows = json.loads((a / "outreach" / "targets.json").read_text())["people"]
        self.assertEqual({r["slug"]: r["needs_credits"] for r in rows}, {"pat": True, "sam": None})
        write_to = (a / "outreach" / "targets.md").read_text().split("## Write to")[1].split("\n## ")[0]
        self.assertIn("InMail on month 2's credits", write_to)

    def test_paths_put_cards_near_the_owner_next_and_a_sibling_is_no_leader(self):
        folder = self._folder(shared=[], name="Pat Doe • 2nd", mutual_names=[])
        cand = folder / "outreach" / "candidates"
        cand.mkdir()
        for slug, rec in (("far", {"name": "Fay Far", "title": "Engineer", "location": "Austin, Texas",
                                   "mutual_names": ["Al Far", "Bo Both"]}),
                          ("near", {"name": "Nia Near", "title": "Engineer", "location": "Chatham, Illinois",
                                    "mutual_names": ["Cy Near"]}),
                          ("sib", {"name": "Sid Sib", "title": "VP, Member of Technical Staff", "relevance": "sibling",
                                   "mutual_names": ["Di Sib"]}),
                          ("lead", {"name": "Lee Lead", "title": "Head of Platform", "mutual_names": ["Ed Lead"]})):
            (cand / f"{slug}.json").write_text(json.dumps(rec))
        outreach.render(self.ws, folder)
        md = (folder / "outreach" / "targets.md").read_text()
        paths = md.split("## Paths to ask about")[1].split("## Candidates not chosen")[0]
        self.assertLess(paths.index("Ed Lead"), paths.index("Cy Near"))   # a leader's card first
        self.assertLess(paths.index("Cy Near"), paths.index("Al Far"))    # then a card near Springfield, IL
        self.assertLess(paths.index("Bo Both"), paths.index("Di Sib"))    # a sibling's VP is no leader
        self.assertIn("[Pat Doe](", md)                                    # the row's name without the degree

    def test_render_reads_a_finance_vp_as_director_and_lists_the_candidates_not_chosen(self):
        folder = self._folder(company_size="1K-5K employees")
        outreach.render(self.ws, folder)
        f = {x["factor"] for x in json.loads((folder / "outreach" / "targets.json").read_text())["people"][0]["factors"]}
        self.assertIn("seniority", f)
        (folder / "outreach" / "map.md").write_text("# Map\n\nsector: crypto and digital assets\n")
        (folder / "outreach" / "candidates").mkdir()
        (folder / "outreach" / "candidates" / "jo.json").write_text(json.dumps({"slug": "jo", "name": "Jo Urban", "degree": "2nd",
                                                                              "linkedin": "u", "title": "Global Co-Head",
                                                                              "estimate": 99}))
        outreach.render(self.ws, folder)
        row = json.loads((folder / "outreach" / "targets.json").read_text())["people"][0]
        self.assertNotIn("seniority", {x["factor"] for x in row["factors"]})
        self.assertIn("a VP at a finance firm, read as director", row["notes"])
        unchosen = (folder / "outreach" / "targets.md").read_text().split("## Candidates not chosen")[1]
        self.assertIn("- Jo Urban, Global Co-Head: ", unchosen)
        self.assertIn("(2nd degree, nothing shared).", unchosen)
        self.assertNotIn("99%", unchosen)  # scored now, not the number the record was left with

    def test_emails_from_an_unconfirmed_org_are_weak(self):
        from unittest import mock

        def urlopen(req, timeout=None):
            url = req.full_url
            if url.endswith("/orgs/soylentlabs"):
                body = {"name": "Soylent Labs", "blog": "", "is_verified": True, "public_repos": 1}
            elif "/repos?" in url:
                body = [{"name": "tool", "fork": False, "pushed_at": "2024-01-01T00:00:00Z"}]
            else:
                body = [{"commit": {"author": {"name": f"{f} {l}", "email": f"{f.lower()}.{l.lower()}@soylent.com"}},
                         "html_url": f"https://x/{f}"} for f, l in (("Ann", "Lee"), ("Bo", "Kim"), ("Cy", "Ng"), ("Di", "Orr"),
                                                                    ("Ed", "Poe"), ("Fay", "Roe"))]
            resp = mock.MagicMock()
            resp.__enter__.return_value.read.return_value = json.dumps(body).encode()
            return resp
        with mock.patch("urllib.request.urlopen", side_effect=urlopen):
            r = outreach.emails(self.ws, "soylent.com", "soylentlabs")
        self.assertEqual((r["org_status"], r["majority"], r["status"]), ("org unconfirmed", "first.last", "weak"))
        self.assertIn("names no domain", r["note"])


    def _rows_by_slug(self, folder):
        return {r["slug"]: r for r in json.loads((folder / "outreach" / "targets.json").read_text())["people"]}

    def test_the_ceo_cto_and_founders_are_the_chain_at_200_or_fewer_with_none_published(self):
        rule = "company of 35, no published chain (Relate, leaders rule)"
        folder = self._folder(title="Co-founder", relevance="hiring_manager", relevance_source=rule, seniority="c_suite")
        peo = folder / "outreach" / "people"
        (peo / "ceo.json").write_text(json.dumps(person(slug="ceo", name="Cy E", title="Chief Executive Officer",
                                                        relevance="executive", seniority="c_suite")))
        (peo / "coo.json").write_text(json.dumps(person(slug="coo", name="Oz O", title="Chief Operating Officer",
                                                        relevance="executive", seniority="c_suite")))
        (folder / "outreach" / "map.md").write_text("# Map\n\nsize: 35\n")
        outreach.render(self.ws, folder)
        rows = self._rows_by_slug(folder)
        self.assertEqual(rows["pat"]["relevance"], "hiring_manager")  # Relate's leaders-rule source stands
        self.assertNotIn("likely hiring manager (unsourced)", rows["pat"]["notes"])
        self.assertEqual(rows["ceo"]["relevance"], "hiring_manager")  # render applies the rule where Relate didn't
        self.assertIn("leaders rule: company of 35, no published chain", rows["ceo"]["notes"])
        self.assertEqual(rows["coo"]["relevance"], "executive")  # not the CEO, the CTO or a founder
        self.assertEqual(next(f for f in rows["coo"]["factors"] if f["factor"] == "relevance")["x"], 1.0)
        (folder / "outreach" / "map.md").write_text("# Map\n\nsize: 35\nchain: Head of Platform, then the CTO\n")
        outreach.render(self.ws, folder)
        self.assertEqual(self._rows_by_slug(folder)["ceo"]["relevance"], "executive")
        (folder / "outreach" / "map.md").write_text("# Map\n\nsize: 350\n")
        outreach.render(self.ws, folder)
        ceo = self._rows_by_slug(folder)["ceo"]
        self.assertEqual((ceo["relevance"], next(f for f in ceo["factors"] if f["factor"] == "relevance")["x"]), ("executive", .8))

    def test_candidates_score_a_small_companys_ceo_by_the_leaders_rule_as_render_does(self):
        folder = self._folder(relevance_source="posting: reports to the VP Field Engineering")
        out = folder / "outreach"
        (out / "map.md").write_text("# Map\n\nsize: 35\n")
        (out / "linkedin.json").write_text(json.dumps({"date": "2026-11-10", "people": [
            {"slug": "cy", "url": "https://www.linkedin.com/in/cy/", "searches": ["leaders"],
             "card": {"name": "Cy E", "degree": "3rd+", "headline": "CEO at Globex"}}]}))
        row = outreach.candidates(self.ws, folder)[0]
        ruled = outreach.score({"title": "CEO at Globex", "degree": "3rd", "company_size": "35", "seniority": "c_suite",
                                "relevance": "hiring_manager", "linkedin": "https://www.linkedin.com/in/cy/"}, {})
        self.assertEqual(row["estimate"], ruled["estimate"])  # hiring manager x1.4, not an untagged 1.0
        outreach.render(self.ws, folder)
        self.assertIn(f"- Cy E, CEO at Globex: {row['estimate']}%", (out / "targets.md").read_text())

    def test_the_case_puts_a_vp_before_chiefs_and_the_founders_first_at_200_or_fewer(self):
        folder = self._folder(title="Co-founder", relevance="executive", seniority="c_suite", channel="inmail", email=None)
        (folder / "outreach" / "people" / "ceo.json").write_text(json.dumps(person(
            slug="ceo", name="Cy E", title="Chief Executive Officer", relevance="executive", seniority="c_suite")))
        (folder / "outreach" / "people" / "vp.json").write_text(json.dumps(person(slug="vp", name="Vi P")))
        outreach.render(self.ws, folder)  # 1K-5K people: the function's VP leads the case
        table = (folder / "outreach" / "targets.md").read_text().split("## Why each estimate")[0]
        self.assertLess(table.index("[Vi P]"), table.index("[Cy E]"))
        (folder / "outreach" / "map.md").write_text("# Map\n\nsize: 35\n")
        outreach.render(self.ws, folder)  # 35 people: the founders are the chain
        md = (folder / "outreach" / "targets.md").read_text()
        table = md.split("## Why each estimate")[0]
        self.assertLess(table.index("[Cy E]"), table.index("[Vi P]"))
        self.assertLess(table.index("[Pat Doe]"), table.index("[Vi P]"))
        self.assertNotIn("(week ", md)
        self.assertNotIn(", last", md)

    def test_an_unconfirmed_role_shows_and_ranks_after_the_confirmed_in_its_tier(self):
        folder = self._folder(degree="1st", currency="unconfirmed")  # a higher estimate, and unconfirmed
        (folder / "outreach" / "people" / "sam.json").write_text(json.dumps(person(slug="sam", name="Sam Roe", shared=[])))
        outreach.render(self.ws, folder)
        rows = self._rows_by_slug(folder)
        self.assertGreater(rows["pat"]["estimate"], rows["sam"]["estimate"])
        self.assertEqual(rows["pat"]["currency"], "unconfirmed")
        md = (folder / "outreach" / "targets.md").read_text()
        table = md.split("## Why each estimate")[0]
        self.assertLess(table.index("Sam Roe"), table.index("Pat Doe"))
        self.assertIn("function leader (role unconfirmed)", next(x for x in table.splitlines() if "Pat Doe" in x))
        self.assertIn("role unconfirmed ×0.7", md)

    def test_merge_and_render_take_the_cards_degree_and_check_holds_a_2nd_with_no_mutual(self):
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        recs = [{"kind": "card", "search": "leaders", "slug": "pat", "name": "Pat Doe", "degree": "3rd+"},
                {"kind": "profile", "slug": "pat", "name": "Pat Doe", "degree": "2nd"}]
        dump = self.ws / "dump.json"
        dump.write_text(json.dumps(recs))
        out = outreach.merge(self.ws, folder, [dump])
        self.assertEqual(out["degree_conflicts"], ["pat: card 3rd, profile 2nd; the card's taken"])
        held = json.loads((folder / "outreach" / "linkedin.json").read_text())["people"][0]
        self.assertEqual(held["degree_conflict"], {"card": "3rd", "profile": "2nd", "taken": "card"})
        (folder / "outreach" / "people").mkdir()
        (folder / "outreach" / "drafts").mkdir()
        (folder / "outreach" / "drafts" / "pat.md").write_text(DRAFT)
        rec = folder / "outreach" / "people" / "pat.json"
        rec.write_text(json.dumps(person(degree="2nd", degree_source="profile", mutual_count=0, shared=[])))
        outreach.render(self.ws, folder)
        row = self._rows_by_slug(folder)["pat"]
        self.assertEqual(row["base"], 3)
        self.assertIn("the card says 3rd", row["base_why"])
        gate = self._gates(folder)["degree-unconfirmed"]
        self.assertFalse(gate["ok"])
        self.assertIn("no mutual connection", gate["detail"])
        rec.write_text(json.dumps(person(degree="2nd", mutual_count=2)))
        self.assertTrue(self._gates(folder)["degree-unconfirmed"]["ok"])
        rec.write_text(json.dumps(person(degree="3rd", mutual_count=0)))
        self.assertNotIn("degree-unconfirmed", self._gates(folder))

    def test_the_banks_in_house_terms_warn_to_a_reader_with_no_engineering_title(self):
        text = ("I recently applied for the Field CTO role at Globex (on November 5), and I keep a release gate: no "
                "must-fix binds until a second reviewer reproduces it, and nothing fails on the base.")
        folder = self._folder(draft=self.INMAIL.format(extra="", text=text), title="Chief Executive Officer",
                              channel="inmail")
        res = outreach.check(self.ws, folder, ["pat"])[0]
        gate = {g["gate"]: g for g in res["gates"]}["jargon"]
        # A warning, not a failure: a founder whose own essays use the term reads it.
        self.assertTrue(gate["ok"])
        self.assertTrue(gate.get("warn"))
        self.assertIn("fails on the base, must-fix binds", gate["detail"])
        from contextlib import redirect_stdout
        import io
        buf = io.StringIO()
        with redirect_stdout(buf):
            try:
                outreach.main(["check", str(folder), "pat", "--ws", str(self.ws)])
            except SystemExit:
                pass
        self.assertIn("warning jargon: in-house terms", buf.getvalue())
        for title in ("Senior Software Engineer", "CTO", "Solutions Architect", "Research Scientist",
                      "Member of Technical Staff", "Developer Advocate", "Chief Technical Officer", "VP Eng",
                      "Software Development Manager", "Researcher", "SWE II", "MTS, Inference"):
            (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(title=title, channel="inmail")))
            g = self._gates(folder)["jargon"]
            self.assertFalse(g.get("warn"), title)
            self.assertEqual(g["detail"], "", title)
        for title in ("Engineering Recruiter", "Talent Partner, Engineering", "Technical Sourcer", "Chief of Staff"):
            (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(title=title, channel="inmail")))
            self.assertTrue(self._gates(folder)["jargon"].get("warn"), title)
        # Ordinary English is not the bank's: "binds", "crews", "the base" alone.
        plain = text.replace("no must-fix binds until a second reviewer reproduces it, and nothing fails on the base",
                             "a second model has to reproduce any bug it flags before I act on it. The same constraint "
                             "binds every startup your size, film crews and field crews alike, down to the base layer")
        (folder / "outreach" / "drafts" / "pat.md").write_text(self.INMAIL.format(extra="", text=plain))
        self.assertFalse(self._gates(folder)["jargon"].get("warn"))
        for term in ("agent crews", "nothing binds", "every must-fix"):
            (folder / "outreach" / "drafts" / "pat.md").write_text(self.INMAIL.format(extra="", text=text.replace(
                "no must-fix binds until a second reviewer reproduces it, and nothing fails on the base", term)))
            self.assertTrue(self._gates(folder)["jargon"].get("warn"), term)

    def test_ids_name_each_employer_with_no_id_and_no_unavailable_entry(self):
        (self.ws / "state").mkdir()
        f = self.ws / "state" / "outreach.yaml"
        f.write_text("# owner's note\nlinkedin_ids:\n  companies:\n    Acme Data: 1\n")
        self.assertEqual(outreach.ids_by_kind(self.ws)["missing"], ["Initech"])
        outreach.set_ids(self.ws, ["unavailable:initech"])
        k = outreach.ids_by_kind(self.ws)
        self.assertEqual(k["missing"], [])
        self.assertEqual(k["unavailable"], [{"slug": "initech", "date": date.today().isoformat()}])
        self.assertTrue(f.read_text().startswith("# owner's note\n"))
        outreach.set_ids(self.ws, ["unavailable:initech"])  # once only
        self.assertEqual(len(yaml.safe_load(f.read_text())["unavailable"]), 1)
        f.write_text("unavailable:\n- initech-labs, 2026-11-10\n")  # the slug may carry a suffix, the entry a string
        k = outreach.ids_by_kind(self.ws)
        self.assertEqual(k["missing"], ["Acme Data"])
        self.assertEqual(outreach.context(self.ws)["unavailable"], [{"slug": "initech-labs", "date": "2026-11-10"}])
        from contextlib import redirect_stderr, redirect_stdout
        import io
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            outreach.main(["ids", "--ws", str(self.ws)])
        self.assertIn("no LinkedIn id and no unavailable entry: Acme Data", err.getvalue())

    def test_a_drafts_variant_reaches_targets_and_outcomes_and_variants_compare_at_20(self):
        folder = self._folder(draft=DRAFT.replace("facts: [acme-winrate]", "facts: [acme-winrate]\nvariant: short-ask"))
        outreach.render(self.ws, folder)
        self.assertEqual(self._rows_by_slug(folder)["pat"]["variant"], "short-ask")
        row = next(x for x in (folder / "outreach" / "targets.md").read_text().splitlines() if x.startswith("| 1 |"))
        self.assertIn("variant short-ask", row)
        self.assertEqual(outreach.outcome(folder, "pat", "sent", "2026-11-10", None)["variant"], "short-ask")
        outreach.outcome(folder, "pat", "replied", "2026-11-12", None)
        self.assertEqual(outreach.variants(self.ws), [{"variant": "short-ask", "sent": 1, "replied": 1,
                                                       "note": "too few to compare (1 of 20 sends)"}])
        other = self.ws / "applications" / "2026-11-01 Globex - Field CTO" / "outreach"
        other.mkdir(parents=True)
        (other / "outcomes.json").write_text(json.dumps(
            [{"slug": f"p{i}", "what": "sent", "date": "2026-11-10", "variant": "story"} for i in range(20)]
            + [{"slug": f"p{i}", "what": "replied", "date": "2026-11-12"} for i in range(5)]
            + [{"slug": "q", "what": "sent", "date": "2026-11-10"}]))
        arms = {a["variant"]: a for a in outreach.variants(self.ws)}
        self.assertEqual(arms["story"], {"variant": "story", "sent": 20, "replied": 5, "observed": 25})
        self.assertEqual(arms["(none)"]["note"], "too few to compare (1 of 20 sends)")
        self.assertNotIn("variant", outreach.outcome(other.parent, "q", "no-reply", None, None))
        from contextlib import redirect_stdout
        import io
        buf = io.StringIO()
        with redirect_stdout(buf):
            outreach.main(["variants", "--ws", str(self.ws)])
        self.assertIn("too few to compare", buf.getvalue())

    def test_a_title_copied_off_a_card_leaves_out_military_and_affinity_fragments(self):
        folder = self._folder(title="Vandelay | Army Veteran")
        gate = self._gates(folder)["title"]
        self.assertFalse(gate["ok"])
        self.assertIn('"Army Veteran"', gate["detail"])
        self.assertIn('leave it out ("Vandelay")', gate["detail"])
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(title="VP Field Engineering (she/her)")))
        gate = self._gates(folder)["title"]
        self.assertFalse(gate["ok"])
        self.assertIn('leave it out ("VP Field Engineering")', gate["detail"])
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person()))
        self.assertTrue(self._gates(folder)["title"]["ok"])
        (folder / "outreach" / "linkedin.json").write_text(json.dumps({"date": "2026-11-10", "people": [
            {"slug": "austin", "url": "https://www.linkedin.com/in/austin/", "searches": ["leaders"],
             "card": {"name": "Quinn Y", "degree": "3rd+", "headline": "Vandelay | Army Veteran"}}]}))
        outreach.candidates(self.ws, folder)
        cand = folder / "outreach" / "candidates" / "austin.json"
        self.assertEqual(json.loads(cand.read_text())["title"], "Vandelay")
        company = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}
        self.assertTrue(company["candidate-titles"]["ok"])
        cand.write_text(json.dumps({"slug": "austin", "name": "Quinn Y", "title": "Founder | Women in AI"}))
        company = {g["gate"]: g for g in outreach.check(self.ws, folder)[-1]["gates"]}
        self.assertFalse(company["candidate-titles"]["ok"])
        self.assertIn("candidates/austin.json (Women in AI)", company["candidate-titles"]["detail"])

    # The review of the small-company fixes.
    def test_the_leaders_rule_reads_the_seat_not_a_title_that_mentions_one(self):
        for t in ("CEO", "Co-founder", "Cofounder & CTO", "CEO & Co-founder", "Founder/CEO", "Chief Executive Officer",
                  "Chief Technical Officer at Globex", "Founding CTO", "Co founder | Researcher", "CTO @ Globex",
                  "Chief Executive Officer (previously Chief of Staff)",
                  "Chief Executive Officer (LinkedIn headline only; co-founder per rl-list.com)"):
            self.assertTrue(outreach._holds_seat(t), t)
        for t in ("Chief of Staff to the CEO", "Executive Assistant to the CEO", "Software Engineer at Vandelay | 2x Founder",
                  "Field CTO", "Office of the CTO", "Software Engineer | ex-CEO of Acme", "Former CEO", "2x Founder",
                  "Founder in Residence", "Co-founder of the Alignment Forum", "Chief Operating Officer", "Founding Engineer",
                  "Head of Engineering", ""):
            self.assertFalse(outreach._holds_seat(t), t)
        folder = self._folder(title="Chief Executive Officer", relevance="executive", seniority="c_suite")
        peo = folder / "outreach" / "people"
        for slug, title in (("cos", "Chief of Staff to the CEO"), ("ea", "Executive Assistant to the CEO"),
                            ("swe", "Software Engineer at Globex | 2x Founder")):
            (peo / f"{slug}.json").write_text(json.dumps(person(slug=slug, name=f"{slug.upper()} Person", title=title,
                                                                relevance="executive", seniority=None)))
        (folder / "outreach" / "map.md").write_text("# Map\n\nsize: 35\nchain: none found.\n")
        outreach.render(self.ws, folder)
        rows = self._rows_by_slug(folder)
        self.assertEqual(rows["pat"]["relevance"], "hiring_manager")
        for slug in ("cos", "ea", "swe"):
            self.assertEqual(rows[slug]["relevance"], "executive", slug)
            self.assertFalse(any("leaders rule" in n for n in rows[slug]["notes"]), slug)

    def test_a_chain_line_that_says_there_is_none_is_no_chain(self):
        d = Path(tempfile.mkdtemp())
        try:
            for line in ("chain: none found.", "chain: None", "chain: no published chain", "chain: not published",
                         "chain: unknown", "chain: n/a", "chain: (none)", "chain: -", "**chain:** none found",
                         "## chain:\n\nNo posting names a manager.", "chain: nobody named", ""):
                (d / "map.md").write_text("# Map\nsize: 35\n" + line + "\n")
                self.assertFalse(outreach._chain(d), line)
            for line in ("chain: Head of Platform, then the CTO", "**chain:** VP Engineering (posting: reports to)",
                         "## chain:\nNorthwest Region VP, quoted from the posting", "- chain: Notion's VP of Product"):
                (d / "map.md").write_text("# Map\nsize: 35\n" + line + "\n")
                self.assertTrue(outreach._chain(d), line)
        finally:
            shutil.rmtree(d)

    def test_check_holds_a_2nd_without_mutuals_only_where_the_card_and_the_owner_dont_say_2nd(self):
        folder = self._folder(degree="2nd", degree_source="profile", mutual_count=0, mutual_names=[], shared=[])
        out = folder / "outreach"
        self.assertFalse(self._gates(folder)["degree-unconfirmed"]["ok"])  # no card at all
        def card(degree):
            (out / "linkedin.json").write_text(json.dumps({"date": "2026-11-10", "people": [
                {"slug": "pat", "url": "https://www.linkedin.com/in/pat/", "searches": ["leaders"],
                 "card": {"name": "Pat Doe", "degree": degree}}]}))
        card("3rd+")
        gate = self._gates(folder)["degree-unconfirmed"]
        self.assertFalse(gate["ok"])
        self.assertIn("a card at 3rd", gate["detail"])
        card("2nd")  # the card itself says 2nd (a card read before the profile script kept mutuals)
        self.assertTrue(self._gates(folder)["degree-unconfirmed"]["ok"])
        card("3rd+")
        (out / "people" / "pat.json").write_text(json.dumps(person(degree="2nd", mutual_count=0, mutual_names=[], shared=[],
                                                                   degree_source="owner, 2026-11-10: a former colleague's friend")))
        self.assertNotIn("degree-unconfirmed", self._gates(folder))

    def test_a_dated_profile_read_since_the_header_fix_stands_against_an_older_card(self):
        cold = dict(shared=[], mutual_count=0, channel="inmail", opener={}, company_size="1K-5K employees")
        roles = outreach._roles(self.ws)
        later = outreach.score(person(**cold, degree="1st", degree_card="2nd",
                                      degree_source="profile, read 2026-11-20 after they connected"), roles)
        self.assertEqual(later["base"], 15)
        self.assertNotIn("card", later["base_why"])
        for src in ("profile", "profile, read 2026-11-10", "search card"):
            old = outreach.score(person(**cold, degree="1st", degree_card="2nd", degree_source=src), roles)
            self.assertIn("the card says 2nd, the record 1st: the card's taken", old["base_why"], src)
        # A 2nd with no mutual connection is the misread's signature, dated or not.
        misread = outreach.score(person(**cold, degree="2nd", degree_card="3rd+",
                                        degree_source="profile, read 2026-11-20"), roles)
        self.assertEqual(misread["base"], 3)
        mutuals = outreach.score(person(**{**cold, "mutual_count": 2}, degree="2nd", degree_card="3rd+",
                                        degree_source="profile, read 2026-11-20"), roles)
        self.assertEqual(mutuals["base"], 6)

    def test_chiefs_alone_at_a_large_company_keep_the_chains_order(self):
        cold = dict(shared=[], channel="inmail", email=None)
        folder = self._folder(**cold, title="Chief Technology Officer", relevance="hiring_manager",
                              relevance_source="map.md chain: the posting reports to the CTO", seniority="c_suite",
                              degree="3rd", mutual_count=0)
        ceo = folder / "outreach" / "people" / "ceo.json"
        ceo.write_text(json.dumps(person(**cold, slug="ceo", name="Cy E", title="Chief Executive Officer",
                                         relevance="executive", seniority="c_suite", mutual_names=["A", "B", "C"])))
        outreach.render(self.ws, folder)
        rows = self._rows_by_slug(folder)
        self.assertGreater(rows["ceo"]["estimate"], rows["pat"]["estimate"])
        md = (folder / "outreach" / "targets.md").read_text()
        self.assertLess(md.index("[Pat Doe]"), md.index("[Cy E]"))  # the hiring chain first in the case
        (folder / "outreach" / "people" / "pat.json").write_text(json.dumps(person(
            **cold, title="Chief Technology Officer", relevance="executive", seniority="c_suite", degree="3rd", mutual_count=0)))
        ceo.write_text(json.dumps(person(**cold, slug="ceo", name="Cy E", title="Chief Executive Officer", relevance="executive",
                                         seniority="c_suite", mutual_names=["A", "B", "C"], currency="unconfirmed")))
        outreach.render(self.ws, folder)
        rows = self._rows_by_slug(folder)
        self.assertGreater(rows["ceo"]["estimate"], rows["pat"]["estimate"])
        md = (folder / "outreach" / "targets.md").read_text()
        self.assertLess(md.index("[Pat Doe]"), md.index("[Cy E]"))  # an unconfirmed role after the confirmed in its tier

    def test_a_picked_chief_reached_through_an_introduction_leads_with_it(self):
        folder = self._folder(slug="ceo", name="Ella Exec", title="Chief Executive Officer", relevance="executive",
                              seniority="c_suite", channel="inmail", email=None, via="Pat Contact", mutual_count=1,
                              mutual_names=["Pat Contact"])
        peo = folder / "outreach" / "people"
        (peo / "pat.json").rename(peo / "ceo.json")
        (peo / "pc.json").write_text(json.dumps(person(slug="pc", name="Pat Contact", title="Account Executive", relevance="peer",
                                                       degree="1st", channel="message", email=None, intro_for="Ella Exec")))
        (peo / "vp.json").write_text(json.dumps(person(slug="vp", name="Vi P", channel="inmail", email=None)))
        outreach.pick(self.ws, folder, "ceo")
        md = (folder / "outreach" / "targets.md").read_text()
        write_to = md.split("## Write to")[1].split("\n## ")[0]
        self.assertIn("1. Pat Contact: the introduction to Ella Exec, by a message", write_to)
        self.assertIn("2. Ella Exec: InMail only if no introduction comes", write_to)
        self.assertNotIn("Vi P", write_to)  # a VP above her in the case is research now, not a send
        self.assertNotIn("last", write_to)
        self.assertIn("Vi P", md.split("## Others found (research only, not to send)")[1].split("\n## ")[0])

    def test_a_job_title_keeps_its_money_and_health_words(self):
        for t in ("Head of Mortgage Engineering", "Director, Salary & Payroll Systems", "CTO, Children's Hospital Colorado",
                  "Senior Engineer, Disability Insurance Platform", "VP, Faith & Family Products"):
            self.assertEqual(outreach._title_fragments(t), [], t)
            self.assertEqual(outreach._clean_title(t), t)
        for t in ("VP Eng | Open to work", "ERG lead | Staff Engineer", "Director | LGBTQ+ ally"):
            self.assertTrue(outreach._title_fragments(t), t)
        folder = self._folder(title="Head of Mortgage Engineering")
        (folder / "outreach" / "people" / "pat.md").write_text("# Pat Doe\n\nHead of Mortgage Engineering at Globex.\n")
        g = self._gates(folder)
        self.assertTrue(g["title"]["ok"], g["title"]["detail"])
        self.assertTrue(g["private"]["ok"], g["private"]["detail"])
        (folder / "outreach" / "people" / "pat.md").write_text("# Pat Doe\n\nHe mentioned his mortgage.\n")
        self.assertFalse(self._gates(folder)["private"]["ok"])  # the prose list still reads the notes
        (folder / "outreach" / "linkedin.json").write_text(json.dumps({"date": "2026-11-10", "people": [
            {"slug": "mo", "url": "https://www.linkedin.com/in/mo/", "searches": ["leaders"],
             "card": {"name": "Mo R", "degree": "3rd+", "headline": "Head of Mortgage Engineering"}}]}))
        outreach.candidates(self.ws, folder)
        self.assertEqual(json.loads((folder / "outreach" / "candidates" / "mo.json").read_text())["title"],
                         "Head of Mortgage Engineering")

    def test_targets_md_prints_titles_without_a_cards_fragments(self):
        folder = self._folder(title="Globex | Army Veteran")
        (folder / "outreach" / "candidates").mkdir()
        (folder / "outreach" / "candidates" / "austin.json").write_text(json.dumps(
            {"slug": "austin", "name": "Quinn Y", "title": "Vandelay | Army Veteran", "degree": "3rd"}))
        outreach.render(self.ws, folder)
        md = (folder / "outreach" / "targets.md").read_text()
        self.assertNotIn("Veteran", md)
        self.assertIn("[Pat Doe](https://www.linkedin.com/in/pat/), Globex |", md)
        self.assertIn("- Quinn Y, Vandelay: ", md)
        self.assertEqual(self._rows_by_slug(folder)["pat"]["title"], "Globex")

    def test_an_arm_is_the_one_the_message_went_out_in_and_a_bounce_is_no_send(self):
        folder = self._folder()
        outreach.render(self.ws, folder)
        self.assertNotIn("variant", outreach.outcome(folder, "pat", "sent", "2026-11-05", None))
        d = folder / "outreach" / "drafts" / "pat.md"
        d.write_text(DRAFT.replace("facts: [acme-winrate]", "facts: [acme-winrate]\nvariant: warm-ask"))
        self.assertNotIn("variant", outreach.outcome(folder, "pat", "replied", "2026-11-10", None))
        self.assertEqual(outreach.variants(self.ws), [{"variant": "(none)", "sent": 1, "replied": 1,
                                                       "note": "too few to compare (1 of 20 sends)"}])
        # An older row written with the later tag still credits the send's arm.
        f = folder / "outreach" / "outcomes.json"
        f.write_text(json.dumps([{"slug": "pat", "what": "sent", "date": "2026-11-05"},
                                 {"slug": "pat", "what": "replied", "date": "2026-11-10", "variant": "warm-ask"}]))
        self.assertEqual([a["variant"] for a in outreach.variants(self.ws)], ["(none)"])
        # YAML's booleans are names here: `no` and `on` are arms, not false and True.
        for name in ("no", "on", "'yes'"):
            f.unlink()
            d.write_text(DRAFT.replace("facts: [acme-winrate]", f"facts: [acme-winrate]\nvariant: {name}"))
            self.assertEqual(outreach.outcome(folder, "pat", "sent", "2026-11-10", None)["variant"], name.strip("'"))
            outreach.render(self.ws, folder)
            self.assertEqual(self._rows_by_slug(folder)["pat"]["variant"], name.strip("'"))
        # A bounce never reached its reader: no send in variants or calibrate.
        f.write_text(json.dumps([{"slug": "pat", "what": "sent", "date": "2026-11-10", "variant": "plain", "estimate": 9},
                                 {"slug": "pat", "what": "bounced", "date": "2026-11-10"}]))
        self.assertEqual(outreach.variants(self.ws), [])
        self.assertEqual(outreach.calibrate(self.ws), [])
        f.write_text(json.dumps([{"slug": "pat", "what": "bounced", "date": "2026-11-09"},
                                 {"slug": "pat", "what": "sent", "date": "2026-11-10", "variant": "plain", "estimate": 9}]))
        self.assertEqual(outreach.variants(self.ws)[0]["variant"], "plain")  # sent again after the bounce

    def test_a_hand_written_unavailable_entry_reads_and_takes_more(self):
        (self.ws / "state").mkdir()
        f = self.ws / "state" / "outreach.yaml"
        for text, want in (("unavailable: initech, 2026-11-10\n", [{"slug": "initech", "date": "2026-11-10"}]),
                           ("unavailable:\n  initech: 2026-11-10\n", [{"slug": "initech", "date": "2026-11-10"}]),
                           ("unavailable:\n- initech: 2026-11-10\n- slug: acme\n", [{"slug": "initech", "date": "2026-11-10"},
                                                                                     {"slug": "acme", "date": None}])):
            f.write_text(text)
            self.assertEqual(outreach._unavailable(self.ws), want, text)
            self.assertNotIn("Initech", outreach.ids_by_kind(self.ws)["missing"])
            outreach.set_ids(self.ws, ["unavailable:hooli"])
            gone = yaml.safe_load(f.read_text())["unavailable"]
            self.assertEqual([x["slug"] for x in gone], [x["slug"] for x in want] + ["hooli"], text)


    # One person per application (owner, 2026-11-10).
    def _three(self):
        """Ella, a chief reached through Cora's introduction, and Sam, each with a draft."""
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        peo, drafts = folder / "outreach" / "people", folder / "outreach" / "drafts"
        peo.mkdir(parents=True)
        drafts.mkdir()
        recs = {"ella": person(slug="ella", name="Ella Exec", title="Chief Executive Officer", relevance="hiring_manager",
                               relevance_source="the posting reports to the CEO", seniority="c_suite", channel="inmail",
                               email=None, via="Cora Contact", via_confirmed=True, mutual_count=1, mutual_names=["Cora Contact"]),
                "cora": person(slug="cora", name="Cora Contact", title="Account Executive", relevance="peer", degree="1st",
                               channel="message", email=None, intro_for="Ella Exec"),
                "sam": person(slug="sam", name="Sam Roe")}
        for slug, rec in recs.items():
            (peo / f"{slug}.json").write_text(json.dumps(rec))
            (drafts / f"{slug}.md").write_text(DRAFT.replace("person: pat", f"person: {slug}").replace("Pat,", f"{rec['name'].split()[0]},"))
        return folder

    def _one_per(self, folder):
        company = outreach.check(self.ws, folder)[-1]
        self.assertEqual(company["slug"], "(company)")
        return {g["gate"]: g for g in company["gates"]}

    def test_pick_archives_the_others_and_keeps_the_introduction_note(self):
        folder = self._three()
        out = folder / "outreach"
        today = date.today().isoformat()
        (out / "archive" / f"alternates-{today}").mkdir(parents=True)
        (out / "archive" / f"alternates-{today}" / "sam.md").write_text("an older copy\n")
        r = outreach.pick(self.ws, folder, "ella")
        self.assertEqual(json.loads((out / "pick.json").read_text()),
                         {"picks": [{"slug": "ella", "name": "Ella Exec"}], "date": today, "by": "owner"})
        self.assertEqual((r["pick"], r["intro"], r["previous"]), ("ella", "cora", []))
        self.assertEqual(r["picks"], [{"slug": "ella", "name": "Ella Exec", "intro": "cora"}])
        self.assertEqual(sorted(r["kept"]), ["drafts/cora.md", "drafts/ella.md"])
        self.assertEqual(sorted(f.name for f in (out / "drafts").glob("*.md")), ["cora.md", "ella.md"])
        # Never deleted, never overwritten: the name taken in the archive gets a suffix.
        self.assertEqual(r["moved"], [{"from": "drafts/sam.md", "to": f"archive/alternates-{today}/sam.2.md"}])
        self.assertEqual((out / "archive" / f"alternates-{today}" / "sam.md").read_text(), "an older copy\n")
        self.assertIn("person: sam", (out / "archive" / f"alternates-{today}" / "sam.2.md").read_text())
        self.assertEqual(r["render"]["pick"], "ella")

    def test_pick_refuses_a_slug_with_no_record(self):
        folder = self._three()
        with self.assertRaises(SystemExit) as e:
            outreach.pick(self.ws, folder, "nobody")
        self.assertIn("no people/nobody.json", str(e.exception))
        self.assertFalse((folder / "outreach" / "pick.json").exists())
        self.assertEqual(len(list((folder / "outreach" / "drafts").glob("*.md"))), 3)  # nothing moved

    def test_picking_again_restores_the_new_picks_draft_and_archives_the_old(self):
        folder = self._three()
        out = folder / "outreach"
        today = date.today().isoformat()
        outreach.pick(self.ws, folder, "ella")
        old = out / "archive" / "alternates-2026-01-01"
        old.mkdir(parents=True)
        (old / "sam.md").write_text("a stale copy\n")  # an older archive: the newest one's copy comes back
        r = outreach.pick(self.ws, folder, "sam")
        self.assertEqual((r["previous"], r["intro"]), (["ella"], None))
        self.assertEqual(r["restored"], [{"from": f"archive/alternates-{today}/sam.md", "to": "drafts/sam.md"}])
        self.assertIn("person: sam", (out / "drafts" / "sam.md").read_text())
        self.assertEqual(sorted(f.name for f in (out / "drafts").glob("*.md")), ["sam.md"])
        self.assertEqual(sorted(f.name for f in (out / "archive" / f"alternates-{today}").glob("*.md")), ["cora.md", "ella.md"])
        r = outreach.pick(self.ws, folder, "ella")  # back again: her draft and Cora's note return
        self.assertEqual(sorted(x["to"] for x in r["restored"]), ["drafts/cora.md", "drafts/ella.md"])
        self.assertEqual(sorted(f.name for f in (out / "drafts").glob("*.md")), ["cora.md", "ella.md"])
        self.assertEqual((old / "sam.md").read_text(), "a stale copy\n")

    def test_render_is_the_case_without_a_pick_and_leads_with_the_pick_after(self):
        folder = self._three()
        out = folder / "outreach"
        res = outreach.render(self.ws, folder)
        meta = json.loads((out / "targets.json").read_text())
        self.assertIsNone(meta["pick"])
        self.assertIsNone(res["pick"])
        md = (out / "targets.md").read_text()
        self.assertIn("The case for one pick", md)
        self.assertNotIn("## Send order", md)
        self.assertNotIn("One message a week", md)
        self.assertNotIn("## Others found", md)
        self.assertLess(md.index("## Why each estimate"), md.index("## Write to"))
        self.assertIn("Nobody is picked yet", md.split("## Write to")[1])
        self.assertIn("outreach pick", md.split("## Write to")[1])
        outreach.pick(self.ws, folder, "ella")
        meta = json.loads((out / "targets.json").read_text())
        self.assertEqual((meta["pick"], meta["intro"]), ("ella", "cora"))
        md = (out / "targets.md").read_text()
        heads = [x for x in md.splitlines() if x.startswith("## ")]
        self.assertEqual(heads[:3], ["## Write to", "## Others found (research only, not to send)", "## Why each estimate"])
        write_to = md.split("## Write to")[1].split("\n## ")[0]
        self.assertLess(write_to.index("[Cora Contact]"), write_to.index("[Ella Exec]"))  # the introduction first
        self.assertIn("1. Cora Contact: the introduction to Ella Exec, by a message", write_to)
        self.assertIn("2. Ella Exec: InMail only if no introduction comes, [ella.md](drafts/ella.md)", write_to)
        self.assertNotIn("Sam Roe", write_to)
        others = md.split("## Others found (research only, not to send)")[1].split("\n## ")[0]
        self.assertIn("Sam Roe", others)
        self.assertRegex(others, r"Sam Roe.*\| \d+% \|")
        self.assertNotIn("sam.md", others)  # archived: no draft to send
        self.assertNotIn("Nobody is picked yet", md)
        # A pick with no introduction: one line, its draft and its arm.
        drafts = out / "drafts"
        outreach.pick(self.ws, folder, "sam")
        (drafts / "sam.md").write_text((drafts / "sam.md").read_text().replace("facts:", "variant: ask-written\nfacts:"))
        outreach.render(self.ws, folder)
        write_to = (out / "targets.md").read_text().split("## Write to")[1].split("\n## ")[0]
        self.assertIn("1. Sam Roe, by email, [sam.md](drafts/sam.md).", write_to)
        self.assertIn("variant ask-written", write_to)
        self.assertNotIn("2. ", write_to)
        self.assertEqual(json.loads((out / "targets.json").read_text())["intro"], None)

    def test_one_per_application_waits_for_the_pick_and_then_holds_to_it(self):
        folder = self._three()
        out = folder / "outreach"
        gate = self._one_per(folder)["one-per-application"]
        self.assertFalse(gate["ok"])  # Ella with Cora's note is one target; Sam is another
        self.assertIn("drafts for 2 people", gate["detail"])
        self.assertIn("Ella Exec (cora.md, ella.md)", gate["detail"])
        self.assertIn("The owner picks one first", gate["detail"])
        (out / "drafts" / "sam.md").unlink()
        self.assertTrue(self._one_per(folder)["one-per-application"]["ok"])  # a target and its introduction note
        outreach.pick(self.ws, folder, "ella")
        gates = self._one_per(folder)
        self.assertTrue(gates["one-per-application"]["ok"], gates["one-per-application"]["detail"])
        self.assertIn("same-sentence", gates)  # two drafts: the company gate still reads them together
        self.assertIn("map-sources", gates)
        (out / "drafts" / "sam.md").write_text(DRAFT.replace("person: pat", "person: sam"))  # a stray draft
        gate = self._one_per(folder)["one-per-application"]
        self.assertFalse(gate["ok"])
        self.assertIn("drafts beside the pick (Ella Exec)", gate["detail"])
        self.assertIn("drafts/sam.md", gate["detail"])
        outreach.pick(self.ws, folder, "sam")
        gates = self._one_per(folder)
        self.assertTrue(gates["one-per-application"]["ok"])
        self.assertNotIn("same-sentence", gates)  # one draft: nothing to compare
        self.assertIn("map-sources", gates)
        self.assertIn("candidate-titles", gates)

    def _edit(self, folder, slug, **kw):
        f = folder / "outreach" / "people" / f"{slug}.json"
        rec = {**json.loads(f.read_text()), **kw}
        f.write_text(json.dumps({k: v for k, v in rec.items() if v is not None}))

    def test_a_pick_render_throws_out_passes_no_gate(self):
        # Review, 2026-11-10: check passed the drafts of a pick Verify had dropped since.
        folder = self._three()
        out = folder / "outreach"
        outreach.pick(self.ws, folder, "ella")
        self._edit(folder, "ella", verify={"verdict": "drop"})
        self.assertIsNone(outreach.render(self.ws, folder)["pick"])
        self.assertIsNone(json.loads((out / "targets.json").read_text())["pick"])
        gate = self._one_per(folder)["one-per-application"]
        self.assertFalse(gate["ok"])
        self.assertIn("pick.json names Ella Exec, whose record is gone or was dropped", gate["detail"])
        # A record that is gone reads the same, and its draft is asked for by nobody.
        (out / "people" / "ella.json").unlink()
        (out / "drafts" / "ella.md").unlink()
        res = {r["slug"]: r for r in outreach.check(self.ws, folder)}
        self.assertNotIn("ella", res)
        self.assertIn("whose record is gone", {g["gate"]: g for g in res["(company)"]["gates"]}["one-per-application"]["detail"])

    def test_pick_refuses_a_record_verify_dropped(self):
        folder = self._three()
        self._edit(folder, "sam", verify={"verdict": "drop"})
        with self.assertRaises(SystemExit) as e:
            outreach.pick(self.ws, folder, "sam")
        self.assertIn("Verify dropped sam", str(e.exception))
        self.assertFalse((folder / "outreach" / "pick.json").exists())

    def test_a_dropped_introduction_contact_is_no_route_anywhere(self):
        # Review, 2026-11-10: pick and check kept a dropped contact's note that render showed as no record.
        folder = self._three()
        out = folder / "outreach"
        self._edit(folder, "cora", verify={"verdict": "drop"})
        r = outreach.pick(self.ws, folder, "ella")
        self.assertIsNone(r["intro"])
        self.assertEqual(r["kept"], ["drafts/ella.md"])
        self.assertIn("drafts/cora.md", [m["from"] for m in r["moved"]])
        self.assertIsNone(json.loads((out / "targets.json").read_text())["intro"])
        write_to = (out / "targets.md").read_text().split("## Write to")[1].split("\n## ")[0]
        self.assertIn("the introduction via Cora Contact first (Verify dropped their record, so no note is drafted)", write_to)
        self.assertNotIn("no record for them here", write_to)
        res = {r["slug"]: r for r in outreach.check(self.ws, folder)}
        self.assertEqual(sorted(res), ["(company)", "ella"])
        (out / "drafts" / "cora.md").write_text(DRAFT.replace("person: pat", "person: cora"))
        self.assertFalse(self._one_per(folder)["one-per-application"]["ok"])  # her note is a stray now

    def test_a_via_contact_whose_record_names_no_one_is_said_so(self):
        # Review, 2026-11-10: "no record for them here" beside the contact's own row under Others found.
        folder = self._three()
        out = folder / "outreach"
        self._edit(folder, "cora", intro_for=None)
        r = outreach.pick(self.ws, folder, "ella")
        self.assertIsNone(r["intro"])
        md = (out / "targets.md").read_text()
        write_to = md.split("## Write to")[1].split("\n## ")[0]
        self.assertIn("their record doesn't name Ella Exec in `intro_for`, so no note is kept or drafted", write_to)
        self.assertNotIn("no record for them here", write_to)
        self.assertIn("Cora Contact", md.split("## Others found")[1].split("\n## ")[0])
        self._edit(folder, "cora", intro_for="Ella Exec")  # set it and pick again: her note comes back
        r = outreach.pick(self.ws, folder, "ella")
        self.assertEqual((r["intro"], [x["to"] for x in r["restored"]]), ("cora", ["drafts/cora.md"]))
        (out / "people" / "cora.json").unlink()
        outreach.render(self.ws, folder)
        self.assertIn("the introduction via Cora Contact first (no record for them here",
                      (out / "targets.md").read_text())

    def test_pick_and_check_know_a_person_by_the_records_slug(self):
        # Review, 2026-11-10: a file named apart from its slug refused the slug targets.json showed.
        folder = self._three()
        out = folder / "outreach"
        (out / "people" / "ella.json").rename(out / "people" / "e.json")  # slug: ella inside
        with self.assertRaises(SystemExit) as e:
            outreach.pick(self.ws, folder, "e")
        self.assertIn("people/e.json holds the record whose slug is ella", str(e.exception))
        r = outreach.pick(self.ws, folder, "ella")
        self.assertEqual(sorted(r["kept"]), ["drafts/cora.md", "drafts/ella.md"])
        self.assertEqual(r["render"]["pick"], "ella")
        res = {r["slug"]: r for r in outreach.check(self.ws, folder)}
        self.assertTrue({g["gate"]: g for g in res["ella"]["gates"]}["person"]["ok"])
        self.assertTrue({g["gate"]: g for g in res["(company)"]["gates"]}["one-per-application"]["ok"])

    def test_picking_moves_no_ones_estimate(self):
        # Review, 2026-11-10: the others' estimates rose once their drafts were archived, one above the pick.
        folder = self._three()
        out = folder / "outreach"
        drafts = out / "drafts"
        # Sam's record has an opener their draft leaves out: the draft decides, so it earns nothing.
        (drafts / "sam.md").write_text((drafts / "sam.md").read_text().replace(
            "I also caught your talk on edge caching, and the point about cache keys stuck with me. ", ""))
        outreach.render(self.ws, folder)
        before = {r["slug"]: r["estimate"] for r in json.loads((out / "targets.json").read_text())["people"]}
        outreach.pick(self.ws, folder, "ella")
        after = {r["slug"]: r["estimate"] for r in json.loads((out / "targets.json").read_text())["people"]}
        self.assertEqual(after, before)
        self.assertEqual(json.loads((out / "people" / "sam.json").read_text())["estimate"], before["sam"])
        # It is the archived draft that holds it: without one, the record's opener counts again.
        held = next((out / "archive").glob("alternates-*/sam.md"))
        held.rename(out / "sam.md.away")
        outreach.render(self.ws, folder)
        self.assertNotEqual(self._rows_by_slug(folder)["sam"]["estimate"], before["sam"])

    def test_list_shows_the_pick_and_unpicked_keeps_the_folders_waiting_on_him(self):
        import io
        from contextlib import redirect_stdout
        folder = self._three()
        self._edit(folder, "sam", relevance_source="the posting reports to the VP Field Engineering")
        outreach.set_relate(folder, "ok", None, "6,14,2")
        outreach.render(self.ws, folder)
        def listed(*flags):
            buf = io.StringIO()
            with redirect_stdout(buf):
                outreach.main(["list", *flags, "--ws", str(self.ws)])
            return [json.loads(x) for x in buf.getvalue().splitlines()]
        row = outreach.open_apps(self.ws)[0]
        self.assertEqual((row["people"], row["pick"]), (3, None))
        self.assertEqual(listed("--pending"), [])  # researched: Relate is done
        self.assertEqual([r["folder"] for r in listed("--unpicked")], [folder.name])
        outreach.pick(self.ws, folder, "ella")
        self.assertEqual(outreach.open_apps(self.ws)[0]["pick"], ["ella"])
        self.assertEqual(listed("--unpicked"), [])

    # They may name more than one at a company, and then each named person is a pick (owner, 2026-11-10,
    # two people named at one company).
    def _two(self):
        """Pat with the fixture's draft; Sam, the hiring chain, with a draft of their own; Ann with a copy of Pat's."""
        folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions"
        peo, drafts = folder / "outreach" / "people", folder / "outreach" / "drafts"
        peo.mkdir(parents=True)
        drafts.mkdir()
        recs = {"pat": person(relevance_source="posting: reports to the VP Field Engineering"),
                "sam": person(slug="sam", name="Sam Roe", relevance="hiring_manager",
                              relevance_source="the posting reports to the VP Platform",
                              email={"address": "sam@globex.example.com", "status": "inferred", "source": "https://example.org/format"}),
                "ann": person(slug="ann", name="Ann Lee")}
        for slug, rec in recs.items():
            (peo / f"{slug}.json").write_text(json.dumps(rec))
        (drafts / "pat.md").write_text(DRAFT)
        (drafts / "sam.md").write_text(SAM_DRAFT)
        (drafts / "ann.md").write_text(DRAFT.replace("person: pat", "person: ann").replace("Pat,", "Ann,"))
        return folder

    def test_two_picks_keep_both_drafts_and_the_company_gate_reads_them_together(self):
        folder = self._two()
        out = folder / "outreach"
        today = date.today().isoformat()
        r = outreach.pick(self.ws, folder, ["pat", "sam"])
        self.assertEqual(json.loads((out / "pick.json").read_text()),
                         {"picks": [{"slug": "pat", "name": "Pat Doe"}, {"slug": "sam", "name": "Sam Roe"}],
                          "date": today, "by": "owner"})
        # Sam is the hiring chain, so first in the case: first in what pick prints and in targets.json.
        self.assertEqual(r["picks"], [{"slug": "sam", "name": "Sam Roe", "intro": None},
                                      {"slug": "pat", "name": "Pat Doe", "intro": None}])
        self.assertEqual((r["pick"], r["intro"]), ("sam", None))
        self.assertEqual(sorted(r["kept"]), ["drafts/pat.md", "drafts/sam.md"])
        self.assertEqual(r["moved"], [{"from": "drafts/ann.md", "to": f"archive/alternates-{today}/ann.md"}])
        meta = json.loads((out / "targets.json").read_text())
        self.assertEqual((meta["picks"], meta["intros"], meta["pick"], meta["intro"]), (["sam", "pat"], {}, "sam", None))
        md = (out / "targets.md").read_text()
        self.assertIn("The owner picked Sam Roe and Pat Doe on", md)
        write_to = md.split("## Write to")[1].split("\n## ")[0]
        self.assertLess(write_to.index("[Sam Roe]"), write_to.index("[Pat Doe]"))
        self.assertIn("One a week at Globex, the higher-ranked first", write_to)
        self.assertIn("1. Sam Roe (week 1), by email, [sam.md](drafts/sam.md).", write_to)
        self.assertIn("2. Pat Doe (week 2), by email, [pat.md](drafts/pat.md).", write_to)
        self.assertIn("Nothing goes until the owner has read each.", write_to)
        self.assertNotIn("Ann Lee", write_to)
        self.assertIn("Ann Lee", md.split("## Others found (research only, not to send)")[1].split("\n## ")[0])
        res = {x["slug"]: x for x in outreach.check(self.ws, folder)}
        self.assertEqual(sorted(res), ["(company)", "pat", "sam"])
        for slug, x in res.items():
            self.assertTrue(x["ok"], (slug, [g for g in x["gates"] if not g["ok"]]))
        self.assertIn("same-sentence", {g["gate"] for g in res["(company)"]["gates"]})  # two drafts: compared
        # Two picks at one company don't share a sentence: people in one org compare notes.
        (out / "drafts" / "pat.md").write_text(DRAFT.replace(
            "If you're not the right person", "At Initech the hard part was never the cache itself but agreeing on "
            "what could go stale. If you're not the right person"))
        gates = self._one_per(folder)
        self.assertTrue(gates["one-per-application"]["ok"])
        self.assertFalse(gates["same-sentence"]["ok"])
        self.assertIn("pat and sam", gates["same-sentence"]["detail"])
        # A third draft beside the two is a stray.
        (out / "drafts" / "ann.md").write_text(DRAFT.replace("person: pat", "person: ann"))
        gate = self._one_per(folder)["one-per-application"]
        self.assertFalse(gate["ok"])
        self.assertIn("drafts beside the picks (Pat Doe, Sam Roe)", gate["detail"])
        self.assertIn("`outreach pick` again with pat sam archives them", gate["detail"])

    def test_picking_again_replaces_the_set_smaller_or_larger(self):
        folder = self._three()
        out = folder / "outreach"
        today = date.today().isoformat()
        r = outreach.pick(self.ws, folder, ["sam", "ella"])
        self.assertEqual(sorted(r["kept"]), ["drafts/cora.md", "drafts/ella.md", "drafts/sam.md"])
        self.assertEqual(r["moved"], [])
        self.assertEqual({x["slug"]: x["intro"] for x in r["picks"]}, {"ella": "cora", "sam": None})
        meta = json.loads((out / "targets.json").read_text())
        self.assertEqual((meta["picks"], meta["intros"], meta["pick"], meta["intro"]),
                         (["ella", "sam"], {"ella": "cora"}, "ella", "cora"))
        write_to = (out / "targets.md").read_text().split("## Write to")[1].split("\n## ")[0]
        self.assertLess(write_to.index("[Cora Contact]"), write_to.index("[Ella Exec]"))
        self.assertLess(write_to.index("[Ella Exec]"), write_to.index("[Sam Roe]"))
        self.assertIn("1. Cora Contact (week 1): the introduction to Ella Exec, by a message", write_to)
        self.assertIn("2. Ella Exec: InMail only if no introduction comes", write_to)
        self.assertIn("3. Sam Roe (week 2), by email, [sam.md](drafts/sam.md).", write_to)
        self.assertTrue(self._one_per(folder)["one-per-application"]["ok"])
        # Smaller: the pick they leave out is archived; the introduction note stays with Ella.
        r = outreach.pick(self.ws, folder, "ella")
        self.assertEqual(r["previous"], ["sam", "ella"])
        self.assertEqual(r["moved"], [{"from": "drafts/sam.md", "to": f"archive/alternates-{today}/sam.md"}])
        self.assertEqual(sorted(f.name for f in (out / "drafts").glob("*.md")), ["cora.md", "ella.md"])
        meta = json.loads((out / "targets.json").read_text())
        self.assertEqual((meta["picks"], meta["intros"]), (["ella"], {"ella": "cora"}))
        md = (out / "targets.md").read_text()
        self.assertNotIn("(week ", md)
        self.assertIn("Sam Roe", md.split("## Others found (research only, not to send)")[1].split("\n## ")[0])
        self.assertTrue(self._one_per(folder)["one-per-application"]["ok"])
        # Larger again: Sam's draft comes back from the archive.
        r = outreach.pick(self.ws, folder, ["ella", "sam"])
        self.assertEqual(r["restored"], [{"from": f"archive/alternates-{today}/sam.md", "to": "drafts/sam.md"}])
        self.assertEqual(sorted(f.name for f in (out / "drafts").glob("*.md")), ["cora.md", "ella.md", "sam.md"])

    def test_a_pick_json_from_before_several_picks_still_reads(self):
        folder = self._three()
        out = folder / "outreach"
        (out / "drafts" / "sam.md").unlink()
        (out / "pick.json").write_text(json.dumps({"slug": "ella", "name": "Ella Exec", "date": "2026-11-09", "by": "owner"}))
        self.assertEqual(outreach._pick(out)["picks"], [{"slug": "ella", "name": "Ella Exec"}])
        res = outreach.render(self.ws, folder)
        self.assertEqual((res["picks"], res["intros"], res["pick"], res["intro"]), (["ella"], {"ella": "cora"}, "ella", "cora"))
        self.assertIn("The owner picked Ella Exec on 2026-11-09", (out / "targets.md").read_text())
        self.assertEqual(sorted(x["slug"] for x in outreach.check(self.ws, folder)), ["(company)", "cora", "ella"])
        self.assertTrue(self._one_per(folder)["one-per-application"]["ok"])
        self._edit(folder, "sam", relevance_source="the posting reports to the VP Field Engineering")
        outreach.set_relate(folder, "ok", None, "6,14,2")
        outreach.render(self.ws, folder)
        self.assertEqual(outreach.open_apps(self.ws)[0]["pick"], ["ella"])
        r = outreach.pick(self.ws, folder, ["ella", "sam"])  # picking again writes the new shape
        self.assertEqual(r["previous"], ["ella"])
        self.assertEqual(json.loads((out / "pick.json").read_text())["picks"],
                         [{"slug": "ella", "name": "Ella Exec"}, {"slug": "sam", "name": "Sam Roe"}])

    def test_pick_refuses_each_slug_it_cant_take_and_a_contact_beside_the_person_they_introduce(self):
        folder = self._three()
        out = folder / "outreach"
        self._edit(folder, "sam", verify={"verdict": "drop"})
        with self.assertRaises(SystemExit) as e:
            outreach.pick(self.ws, folder, ["ella", "nobody", "sam"])
        self.assertIn("no people/nobody.json", str(e.exception))
        self.assertIn("Verify dropped sam", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            outreach.pick(self.ws, folder, ["ella", "cora"])  # drafts/cora.md is her note to Ella
        self.assertIn("cora is the introduction to ella", str(e.exception))
        self.assertFalse((out / "pick.json").exists())
        self.assertEqual(len(list((out / "drafts").glob("*.md"))), 3)  # nothing moved

    def test_one_of_two_picks_dropped_is_no_pick_and_fails_the_gate(self):
        folder = self._three()
        out = folder / "outreach"
        outreach.pick(self.ws, folder, ["ella", "sam"])
        self._edit(folder, "sam", verify={"verdict": "drop"})
        self.assertEqual(outreach.render(self.ws, folder)["picks"], ["ella"])
        md = (out / "targets.md").read_text()
        self.assertIn("**pick.json names Sam Roe, whose record is gone or was dropped by Verify:** that is no pick", md)
        self.assertNotIn("(week ", md)
        gate = self._one_per(folder)["one-per-application"]
        self.assertFalse(gate["ok"])
        self.assertIn("pick.json names Sam Roe, whose record is gone or was dropped by Verify: that is no pick", gate["detail"])

    def test_list_shows_every_pick_in_the_cases_order(self):
        import io
        from contextlib import redirect_stdout
        folder = self._three()
        self._edit(folder, "sam", relevance_source="the posting reports to the VP Field Engineering")
        outreach.set_relate(folder, "ok", None, "6,14,2")
        def cli(*argv):
            buf = io.StringIO()
            with redirect_stdout(buf):
                outreach.main([*argv, "--ws", str(self.ws)])
            return buf.getvalue()
        printed = json.loads(cli("pick", folder.name, "sam", "ella"))  # as they named them
        self.assertEqual([x["slug"] for x in printed["picks"]], ["ella", "sam"])
        row = json.loads(cli("list").splitlines()[0])
        self.assertEqual(row["pick"], ["ella", "sam"])
        self.assertEqual(cli("list", "--unpicked"), "")


class Scripts(unittest.TestCase):
    def test_page_scripts_strip_query_strings_and_store_under_outreach(self):
        for name in ("linkedin-people.js", "linkedin-profile.js"):
            text = (SCRIPTS / name).read_text()
            self.assertIn("'__outreach'", text, name)
            self.assertNotIn("location.href", text, name)
            self.assertNotIn("innerHTML", text, name)

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_company_page_reads_every_connections_line_and_stores_a_company_record(self):
        import subprocess
        src = (SCRIPTS / "linkedin-company.js").read_text()
        people = "https://www.linkedin.com/search/results/people/?currentCompany=%5B%22{}%22%5D{}"
        f = "&network=%5B%22F%22%5D"
        cases = [("Lindsay & 2 other connections work here", people.format("111", f), ["Lindsay"], 3, "111"),
                 ("Ana Ruiz, Bo Li & 5 other connections work here", people.format("333", f), ["Ana Ruiz", "Bo Li"], 7, "333"),
                 ("3 connections work here", people.format("444", f), [], 3, "444"),
                 ("1 connection works here", people.format("555", ""), [], 1, "555"),
                 ("Ana and Bo work here", people.format("666", f), ["Ana", "Bo"], 2, "666"),
                 ("Lindsay works here", people.format("777", f), ["Lindsay"], 1, "777"),
                 ("", None, [], 0, "")]
        for line, href, names, count, ids in cases:
            links = [{"innerText": "See all 700 employees", "href": people.format("999", "")}] + \
                ([{"innerText": line, "href": href}] if href else [])
            body = f"Soylent\nFinancial Services · 501-1,000 employees\n{line}\nFollow"
            js = ("const S = {}; const sessionStorage = {getItem: k => S[k] ?? null, setItem: (k, v) => { S[k] = v; }};\n"
                  "const location = {pathname: '/company/soylenthq/'};\n"
                  f"const document = {{querySelectorAll: () => {json.dumps(links)}, querySelector: s => s === 'h1' ? "
                  f"{{innerText: 'Soylent'}} : {{innerText: {json.dumps(body)}}}, body: {{innerText: {json.dumps(body)}}}}};\n"
                  f"const run = () => (0, eval)({json.dumps('(() => { ' + src.replace('JSON.stringify({slug,', 'return JSON.stringify({slug,') + ' })()')});\n"
                  "const out = run(); run();\n"
                  "console.log(JSON.stringify({out: JSON.parse(out), stored: JSON.parse(S.__outreach).map(JSON.parse)}));")
            res = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
            self.assertEqual((res["out"]["connection_names"], res["out"]["connection_count"], res["out"]["connection_ids"]),
                             (names, count, ids), line)
            self.assertEqual(res["out"]["id"], "999")
            self.assertEqual(len(res["stored"]), 1)  # a second run replaces the record
            rec = res["stored"][0]
            self.assertEqual((rec["kind"], rec["slug"], rec["url"]),
                             ("company", "company:soylenthq", "https://www.linkedin.com/company/soylenthq/#company-page"))
            self.assertNotIn("?", json.dumps(rec) + json.dumps(res["out"]))


    def _workflow(self, args, resolved=None, logs=None):
        """The agent calls outreach.js makes for `args`, each {label, prompt}; `resolved` is what the
        pick:<company> agent reads back from `outreach render` (False: that agent fails), and `logs`,
        when given, gets each line the script logs."""
        import subprocess
        src = (Path(__file__).parent.parent / "skills" / "employ" / "workflows" / "outreach.js").read_text()
        src = src.replace("export const meta", "const meta", 1)
        js = (f"const resolved = {json.dumps({'picks': []} if resolved is None else resolved)};\n"
              "const calls = [], lines = [];\n"
              "const agent = async (prompt, o) => { calls.push({label: o.label, prompt});"
              " return o.label.startsWith('verify') ? {verdict: 'pass'} : o.label.startsWith('pick:') ? resolved"
              " : o.label.startsWith('critique') ? {issues: [], overall: 'ok'} : {check_ok: true}; };\n"
              "const parallel = async fns => Promise.all(fns.map(f => f()));\n"
              "const pipeline = async (items, f) => Promise.all(items.map(f));\n"
              "const log = x => { lines.push(x); };\n"
              f"const fn = new Function('args', 'agent', 'parallel', 'pipeline', 'log', 'return (async () => {{ ' + {json.dumps(src)} + ' }})()');\n"
              f"fn({json.dumps(args)}, agent, parallel, pipeline, log).then(() => console.log(JSON.stringify({{calls, lines}})));")
        res = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        if logs is not None:
            logs.extend(res["lines"])
        return res["calls"]

    BASE = {"ws": "/ws", "crew": "/crew", "date": "2026-11-10",
            "apps": [{"folder": "F", "company": "Solo", "role": "R"}], "relate": {"F": "ok"},
            "targets": {"F": [{"slug": s, "name": s.title()} for s in ("pat", "sam", "ann", "bo")]}}

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_people_writes_nothing_and_write_drafts_to_the_pick_with_its_arm(self):
        run = self._workflow
        def labels(args, resolved=None):
            return {c["label"]: c["prompt"] for c in run(args, resolved)}
        base = self.BASE
        names = [c["label"] for c in run({**base, "stage": "people"})]
        self.assertEqual(sorted(x for x in names if x.startswith("research")), ["research:ann", "research:pat", "research:sam"])
        self.assertFalse([x for x in names if x.startswith(("write", "company", "critique", "pick"))])  # three kept, nothing drafted
        # The critique runs in a test run, which picks nothing: after the people stage, on the case.
        calls = labels({**base, "stage": "people", "critique": True})
        self.assertIn("critique:people:Solo", calls)
        self.assertIn("Nothing is picked or drafted yet", calls["critique:people:Solo"])
        # What `outreach pick` printed goes in as is, the slug under `pick` (review, 2026-11-10), and the
        # folder's picks are read back from render before anything is written.
        printed = {"folder": "F", "pick": "pat", "name": "Pat", "intro": None, "kept": ["drafts/pat.md"], "moved": []}
        calls = labels({**base, "stage": "write", "picks": {"F": printed}, "variants": {"F": {"pat": "ask-written"}}},
                       {"picks": [{"slug": "pat", "intro": "", "name": "Pat"}], "drafts": []})
        self.assertEqual(sorted(calls), ["pick:Solo", "write:pat"])  # one draft: no company pass
        self.assertIn("variant: ask-written", calls["write:pat"])
        self.assertIn("The owner picked Pat (pat)", calls["write:pat"])
        self.assertIn('Under "drafts"', calls["pick:Solo"])
        calls = labels({**base, "stage": "write", "picks": {"F": {"slug": "pat", "name": "Pat", "intro": "cora"}},
                        "critique": True}, {"picks": [{"slug": "pat", "intro": "cora", "name": "Pat"}], "drafts": []})
        self.assertEqual(sorted(calls), ["company:Solo", "critique:write:Solo", "pick:Solo", "write:cora", "write:pat"])
        self.assertIn("intro_for", calls["write:cora"])
        self.assertIn("## After the introduction", calls["write:pat"])
        self.assertNotIn("variant:", calls["write:pat"])
        self.assertIn("one-per-application is the Lead's", calls["company:Solo"])
        # A bare slug has no `intro`: render reads it back, and the introduction note is written too.
        calls = labels({**base, "stage": "write", "picks": {"F": "ella"}},
                       {"picks": [{"slug": "ella", "intro": "cora", "name": "Ella Exec"}]})
        self.assertEqual(sorted(calls), ["company:Solo", "pick:Solo", "write:cora", "write:ella"])
        self.assertIn("## After the introduction", calls["write:ella"])
        # An intro passed is not used: the one render reads back from the records is.
        calls = labels({**base, "stage": "write", "picks": {"F": {"slug": "ella", "intro": "cora"}}},
                       {"picks": [{"slug": "ella", "intro": ""}], "drafts": []})
        self.assertEqual(sorted(calls), ["pick:Solo", "write:ella"])
        # A slug pick.json doesn't name is no pick: nothing is written.
        self.assertEqual(sorted(labels({**base, "stage": "write", "picks": {"F": "pat"}}, {"picks": [{"slug": "sam", "intro": ""}]})),
                         ["pick:Solo"])
        self.assertEqual(run({**base, "stage": "write"}), [])  # no pick, nothing written
        # Revise: a lone draft gets no company pass; a named arm nothing failed is set by a writer alone.
        lone = {"F": {"slug": "pat", "intro": None}}
        just_pat = {"picks": [{"slug": "pat", "intro": ""}], "drafts": ["pat"]}
        self.assertEqual(sorted(labels({**base, "stage": "revise", "picks": lone, "revise": {"F": {"pat": "opening: ..."}}},
                                       just_pat)),
                         ["pick:Solo", "revise:pat"])
        calls = labels({**base, "stage": "revise", "picks": lone, "variants": {"F": {"pat": "ask-meeting"}}}, just_pat)
        self.assertEqual(sorted(calls), ["arm:pat", "pick:Solo"])
        self.assertIn("variant: ask-meeting", calls["arm:pat"])
        calls = labels({**base, "stage": "revise", "picks": {"F": {"slug": "pat", "intro": "cora"}},
                        "revise": {"F": {"cora": "same-opening"}}}, {"picks": [{"slug": "pat", "intro": "cora"}],
                                                                     "drafts": ["cora", "pat"]})
        self.assertEqual(sorted(calls), ["pick:Solo", "revise-company:Solo", "revise:cora"])
        self.assertIn("one-per-application is the Lead's", calls["revise-company:Solo"])
        # Picks from pick.json carry no `intro`: it is read back, and the company pass runs (review, 2026-11-10).
        from_file = {"F": {"slug": "ella", "name": "Ella Exec", "date": "2026-11-10", "by": "owner"}}
        self.assertEqual(sorted(labels({**base, "stage": "revise", "picks": from_file, "revise": {"F": {"cora": "same-opening"}}},
                                       {"picks": [{"slug": "ella", "intro": "cora"}]})),
                         ["pick:Solo", "revise-company:Solo", "revise:cora"])
        # Only the pick's drafts are revised, and a folder with no pick waits for one: its drafts are
        # alternates, and no writer can settle one-per-application.
        self.assertEqual(sorted(labels({**base, "stage": "revise", "picks": lone, "revise": {"F": {"pat": "x", "sam": "y"}}},
                                       just_pat)),
                         ["pick:Solo", "revise:pat"])
        self.assertEqual(sorted(labels({**base, "stage": "revise", "revise": {"F": {"pat": "x", "sam": "y"}}})), ["pick:Solo"])

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_write_and_revise_take_each_pick_he_names(self):
        # They may name more than one at a company, and then each named person is a pick (owner, 2026-11-10).
        base = self.BASE
        def labels(args, resolved=None, logs=None):
            return {c["label"]: c["prompt"] for c in self._workflow(args, resolved, logs)}
        # A list of slugs carries no intros: render reads them back, and a slug pick.json doesn't name is no pick.
        calls = labels({**base, "stage": "write", "picks": {"F": ["pat", "sam", "bo"]}},
                       {"picks": [{"slug": "sam", "intro": ""}, {"slug": "pat", "intro": "ann"}]})
        self.assertEqual(sorted(calls), ["company:Solo", "pick:Solo", "write:ann", "write:pat", "write:sam"])
        self.assertIn("one of the 2 people they named here", calls["write:sam"])
        self.assertIn("Other writers draft to pat", calls["write:sam"])
        self.assertNotIn("are not yours", calls["write:sam"])
        self.assertIn("## After the introduction", calls["write:pat"])
        self.assertIn("a person the owner picked here", calls["write:ann"])
        for f in ("drafts/sam.md", "drafts/pat.md", "drafts/ann.md"):
            self.assertIn(f, calls["company:Solo"])
        self.assertIn("sam and pat are each a pick at one company", calls["company:Solo"])
        self.assertIn("ann may forward the note to pat", calls["company:Solo"])
        # targets.json's {picks, intros} is read back too; arms keep to the picks.
        two_held = {"picks": [{"slug": "sam", "intro": ""}, {"slug": "pat", "intro": ""}], "drafts": ["sam", "pat"]}
        calls = labels({**base, "stage": "write", "picks": {"F": {"picks": ["sam", "pat"], "intros": {}}},
                        "variants": {"F": {"pat": "ask-meeting", "ann": "ask-intro"}}}, two_held)
        self.assertEqual(sorted(calls), ["company:Solo", "pick:Solo", "write:pat", "write:sam"])
        self.assertIn("drafts/pat.md as `ask-meeting`", calls["company:Solo"])
        self.assertNotIn("ask-intro", calls["company:Solo"])
        # What `outreach pick` printed goes in as is, every pick under `picks`, and so does the line it
        # printed (review, 2026-11-10: passed as a string, it was taken for a slug and nothing was written).
        printed = {"folder": "F", "picks": [{"slug": "sam", "name": "Sam Roe", "intro": None},
                                            {"slug": "pat", "name": "Pat Doe", "intro": None}],
                   "pick": "sam", "name": "Sam Roe", "intro": None, "previous": []}
        for given in (printed, json.dumps(printed), [json.dumps({"slug": "sam", "name": "Sam Roe"}), "pat"]):
            logs = []
            calls = labels({**base, "stage": "write", "picks": {"F": given}},
                           {"picks": [{"slug": "sam", "intro": ""}, {"slug": "pat", "intro": ""}], "drafts": []}, logs)
            self.assertEqual(sorted(calls), ["company:Solo", "pick:Solo", "write:pat", "write:sam"], given)
            self.assertEqual(logs, [], given)
        calls = labels({**base, "stage": "write", "picks": {"F": printed}},
                       {"picks": [{"slug": "sam", "intro": ""}, {"slug": "pat", "intro": ""}], "drafts": []})
        self.assertIn("Other writers draft to Pat Doe (pat)", calls["write:sam"])
        # Revise: two picks are two drafts, so the company pass runs; a draft beside them is not revised.
        two = {"F": {"picks": ["pat", "sam"], "intros": {}}}
        calls = labels({**base, "stage": "revise", "picks": two, "revise": {"F": {"sam": "same-sentence: ...", "ann": "x"}}},
                       {"picks": [{"slug": "pat", "intro": ""}, {"slug": "sam", "intro": ""}], "drafts": ["pat", "sam"]})
        self.assertEqual(sorted(calls), ["pick:Solo", "revise-company:Solo", "revise:sam"])
        self.assertIn("drafts/pat.md, drafts/sam.md", calls["revise-company:Solo"])

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_a_pick_written_alone_is_read_with_the_folder_s_other_picks(self):
        # Review, 2026-11-10: picks {F: "omar"} at a folder whose pick.json names Nora (through
        # Dee's introduction) and Omar wrote Omar's draft and ran no company pass, so a sentence
        # Nora's draft shares passed `check <F> omar`; and revise logged Nora's failing draft as no pick.
        base = self.BASE
        def labels(args, resolved=None, logs=None):
            return {c["label"]: c["prompt"] for c in self._workflow(args, resolved, logs)}
        folder = {"picks": [{"slug": "nora", "intro": "dee", "name": "Nora N"}, {"slug": "omar", "intro": "", "name": "Omar O"}],
                  "drafts": ["dee", "nora", "omar"]}
        calls = labels({**base, "stage": "write", "picks": {"F": "omar"}}, folder)
        self.assertEqual(sorted(calls), ["company:Solo", "pick:Solo", "write:omar"])
        self.assertIn("one of the 2 people they named here", calls["write:omar"])
        self.assertIn("The drafts to Nora N (nora) are not yours: leave drafts/dee.md and drafts/nora.md as they stand",
                      calls["write:omar"])
        self.assertNotIn("Other writers draft to", calls["write:omar"])
        self.assertIn("drafts/dee.md, drafts/nora.md, drafts/omar.md", calls["company:Solo"])
        self.assertIn("Nora N (nora) and Omar O (omar) are each a pick", calls["company:Solo"])
        self.assertIn("dee may forward the note to Nora N (nora)", calls["company:Solo"])
        self.assertIn(f'outreach check "F" --ws', calls["company:Solo"])
        # Where the other picks hold no draft yet, the one written has nothing to be compared with.
        calls = labels({**base, "stage": "write", "picks": {"F": "omar"}}, {**folder, "drafts": []})
        self.assertEqual(sorted(calls), ["pick:Solo", "write:omar"])
        # Revise takes every pick pick.json names, whichever the Lead passed.
        logs = []
        calls = labels({**base, "stage": "revise", "picks": {"F": "omar"},
                        "revise": {"F": {"omar": "same-sentence: ...", "nora": "same-sentence: ..."}}}, folder, logs)
        self.assertEqual(sorted(calls), ["pick:Solo", "revise-company:Solo", "revise:nora", "revise:omar"])
        self.assertIn("drafts/dee.md, drafts/nora.md, drafts/omar.md", calls["revise-company:Solo"])
        self.assertEqual(logs, [])
        # A revise run that fails one draft alone still runs the pass when the folder holds two or more.
        calls = labels({**base, "stage": "revise", "picks": {"F": "omar"}, "revise": {"F": {"omar": "x"}}}, folder)
        self.assertEqual(sorted(calls), ["pick:Solo", "revise-company:Solo", "revise:omar"])

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_picks_that_carry_their_intros_are_still_read_back(self):
        # Review, 2026-11-10: {picks, intros} or a printed object skipped the read-back, so a stale
        # targets.json or object from before a repick drafted to someone the owner had dropped.
        base = self.BASE
        def labels(args, resolved=None, logs=None):
            return {c["label"]: c["prompt"] for c in self._workflow(args, resolved, logs)}
        folder = {"picks": [{"slug": "nora", "intro": "dee"}, {"slug": "omar", "intro": ""}], "drafts": ["dee", "nora", "omar"]}
        stale = [{"picks": ["ian"], "intros": {}}, {"pick": "ian", "intro": None},
                 {"folder": "F", "picks": [{"slug": "ian", "name": "Ian K", "intro": None}], "pick": "ian"}]
        for given in stale:
            logs = []
            self.assertEqual(sorted(labels({**base, "stage": "write", "picks": {"F": given}}, folder, logs)), ["pick:Solo"], given)
            self.assertEqual(len(logs), 1, (given, logs))
            self.assertIn("picks names ian, but pick.json names nora, omar", logs[0], given)
            self.assertIn("nothing is written to ian", logs[0])
        # Revise reads them back the same way: a stale pick's draft is not revised.
        logs = []
        calls = labels({**base, "stage": "revise", "picks": {"F": stale[0]}, "revise": {"F": {"ian": "x"}}}, folder, logs)
        self.assertEqual(sorted(calls), ["pick:Solo"])
        self.assertTrue(any("ian not revised" in x for x in logs), logs)
        # A read-back that fails writes nothing, and says so.
        logs = []
        self.assertEqual(sorted(labels({**base, "stage": "write", "picks": {"F": "nora"}}, False, logs)), ["pick:Solo"])
        self.assertIn("could not be read back", logs[0])

if __name__ == "__main__":
    unittest.main()


class FolderArgument(unittest.TestCase):
    def test_a_folder_command_without_a_folder_says_so(self):
        ws = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, ws)
        for cmd in outreach.FOLDER_COMMANDS:
            with self.assertRaises(SystemExit) as e:
                outreach.main(["--ws", ws, cmd])
            self.assertIn("name the application folder", str(e.exception))

