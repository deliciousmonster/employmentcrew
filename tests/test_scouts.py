# The scouts: the shared filter, each adapter against a synthetic response under fixtures/scouts/,
# careers-page detection against small HTML under fixtures/careers/, and the CLI's evidence file.
# No network unless EMPLOYMENTCREW_LIVE=1.
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from datetime import date
from unittest import mock

import yaml

from employmentcrew.tools.scouts import Posting, accepted, salary_top, screen, stale, words
from employmentcrew.tools.scouts import __main__ as cli
from employmentcrew.tools.scouts import company, glassdoor_mail, indeed, linkedin, mail
from employmentcrew.tools.scouts import sources
from employmentcrew.tools.scouts.sources import SOURCES, cards, expand

FIX = Path(__file__).resolve().parent / "fixtures"
TARGETS = {"title_include": ["field cto", "cto", "solutions architect"],
           "title_exclude": ["intern", "engineer ii"],
           "location": {"accept": ["remote-us", "anytown"]}}


def p(title, company="Acme", url=None, **kw):
    return Posting(title=title, company=company, url=url or f"https://x.example/{title}", **{"source": "t", **kw})


def cto(company, **kw):
    """A Field CTO posting at `company`, remote in the US, so only the rule under test acts on it."""
    return p("Field CTO", company=company, url=f"https://x.example/{company}", locations=["Remote - US"], remote=True, **kw)


class Filter(unittest.TestCase):
    def test_titles_match_as_whole_words(self):
        cto = words(["cto"])
        self.assertTrue(cto.search("Field CTO"))
        self.assertTrue(cto.search("Co-founder & CTO"))
        self.assertFalse(cto.search("Director, Solutions Engineering"))
        self.assertFalse(cto.search("CTOs Club Manager"))
        self.assertTrue(words(["field cto"]).search("Field  CTO, Americas"))
        ii = words(["engineer ii"])
        self.assertTrue(ii.search("Solutions Engineer II"))
        self.assertFalse(ii.search("Solutions Engineer III"))

    def test_screen_drops_by_title_and_exclusion(self):
        got = screen([p("Field CTO"), p("Director of Sales"), p("Solutions Architect Intern"),
                      p("Solutions Architect", company="B")], TARGETS, [])
        self.assertEqual([x.drop for x in got], ["", "title", "excluded", ""])

    def test_a_blocked_company_is_dropped_whatever_the_title(self):
        targets = {**TARGETS, "company_exclude": ["vandelay"]}
        got = screen([cto("Vandelay Ventures"), cto("Vandelay"), cto("Vandal Labs")], targets, [])
        self.assertEqual([x.drop for x in got], ["blocked", "blocked", ""])

    def test_levels_filter_apart_from_the_role(self):
        targets = {**TARGETS, "levels": ["vp", "director", "principal"], "level_implied": ["field cto", "cto"]}
        got = screen([p("Field CTO"), p("VP, Solutions Architect", company="C"), p("Solutions Architect"),
                      p("Principal Solutions Architect"), p("Director of Sales"), p("CTO", company="B")], targets, [])
        self.assertEqual([x.drop for x in got], ["", "", "level", "", "title", ""])
        self.assertEqual(screen([p("Solutions Architect")], TARGETS, [])[0].drop, "")  # no levels: any level

    def test_a_source_can_require_more_of_its_titles(self):
        targets = {**TARGETS, "title_require": {"amazon": ["principal", "director"]}}
        got = screen([p("Solutions Architect", url="https://a.example/1", source="amazon"), p("Principal Solutions Architect", source="amazon"),
                      p("Solutions Architect", company="B")], targets, [])
        self.assertEqual([x.drop for x in got], ["title", "", ""])

    def test_location_rules_flag_and_never_drop(self):
        self.assertTrue(accepted(p("x", locations=["Remote - Ogdenville, Pennsylvania"], remote=True), ["remote-us"]))
        self.assertTrue(accepted(p("x", locations=["Remote"], remote=True), ["remote-us"]))
        self.assertFalse(accepted(p("x", locations=["Remote (Canada)"], remote=True), ["remote-us"]))
        self.assertTrue(accepted(p("x", locations=["Anytown, CO"]), ["remote-us", "anytown"]))
        self.assertFalse(accepted(p("x", locations=["Hybrid", "Capital City, CA"]), ["remote-us", "anytown"]))
        got = screen([p("Field CTO", locations=["London"])], TARGETS, [])[0]
        self.assertEqual((got.drop, got.flags), ("", ["location"]))

    def test_dedupe_against_the_log_by_url_id_and_company_title(self):
        log = [{"company": "Initrode", "role": "Field CTO", "url": "https://job-boards.greenhouse.io/initrode/jobs/6225321004"},
               {"company": "Acme", "role": "Field CTO, Americas", "url": "https://jobs.lever.co/acme/abc"}]
        got = screen([
            p("Field CTO", company="Other", url="https://job-boards.greenhouse.io/initrode/jobs/6225321004/"),
            p("Field CTO", company="Other2", url="https://initrode.io/job-detail/?gh_jid=6225321004", id="6225321004"),
            p("Field CTO, Americas", company="ACME", url="https://jobs.ashbyhq.com/acme/1"),
            p("Field CTO", company="New", url="https://news.ycombinator.com/item?id=1"),
            p("Field CTO", company="New", url="https://news.ycombinator.com/item?id=2"),
            p("Field CTO", company="Newer", url="https://news.ycombinator.com/item?id=3"),
        ], TARGETS, log)
        self.assertEqual([x.drop for x in got], ["in log", "in log", "in log", "", "duplicate", ""])

    def test_dedupe_matches_spelled_out_titles_and_requisition_ids(self):
        log = [{"company": "Tyrell", "role": "VP AMER Field CTO",
                "url": "https://tyrell.wd1.myworkdayjobs.com/External/job/Dallas/Vice-President--AMER_JR-164139-1"}]
        got = screen([
            p("Vice President, AMER Field CTO", company="Tyrell", url="https://hiringcafe.com/job/abc"),
            p("Field CTO", company="Tyrell", url="https://hiringcafe.com/job/def", summary="Req JR-164139"),
            p("Field CTO, Americas", company="Tyrell", url="https://hiringcafe.com/job/ghi", summary="JR-164140"),
        ], TARGETS, log)
        self.assertEqual([x.drop for x in got], ["in log", "in log", ""])

    def test_dedupe_matches_one_company_named_two_ways(self):
        log = [{"company": "Northfield Life Insurance Company", "role": "Field CTO, Americas",
                "url": "https://job-boards.greenhouse.io/northfield/jobs/1"}]
        got = screen([
            p("Field CTO, Americas", company="Northfield Life Group", url="https://www.linkedin.com/jobs/view/2/"),
            p("Field CTO, Americas", company="Northfield Lifestyle Brands", url="https://hiringcafe.com/job/x"),
            p("Field CTO", company="Northfield Life Group", url="https://www.linkedin.com/jobs/view/3/"),
            p("Field CTO, Americas", company="Nort Inc", url="https://www.linkedin.com/jobs/view/4/"),
        ], TARGETS, log)
        self.assertEqual([x.drop for x in got], ["in log", "", "", ""])


    def test_salary_reads_the_top_of_a_usd_range(self):
        self.assertEqual(salary_top("$160K - $210K"), 210_000)
        self.assertEqual(salary_top("$264K - $379.5K"), 379_500)
        self.assertEqual(salary_top("USD 144,200-288,400"), 288_400)
        self.assertEqual(salary_top("$298,400 — $373,000"), 373_000)
        self.assertEqual(salary_top("$257K"), 257_000)
        for unreadable in ("$257", "$5", "$85/hr", "$70 - $90 per hour", "EUR 120,000 - 150,000",
                           "£90K - £110K", "INR 40,00,000", "CA$200K", "competitive", ""):
            self.assertIsNone(salary_top(unreadable), unreadable)

    def test_min_salary_drops_only_a_readable_range_below_it(self):
        targets = {**TARGETS, "min_salary": 250_000}
        got = screen([cto("A", salary="$160K - $210K"), cto("B", salary="$264K - $379.5K"),
                      cto("C", salary="$257"), cto("D", salary="$5"),
                      cto("E", salary="$90/hr"), cto("F", salary="EUR 100,000"),
                      cto("G"), cto("H", salary="USD 144,200-288,400")], targets, [])
        self.assertEqual([x.drop for x in got], ["salary", "", "", "", "", "", "", ""])

    def test_a_company_can_have_its_own_level_gate(self):
        targets = {**TARGETS, "levels": ["vp"], "level_implied": ["cto"],
                   "levels_by_company": {"globex": ["senior", "principal"], "acme": []}}
        sa = lambda company, title: p(title, company=company, url=f"https://x.example/{company}/{title}",
                                      locations=["Remote - US"], remote=True)
        got = screen([sa("GLOBEX", "Senior Solutions Architect"), sa("Globex Corp", "Solutions Architect"),
                      sa("Acme", "Solutions Architect"), sa("Initech", "Solutions Architect"),
                      sa("Initech", "VP, Solutions Architect")], targets, [])
        self.assertEqual([x.drop for x in got], ["", "level", "", "level", ""])

    def test_stale_postings_are_flagged_and_kept(self):
        today = date(2026, 6, 30)
        self.assertTrue(stale("2026-05-01", today, 30))
        self.assertFalse(stale("2026-06-15", today, 30))
        self.assertTrue(stale("Posted 30+ Days Ago", today, 30))
        self.assertFalse(stale("Posted 30+ Days Ago", today, 45))
        self.assertFalse(stale("Posted Today", today, 30))
        targets = {**TARGETS, "max_posting_age_days": 30}
        got = screen([cto("A", posted="2026-05-01"), cto("B", posted="Posted 30+ Days Ago"),
                      cto("C", posted="2026-06-29T10:00:00Z"), cto("D")], targets, [], today=today)
        self.assertEqual([(x.drop, x.flags) for x in got], [("", ["stale"]), ("", ["stale"]), ("", []), ("", [])])

    def test_a_company_already_applied_to_is_flagged(self):
        log = [{"company": "Acme, Inc.", "role": "VP Solutions", "status": "applied"},
               {"company": "Initech", "role": "Director", "status": "Tailored 2026-06-01"},
               {"company": "Globex", "role": "Head of SE", "status": "declined 2026-06-01"}]
        got = screen([cto("ACME Inc"), cto("Initech"),
                      cto("Globex"), cto("Hooli")], TARGETS, log)
        self.assertEqual([(x.drop, x.flags) for x in got], [("", ["company"]), ("", ["company"]), ("", []), ("", [])])

def fixture_get(*names):
    """A stand-in for fetch: the fixture whose name (or alias) the URL contains."""
    alias = {"hn-search": "search_by_date", "hn-thread": "/items/", "himalayas": "himalayas.app",
             "amazon": "amazon.jobs", "oracle": "oraclecloud.com", "workday-job": "/job/", "greenhouse-job": "/jobs/1000000002",
             "eightfold": "/api/apply/v2/jobs", "eightfold-pcsx": "/api/pcsx/", "apple": "jobs.apple.com"}
    data = {n: ((FIX / "scouts" / f"{n}.html").read_text() if (FIX / "scouts" / f"{n}.html").exists()
                else json.loads((FIX / "scouts" / f"{n}.json").read_text())) for n in names}
    calls = []

    def get(url, body=None, raw=False):
        calls.append((url, body))
        return next(data[n] for n in names if alias.get(n, n) in url)
    get.calls = calls
    return get


class Adapters(unittest.TestCase):
    def setUp(self):
        sources.PAUSE = 0  # no pacing against a fixture

    def one(self, source, slug, *names, queries=()):
        get = fixture_get(*(names or (source,)))
        got = SOURCES[source](slug, queries, get)
        self.assertTrue(got)
        for x in got:
            self.assertTrue(x.title and x.url.startswith("https://") and x.id and x.source == source, x)
        return got, get.calls

    def test_greenhouse(self):
        got, calls = self.one("greenhouse", "initrode")
        self.assertIn("boards-api.greenhouse.io/v1/boards/initrode/jobs?content=true", calls[0][0])
        self.assertEqual((got[0].company, got[0].url, got[0].salary, got[0].remote),
                         ("Initrode", "https://job-boards.greenhouse.io/initrode/jobs/6000034004", "$150000-165000", True))

    def test_greenhouse_places_come_from_the_offices_too(self):
        job = {"id": 1, "title": "Solutions Architect", "location": {"name": "Hybrid"},
               "offices": [{"name": "Austin, TX"}, {"name": "San Francisco, CA"}]}
        got = SOURCES["greenhouse"]("acme", (), lambda u: {"jobs": [job]})
        self.assertEqual(got[0].locations, ["Hybrid", "Austin, TX", "San Francisco, CA"])

    def test_lever(self):
        got, calls = self.one("lever", "acme")
        self.assertIn("api.lever.co/v0/postings/acme?mode=json", calls[0][0])
        self.assertEqual((got[0].salary, got[0].locations), ("USD 113,000-158,000", ["Springfield, CA"]))

    def test_ashby(self):
        got, _ = self.one("ashby", "globex")
        self.assertIn("Remote (US)", got[0].locations)
        self.assertEqual((got[0].salary, got[0].remote), ("$201.4K - $280.6K", True))  # hybrid, with a Remote (US) place
        nyc = {"title": "Engineer", "id": "1", "jobUrl": "https://jobs.ashbyhq.com/acme/1", "location": "New York, NY",
               "workplaceType": "Hybrid", "isRemote": True}
        self.assertFalse(SOURCES["ashby"]("acme", (), lambda u: {"jobs": [nyc]})[0].remote)

    def test_smartrecruiters(self):
        got, _ = self.one("smartrecruiters", "Globex")
        self.assertEqual(got[0].url, "https://jobs.smartrecruiters.com/Globex/744000000093019")
        self.assertEqual(got[0].locations, ["Springfield, CALIFORNIA, United States"])

    def test_workable(self):
        got, _ = self.one("workable", "initech")
        self.assertEqual((got[0].company, got[0].id, got[0].remote), ("Initech", "1A00000001", True))

    def test_workday_posts_each_query(self):
        got, calls = self.one("workday", "initech.wd5/InitechExternalCareerSite", queries=["solutions architect"])
        self.assertEqual(calls[0], ("https://initech.wd5.myworkdayjobs.com/wday/cxs/initech/InitechExternalCareerSite/jobs",
                                    {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": "solutions architect"}))
        self.assertEqual((got[0].id, got[0].url), ("JR1000086", "https://initech.wd5.myworkdayjobs.com/InitechExternalCareerSite/job/Taiwan-Ogdenville/Solutions-Architect_JR1000086"))

    def test_amazon_defaults_to_aws(self):
        got, calls = self.one("amazon", None, queries=["principal solutions architect"])
        self.assertIn("business_category%5B%5D=amazon-web-services", calls[0][0])
        self.assertIn("base_query=principal%20solutions%20architect", calls[0][0])
        self.assertEqual((got[0].id, got[0].locations, got[0].posted, got[0].url),
                         ("10000207", ["Springfield, Texas, USA"], "2026-08-07",
                          "https://www.amazon.jobs/en/jobs/10000207/principal-solutions-architect-widgets-gadgets"))

    def test_eightfold_pages_by_ten_and_names_the_company_from_its_domain(self):
        got, calls = self.one("eightfold", "explore.jobs.globex.net/globex.com", queries=["solutions architect"])
        self.assertEqual(calls[0][0], "https://explore.jobs.globex.net/api/apply/v2/jobs?domain=globex.com"
                                      "&query=solutions%20architect&start=0&num=10&location=United%20States")
        self.assertEqual(len(calls), 1)  # two of twelve in the fixture: short page, stop
        self.assertEqual((got[0].company, got[0].id, got[0].url, got[0].posted, got[0].remote),
                         ("Globex", "790000001516", "https://explore.jobs.globex.net/careers/job/790000001516", "2026-08-13", False))
        self.assertEqual(got[0].locations, ["Shelbyville, California, United States of America",
                                            "Capital City, California, United States of America"])

    def test_eightfold_pcsx_reads_hoolis_wrapped_response(self):
        got, calls = self.one("eightfold", "apply.careers.hooli.com/hooli.com/pcsx", "eightfold-pcsx", queries=["cto"])
        self.assertTrue(calls[0][0].startswith("https://apply.careers.hooli.com/api/pcsx/search?domain=hooli.com&query=cto&start=0"))
        self.assertEqual((got[0].company, got[0].url, got[0].locations[0][:14]),
                         ("Hooli", "https://apply.careers.hooli.com/careers/job/1970000000041740", "United States,"))
        self.assertTrue(got[0].posted.startswith("20"), got[0].posted)

    def test_apple_reads_the_search_page_hydration_data(self):
        got, calls = self.one("apple", None, queries=["solutions architect"])
        self.assertEqual(calls[0][0], "https://jobs.apple.com/en-us/search?search=solutions%20architect&location=united-states-USA&page=1")
        self.assertEqual(len(calls), 1)
        self.assertEqual((got[0].company, got[0].id, got[0].title, got[0].posted, got[0].locations),
                         ("Apple", "100000158", "US - Widget Specialist: Seasonal, Part-time", "2026-10-26", ["United States, USA"]))
        self.assertEqual((got[1].url, got[1].locations),
                         ("https://jobs.apple.com/en-us/details/200000232/sprocket-design-and-integration-engineer", ["Springfield, USA"]))

    def test_oracle_defaults_to_oracles_own_site(self):
        got, calls = self.one("oracle", None, queries=["solutions architect"])
        self.assertIn("eeho.fa.us2.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions", calls[0][0])
        self.assertIn('siteNumber=CX_45001', calls[0][0])
        self.assertEqual((got[0].company, got[0].locations, got[0].url),
                         ("Oracle", ["OGDENVILLE, JALISCO, Mexico", "Mexico"],
                          "https://eeho.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_45001/job/300720"))

    def test_oracle_customer_board_takes_a_company_name(self):
        got, calls = self.one("oracle", "fa-extu-saasfaprod1.fa.ocs/CX_1/Acme", queries=["cto"])
        self.assertIn("fa-extu-saasfaprod1.fa.ocs.oraclecloud.com/hcmRestApi", calls[0][0])
        self.assertIn("siteNumber=CX_1", calls[0][0])
        self.assertEqual(got[0].company, "Acme")
        self.assertIn("/sites/CX_1/job/", got[0].url)

    def test_himalayas(self):
        got, calls = self.one("himalayas", None, queries=["solutions architect"])
        self.assertIn("q=solutions%20architect", calls[0][0])
        self.assertEqual(got[1].locations, ["Remote, United Kingdom"])

    def test_hn_reads_the_newest_hiring_thread_first_lines(self):
        got, calls = self.one("hn", None, "hn-search", "hn-thread")
        self.assertIn("/items/40000069", calls[1][0])
        initech = next(x for x in got if x.company == "Initech Labs")
        self.assertEqual((initech.title, initech.locations, initech.salary, initech.remote),
                         ("Senior SWE, R&D Engineer, Intelligence Engineer", ["REMOTE (US Timezones)"], "$150k to $210k", True))
        self.assertIn("Remote US", next(x for x in got if x.company == "Acme Learn").locations)

    def test_hn_reads_roles_from_the_body_when_the_first_line_has_none(self):
        got, _ = self.one("hn", None, "hn-search", "hn-thread")
        for x in got:
            self.assertNotIn("http", x.title)
            self.assertLessEqual(x.title.count(" | "), 9)

    def test_expand_reads_a_hidden_place_list(self):
        wd = Posting("Solutions Architect", "Initech", "https://initech.wd5.myworkdayjobs.com/InitechExternalCareerSite"
                     "/job/Australia-Shelbyville/Solutions-Architect_JR1000325", "workday", locations=["2 Locations"])
        get = fixture_get("workday-job")
        expand(wd, get)
        self.assertEqual(get.calls[0][0], "https://initech.wd5.myworkdayjobs.com/wday/cxs/initech/InitechExternalCareerSite"
                                          "/job/Australia-Shelbyville/Solutions-Architect_JR1000325")
        self.assertEqual((wd.locations, wd.remote), (["Australia, Shelbyville", "Australia, Remote"], True))
        gh = cards([json.loads(l) for l in (FIX / "scouts/mygreenhouse.jsonl").read_text().splitlines()])[1]
        expand(gh, fixture_get("greenhouse-job"))
        self.assertEqual(gh.locations, ["Remote", "Ogdenville, PA", "North Haverbrook, WI", "United States", "Example Labs HQ"])
        listed = Posting("Field CTO", "Acme", "https://jobs.lever.co/acme/1", "lever", locations=["Anytown, CO"])
        self.assertIs(expand(listed, get=None), listed)

    def test_screen_expands_before_judging_location(self):
        wd = Posting("Solutions Architect", "Initech", "https://x.wd5.myworkdayjobs.com/S/job/1", "workday", locations=["2 Locations"])
        def fill(p):
            p.locations, p.remote = ["US, Remote", "US, CA, Capital City"], True
        screen([wd], {**TARGETS, "title_include": ["solutions architect"]}, [], expand=fill)
        self.assertEqual(wd.flags, [])

    def test_mygreenhouse_cards_from_the_page(self):
        rows = [json.loads(l) for l in (FIX / "scouts/mygreenhouse.jsonl").read_text().splitlines()]
        got = cards(rows)
        self.assertEqual([x.drop for x in got], ["applied", "applied", "", "", ""])
        self.assertEqual((got[3].company, got[3].locations, got[3].posted, got[3].url),
                         ("Wayne", ["Hybrid", "Capital City, CA"], "1 month ago", "https://job-boards.greenhouse.io/wayne/jobs/5000000004"))
        self.assertEqual(got[4].salary, "$222,000 - $290,000")

    def test_mygreenhouse_cards_joined_with_pipes_and_an_initial(self):
        # A dump that joined the card's lines with " | " (and kept the one-letter logo stand-in) still parses.
        rows = [{"href": "https://my.greenhouse.io/jobs/wayne/5000000004",
                 "text": "M | Field CTO | Wayne | Hybrid | Capital City, CA | Posted · 1 month ago"}]
        got = cards(rows)[0]
        self.assertEqual((got.title, got.company, got.locations, got.posted), ("Field CTO", "Wayne", ["Hybrid", "Capital City, CA"], "1 month ago"))

    def test_read_dump_reads_every_slice_in_one_file(self):
        # 2026-11-04: a file holding two CARDSDUMP...CARDSEND slices gave only the first slice's cards
        a, b = {"title": "Field CTO", "url": "https://x/1"}, {"title": "VP Solutions", "url": "https://x/2"}
        text = f"CARDSDUMP {json.dumps(a)} CARDSEND PAD PAD\n[get_page_text]\nCARDSDUMP {json.dumps(b)} CARDSEND"
        self.assertEqual(cli.read_dump(text), [a, b])

    def test_read_dump_takes_a_persisted_tool_result(self):
        lines = (FIX / "scouts/mygreenhouse.jsonl").read_text().splitlines()
        # The page dump read back through get_page_text, saved by Claude Code as a tool-result JSON file;
        # the dump's newlines folded to spaces, markers around it.
        saved = json.dumps([{"type": "text", "text": "[javascript_tool] 5"},
                            {"type": "text", "text": "[get_page_text] Title: MyGreenhouse\n---\nGHDUMP " + " ".join(lines) + " GHEND"}])
        self.assertEqual(cli.read_dump(saved), [json.loads(l) for l in lines])
        self.assertEqual(cli.read_dump("\n".join(lines)), [json.loads(l) for l in lines])  # plain JSON lines too
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "dump.json"
            f.write_text(saved)
            self.assertEqual(len(cli.read_dump([f])), len(lines))


class Careers(unittest.TestCase):
    def test_detect_each_board(self):
        for markup, want in [
            ('<a href="https://job-boards.greenhouse.io/acme/jobs/1">', ("greenhouse", "acme")),
            ('<iframe src="https://boards.greenhouse.io/embed/job_board?for=acme&amp;b=x">', ("greenhouse", "acme")),
            ('<a href="https://jobs.lever.co/acme-co/1f2e">', ("lever", "acme-co")),
            ('<a href="https://jobs.ashbyhq.com/acme">', ("ashby", "acme")),
            ('<a href="https://acme.wd1.myworkdayjobs.com/en-US/External">', ("workday", "acme.wd1/External")),
            ('<a href="https://eeho.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_45001/jobs">',
             ("oracle", "eeho.fa.us2/CX_45001")),
            ('<a href="https://jobs.smartrecruiters.com/AcmeInc">', ("smartrecruiters", "AcmeInc")),
            ('<a href="https://apply.workable.com/acme/">', ("workable", "acme")),
            ("<p>no board here</p>", None)]:
            self.assertEqual(company.detect(markup), want, markup)
        self.assertEqual(company.detect((FIX / "careers/careers-embed.html").read_text()), ("greenhouse", "acmeco"))
        self.assertEqual(company.detect((FIX / "careers/careers-workday.html").read_text()),
                         ("workday", "acme.wd5/AcmeExternalCareerSite"))

    def pages(self, site, probe=None):
        def get(url):
            if url not in site:
                raise OSError(404)
            return (FIX / "careers" / site[url]).read_text()
        return company.find("https://acme.example", get, probe or mock.Mock(side_effect=OSError(404)))

    def test_follows_the_homepage_careers_link_and_never_linkedin(self):
        got = self.pages({"https://acme.example": "home.html", "https://acme.example/company/careers": "careers-embed.html"})
        self.assertEqual(got, {"careers_url": "https://acme.example/company/careers", "board": "greenhouse:acmeco", "found": "page"})
        self.assertNotIn("linkedin", " ".join(company.careers_links((FIX / "careers/home.html").read_text(), "https://acme.example")))

    def test_falls_back_to_slash_careers_then_a_board_named_for_the_domain(self):
        site = {"https://acme.example": "home.html", "https://acme.example/careers": "careers-script.html"}
        got = self.pages(site)
        self.assertEqual(got, {"careers_url": "https://acme.example/careers", "board": None, "found": None})
        probe = mock.Mock(side_effect=[OSError(404), [{"id": "x"}]])
        got = self.pages(site, probe)
        self.assertEqual((got["board"], got["found"]), ("lever:acme", "name"))
        self.assertIn("api.lever.co/v0/postings/acme", probe.call_args[0][0])

    def test_a_board_url_needs_no_fetch(self):
        self.assertEqual(company.find("https://jobs.lever.co/acme", get=None)["board"], "lever:acme")


class Command(unittest.TestCase):
    def test_filter_reads_browser_cards_and_saves_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "applications").mkdir(parents=True)
            (ws / "state").mkdir()
            (ws / "state/targets.yaml").write_text(json.dumps(TARGETS))
            (ws / "applications/log.json").write_text(json.dumps([{"company": "Wayne", "role": "Field CTO", "url": "-"}]))
            out, err = io.StringIO(), io.StringIO()
            stdin = io.StringIO((FIX / "scouts/mygreenhouse.jsonl").read_text())
            with mock.patch("sys.stdin", stdin), mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
                cli.main(["filter", "mygreenhouse", "--ws", tmp])
            kept = [json.loads(l) for l in out.getvalue().splitlines()]
            self.assertEqual([k["company"] for k in kept], ["Stark"])
            self.assertEqual(kept[0]["flags"], ["location"])
            self.assertIn("5 read, 1 kept", err.getvalue())
            evidence = list(ws.glob("evidence/*/mygreenhouse.jsonl"))
            self.assertEqual(len(evidence[0].read_text().splitlines()), 5)


class LinkedInAlerts(unittest.TestCase):
    """fixtures/scouts/linkedin-alert.txt: a synthetic alert in the markdown-linked layout."""
    ALERT = FIX / "scouts/linkedin-alert.txt"

    def test_jobs_from_plain_text_and_linked_titles_once_each(self):
        jobs = linkedin.alerts(linkedin.bodies_of(self.ALERT))
        self.assertEqual([(j.id, j.title, j.company) for j in jobs],
                         [("4123456789", "Field CTO", "Acme Data"),
                          ("4123456790", "Head of Solutions Engineering", "Northwind Labs"),
                          ("4123456791", "VP, Field Engineering", "Contoso")])
        self.assertEqual(jobs[0].url, "https://www.linkedin.com/jobs/view/4123456789/")
        self.assertEqual((jobs[0].salary, jobs[0].remote, jobs[0].flags), ("$280K-$340K", True, ["easy-apply"]))
        self.assertEqual((jobs[1].locations, jobs[1].flags), (["Anytown, CO (Hybrid)"], []))
        self.assertEqual(jobs[2].locations, ["New York, NY (On-site)"])

    def test_bodies_from_jsonl_and_a_persisted_get_message(self):
        body = self.ALERT.read_text()
        jsonl = json.dumps({"id": "m1", "body": body}) + "\n" + json.dumps({"id": "m2", "body": "nothing"}) + "\n"
        self.assertEqual(linkedin.bodies_of(jsonl), [body, "nothing"])
        persisted = json.dumps([{"type": "text", "text": json.dumps({"id": "m1", "plaintext_body": body})}])
        self.assertEqual(linkedin.bodies_of(persisted), [body])
        self.assertEqual(linkedin.bodies_of("plain"), ["plain"])

    def test_elsewhere_flags_also_or_linkedin_only(self):
        jobs = linkedin.alerts(linkedin.bodies_of(self.ALERT))
        with tempfile.TemporaryDirectory() as tmp:
            day = Path(tmp) / "evidence" / f"{date.today():%Y-%m-%d}"
            day.mkdir(parents=True)
            (day / "mygreenhouse.jsonl").write_text(json.dumps(
                {"title": "Field CTO", "company": "Acme Data", "source": "mygreenhouse", "drop": "location"}) + "\n")
            (day / "linkedin.jsonl").write_text(json.dumps({"title": "VP, Field Engineering", "company": "Contoso"}) + "\n")
            board = lambda c: ("ashby", [p("Head of Solutions Engineering", company="Northwind Labs")]) \
                if c == "Northwind Labs" else None
            linkedin.elsewhere(Path(tmp), jobs, read_board=board)
        self.assertEqual([j.flags for j in jobs],
                         [["easy-apply", "also mygreenhouse"], ["also ashby"], ["linkedin-only"]])

    def test_board_reader_uses_the_catalog_then_a_guess(self):
        cat = {"companies": {"acme": {"name": "Acme Data", "board": "greenhouse:acme"}}}
        calls = []
        sources_ = {"greenhouse": lambda slug, q: calls.append(slug) or [], "ashby": lambda slug, q: calls.append(slug) or []}
        read = linkedin.board_reader(cat, [], sources_, probe=lambda name: ("ashby", name) if name == "northwind" else None)
        self.assertEqual(read("Acme Data"), ("greenhouse", []))
        self.assertEqual(read("Northwind Labs"), ("ashby", []))
        self.assertIsNone(read("Nobody Inc"))
        self.assertEqual(calls, ["acme", "northwind"])

    def test_filter_linkedin_saves_evidence_and_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "applications").mkdir(parents=True)
            (ws / "state").mkdir()
            (ws / "state/targets.yaml").write_text(json.dumps({**TARGETS, "title_include": ["field cto", "solutions engineering"]}))
            (ws / "applications/log.json").write_text("[]")
            out, err = io.StringIO(), io.StringIO()
            with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err), \
                    mock.patch.object(company, "guess", return_value=None), \
                    mock.patch.object(linkedin, "board_reader", return_value=lambda c: None):
                cli.main(["filter", "linkedin", str(self.ALERT), "--ws", tmp])
            kept = [json.loads(l) for l in out.getvalue().splitlines()]
            self.assertEqual([(k["company"], k["flags"]) for k in kept],
                             [("Acme Data", ["easy-apply", "linkedin-only"]),
                              ("Northwind Labs", ["linkedin-only"])])
            self.assertIn("linkedin: 3 read, 2 kept", err.getvalue())
            self.assertEqual(len(next(ws.glob("evidence/*/linkedin.jsonl")).read_text().splitlines()), 3)


class LinkedInRealAlert(unittest.TestCase):
    """fixtures/scouts/linkedin-alert-2026-10-29.txt: a plain-text alert, synthetic in the recorded shape."""

    def test_markers_never_become_places_and_the_footer_is_no_job(self):
        jobs = linkedin.alerts(linkedin.bodies_of(FIX / "scouts/linkedin-alert-2026-10-29.txt"))
        self.assertEqual([(j.id, j.title, j.company, j.locations) for j in jobs],
                         [("4400000001", "Head of Widget Architecture", "Globex Investors", ["Anytown, CO"]),
                          ("4400000002", "Director, Global Widget Engineering", "Initrode Guard", ["Shelbyville, WA"]),
                          ("4400000003", "Senior Manager, Widget Engineer (FSI)", "Hooli Desk", ["Ogdenville, UT"])])


    def test_a_pay_suffix_in_the_title_leaves_title_company_and_place_in_place(self):
        # 2026-10-30: "Forward Deployed Engineer (up to $260k)" came out as title "Dex", company
        # "United States", because a line with pay in it was dropped whole
        body = ("Your job alert for Forward Deployed Engineering in United States\n30+ new jobs match your preferences.\n\n"
                "Founding Engineer (up to $260k)\nNorthwind Robotics\nUnited States\nTop applicant\n"
                "View job: https://www.linkedin.com/comm/jobs/view/4999999901/\n\n" + "-" * 57 + "\n\n"
                "Staff Engineer\nContoso\nShelbyville, WA\nFast growing\n"
                "View job: https://www.linkedin.com/comm/jobs/view/4999999902/\n")
        jobs = linkedin.alerts([body])
        self.assertEqual([(j.title, j.company, j.locations, j.salary) for j in jobs],
                         [("Founding Engineer", "Northwind Robotics", ["United States"], "up to $260k"),
                          ("Staff Engineer", "Contoso", ["Shelbyville, WA"], "")])

    def test_a_markdown_rule_between_alerts_is_never_a_title(self):
        # 2026-11-09: alert bodies joined with "---" put the rule above each card, and 64 cards came
        # out titled "---", which then hid the real cards as duplicates
        body = ("---\nField CTO\nNorthwind Data\nRemote\n"
                "View job: https://www.linkedin.com/comm/jobs/view/4999999903/\n---\n"
                "Head of Solutions\nContoso\nAnytown, CO\n"
                "View job: https://www.linkedin.com/comm/jobs/view/4999999904/\n")
        jobs = linkedin.alerts([body])
        self.assertEqual([(j.title, j.company) for j in jobs],
                         [("Field CTO", "Northwind Data"), ("Head of Solutions", "Contoso")])


class IndeedMail(unittest.TestCase):
    """fixtures/scouts/indeed-mail.jsonl: a job match (with its HTML part) and a digest, synthetic."""
    MAIL = FIX / "scouts/indeed-mail.jsonl"

    def test_job_match_takes_the_job_key_and_the_description_preview(self):
        match, = indeed.alerts(mail.messages_of(self.MAIL)[:1])
        self.assertEqual((match.title, match.company, match.locations, match.remote),
                         ("Senior Engineering Manager - Widget Platform, Gadget Platform", "Globex", ["Remote"], True))
        self.assertEqual((match.id, match.url), ("0000aaaa1111bbbb", "https://www.indeed.com/viewjob?jk=0000aaaa1111bbbb"))
        self.assertEqual(match.salary, "$176,000 - $195,000 a year")
        self.assertTrue(match.summary.startswith("At Globex, our mission is to make widgets for the world."))
        self.assertNotIn("Learn more", match.summary)

    def test_job_match_without_html_falls_back_to_the_note(self):
        m = dict(mail.messages_of(self.MAIL)[0], html="")
        match, = indeed.alerts([m])
        self.assertIn("strong match", match.summary)

    def test_digest_reads_each_block_from_its_link(self):
        jobs = indeed.alerts(mail.messages_of(self.MAIL)[1:])
        self.assertEqual([(j.title, j.company, j.locations, j.flags) for j in jobs],
                         [("Head of Technology", "Vandelay Industries", ["Remote"], ["easy-apply"]),
                          ("Technical Fellow - Widget Integration (ATS / HRIS / Enterprise)", "Globex", ["Remote"], ["easy-apply"])])
        self.assertEqual(jobs[0].salary, "$100 - $165 an hour")
        self.assertIsNone(salary_top(jobs[0].salary))  # hourly: never a reason to drop
        self.assertEqual(jobs[0].id, "indeed-aaaa000000000001")
        self.assertTrue(jobs[1].summary.startswith("You'll own architectural direction"))

    def test_cts_links_decode_and_others_do_not(self):
        self.assertEqual(mail.cts_target("https://www.indeed.com/viewjob?jk=1"), "")
        self.assertEqual(mail.cts_target("https://cts.indeed.com/v3/not-gzip/sig"), "")


class GlassdoorMail(unittest.TestCase):
    """fixtures/scouts/glassdoor-mail.jsonl: a job-match mail and a job-activity mail, synthetic."""
    MAIL = FIX / "scouts/glassdoor-mail.jsonl"

    def test_cards_from_both_templates(self):
        jobs = glassdoor_mail.alerts(mail.messages_of(self.MAIL))
        self.assertEqual([(j.id, j.title, j.company, j.locations, j.flags) for j in jobs],
                         [("1010000000004", "Chief Technology Officer", "Initech", ["Anytown, CO"], []),
                          ("1010000000005", "Director, Widget Partnerships and Government Relations",
                           "Springfield Schools", ["Capital City, HI"], ["viewed"]),
                          ("1010000000006", "Technical Co-founder (CTO)", "Vandelay Ventures", ["Remote"], ["viewed"])])
        self.assertEqual(jobs[0].url, "https://www.glassdoor.com/job-listing/j?jl=1010000000004")
        self.assertEqual(salary_top(jobs[0].salary), 290_000)

    def test_more_names_the_matches_the_mail_does_not_list(self):
        self.assertEqual(glassdoor_mail.more(mail.messages_of(self.MAIL)),
                         [{"id": "m-match", "count": 7, "listed": 1, "url": "https://www.glassdoor.com/recruiter/link/matches",
                           "companies": ["Initech", "Umbrella Innovations (MD)", "Soylent"]}])

    def test_filter_prints_the_matches_link_as_a_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "applications").mkdir(parents=True)
            (ws / "state").mkdir()
            (ws / "state/targets.yaml").write_text(json.dumps(TARGETS))
            (ws / "applications/log.json").write_text("[]")
            out, err = io.StringIO(), io.StringIO()
            with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
                cli.main(["filter", "glassdoor-alerts", str(self.MAIL), "--ws", tmp])
            self.assertIn('"count": 7', err.getvalue() + out.getvalue())
            self.assertIn("glassdoor-alerts: 3 read", err.getvalue())
            self.assertTrue(next(ws.glob("evidence/*/glassdoor-alerts.jsonl")).exists())


class GlassdoorJobsForYou(unittest.TestCase):
    """fixtures/scouts/glassdoor-jobs-for-you.jsonl: the plain-text Jobs-for-you mail, synthetic,
    each card one `<label>: <url>` line with its cells run together."""
    MAIL = FIX / "scouts/glassdoor-jobs-for-you.jsonl"

    def test_cards_split_from_run_together_cells(self):
        jobs = glassdoor_mail.alerts(mail.messages_of(self.MAIL))
        self.assertEqual([(j.id, j.title, j.company, j.locations, j.remote) for j in jobs],
                         [("1010000000001", "Widget Consultants & Officers (Widget Officer, Manager Level, "
                           "or Director Level)", "Acme Knowledge Group", ["Remote"], True),
                          ("1010000000002", "Senior Software Engineer", "Initrode Staffing", ["Anytown, CO"], False),
                          ("1010000000003", "VP Divisional Widget Cycle Officer MSD", "Hooli Corporate",
                           ["Shelbyville, CO"], False)])
        self.assertEqual([j.url for j in jobs], [f"https://www.glassdoor.com/job-listing/j?jl={j.id}" for j in jobs])
        self.assertEqual([j.salary for j in jobs], ["", "", "$234K - $340K (Employer est.)"])
        self.assertEqual(salary_top(jobs[2].salary), 340_000)
        self.assertEqual([j.posted for j in jobs], ["2026-10-28", "2026-10-30", "2026-11-02"])

    def test_split_cuts_at_rating_known_name_and_city_join(self):
        split = glassdoor_mail._split_card
        self.assertEqual(split("Soylent Therapeutics\xa04.4 ★Senior Director, Information TechnologySouth Shelbyville, "
                               "CA$250K - $310K (Employer est.)Easy Apply", []),
                         {"company": "Soylent Therapeutics", "title": "Senior Director, Information Technology",
                          "place": "South Shelbyville, CA", "pay": "$250K - $310K (Employer est.)", "age": None})
        self.assertEqual(split("GlobexStaff EngineerOgdenville, TX", ["Globex"])["company"], "Globex")
        self.assertEqual(split("GlobexStaff EngineerOgdenville, TX", ["Globex"])["place"], "Ogdenville, TX")
        self.assertIsNone(split("See more", []))


class GlassdoorSuperMatch(unittest.TestCase):
    """info@glassdoor.com's superMatch mail, one cell a line and the link in angle brackets, and the
    title-first cards (`| Title |Company - Place|`), both read 0 or swapped before 2026-11-03."""

    def setUp(self):
        by = {m["id"]: m for m in mail.messages_of(FIX / "scouts/glassdoor-supermatch.jsonl")}
        self.msgs = [by["1a00000000000002"], by["1a00000000000003"], by["1a00000000000001"]]

    def test_supermatch_card_and_its_more_link(self):
        for m in self.msgs[:2]:
            (job,) = glassdoor_mail.alerts([m])
            self.assertEqual((job.company, job.title, job.locations, job.id),
                             ("Initech", "Chief Technology Officer", ["Anytown, CO"], "1010000000004"))
            self.assertTrue(job.salary.startswith("$210K"))
            (more,) = glassdoor_mail.more([m])
            self.assertEqual((more["listed"], more["companies"][:2]), (1, ["Initech", "Umbrella Innovations (MD)"]))
        self.assertEqual([glassdoor_mail.more([m])[0]["count"] for m in self.msgs[:2]], [5, 4])

    def test_title_first_cards(self):
        jobs = glassdoor_mail.alerts(self.msgs[2:])
        self.assertEqual([(j.company, j.title, j.locations) for j in jobs],
                         [("Initrode Credit", "Distinguished Widget Engineer", ["Capital City, CA"]),
                          ("Globex Global Group", "Chief Information Officer", ["Ogdenville, NJ"])])


class SameDayRerun(unittest.TestCase):
    """A second run on the same day adds to the day's evidence file; it never replaces it (2026-10-29:
    a second LinkedIn alert run left 27 cards and lost the first run's 17)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        (self.ws / "applications").mkdir(parents=True)
        (self.ws / "state").mkdir()
        (self.ws / "state/targets.yaml").write_text(json.dumps(TARGETS))
        (self.ws / "applications/log.json").write_text("[]")

    def tearDown(self):
        self.tmp.cleanup()

    def run_filter(self, *args):
        return self.run_err(*args)[0]

    def rows(self, name):
        return [json.loads(l) for l in next(self.ws.glob(f"evidence/*/{name}.jsonl")).read_text().splitlines()]

    def mail_file(self, name, line):
        f = self.ws / name
        f.write_text(line + "\n")
        return str(f)

    def test_linkedin_twice_keeps_both_runs_cards(self):
        first = linkedin.alerts(linkedin.bodies_of(FIX / "scouts/linkedin-alert.txt"))
        second = linkedin.alerts(linkedin.bodies_of(FIX / "scouts/linkedin-alert-2026-10-29.txt"))
        self.run_filter("linkedin", str(FIX / "scouts/linkedin-alert.txt"))
        self.run_filter("linkedin", str(FIX / "scouts/linkedin-alert-2026-10-29.txt"))
        rows = self.rows("linkedin")
        self.assertEqual([r["id"] for r in rows], [j.id for j in first] + [j.id for j in second])
        self.assertEqual([r["pass"] for r in rows], [1] * len(first) + [2] * len(second))

    def test_a_card_read_again_keeps_its_first_record(self):
        self.run_filter("linkedin", str(FIX / "scouts/linkedin-alert.txt"))
        before = self.rows("linkedin")
        both = self.mail_file("both.jsonl", "\n".join(json.dumps({"id": i, "body": (FIX / f).read_text()}) for i, f in
                              (("m1", "scouts/linkedin-alert.txt"), ("m2", "scouts/linkedin-alert-2026-10-29.txt"))))
        self.run_filter("linkedin", both)
        rows = self.rows("linkedin")
        self.assertEqual(rows[:len(before)], before)  # first-seen records untouched, still pass 1
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        self.assertTrue(all(r["pass"] == 2 for r in rows[len(before):]))

    def test_indeed_and_glassdoor_mail_twice_keep_both_runs(self):
        for source, reader, fixture in (("indeed", indeed, "indeed-mail.jsonl"),
                                        ("glassdoor-alerts", glassdoor_mail, "glassdoor-mail.jsonl")):
            one, two = (FIX / "scouts" / fixture).read_text().splitlines()
            self.run_filter(source, self.mail_file(f"{source}-1.jsonl", one))
            first = self.rows(source)
            self.run_filter(source, self.mail_file(f"{source}-2.jsonl", two))
            rows = self.rows(source)
            self.assertTrue(first, source)
            self.assertEqual(rows[:len(first)], first, source)
            self.assertEqual(len(rows), len(reader.alerts(mail.messages_of(one + "\n" + two))), source)
            self.assertEqual({r["pass"] for r in first}, {1}, source)
            self.assertEqual({r["pass"] for r in rows[len(first):]}, {2}, source)

    def run_err(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err), \
                mock.patch.object(company, "guess", return_value=None), \
                mock.patch.object(linkedin, "board_reader", return_value=lambda c: None):
            cli.main(["filter", *args, "--ws", str(self.ws)])
        return [json.loads(l) for l in out.getvalue().splitlines()], err.getvalue()

    def both_alerts(self):
        return self.mail_file("both.jsonl", "\n".join(json.dumps({"id": i, "body": (FIX / f).read_text()}) for i, f in
                              (("m1", "scouts/linkedin-alert.txt"), ("m2", "scouts/linkedin-alert-2026-10-29.txt"))))

    def titles(self, *include):
        (self.ws / "state/targets.yaml").write_text(json.dumps({**TARGETS, "title_include": list(include)}))

    def test_a_second_pass_prints_only_new_cards(self):
        self.titles("field cto", "widget architecture")
        first, _ = self.run_err("linkedin", str(FIX / "scouts/linkedin-alert.txt"))
        second, err = self.run_err("linkedin", self.both_alerts())  # the first alert again, and a new one
        self.assertEqual([k["id"] for k in first], ["4123456789"])
        self.assertEqual([k["id"] for k in second], ["4400000001"])
        self.assertIn("seen pass 1 1", err)
        self.assertEqual([(r["id"], r["pass"]) for r in self.rows("linkedin") if not r["drop"]],
                         [("4123456789", 1), ("4400000001", 2)])

    def test_rescore_prints_the_earlier_pass_cards_again(self):
        self.titles("field cto")
        first, _ = self.run_err("linkedin", str(FIX / "scouts/linkedin-alert.txt"))
        again, _ = self.run_err("linkedin", str(FIX / "scouts/linkedin-alert.txt"))
        rescored, _ = self.run_err("linkedin", str(FIX / "scouts/linkedin-alert.txt"), "--rescore")
        self.assertEqual(([k["id"] for k in first], again), (["4123456789"], []))
        self.assertEqual([k["id"] for k in rescored], ["4123456789"])
        self.assertEqual(len(self.rows("linkedin")), 3)  # nothing written twice

    def test_dropped_then_kept_prints_and_is_recorded(self):
        self.titles("field cto")
        self.run_err("linkedin", str(FIX / "scouts/linkedin-alert.txt"))
        self.titles("field cto", "solutions engineering")
        second, _ = self.run_err("linkedin", str(FIX / "scouts/linkedin-alert.txt"))
        self.assertEqual([k["id"] for k in second], ["4123456790"])
        last = self.rows("linkedin")[-1]
        self.assertEqual((last["id"], last["drop"], last["pass"]), ("4123456790", "", 2))

    def test_mail_read_is_filed_under_the_run_day(self):
        # 2026-10-30: that day's alert mail was appended by hand to evidence/2026-10-29/linkedin-mail.jsonl;
        # the filter now files the messages it read under the run day, merged by message id
        yesterday = self.ws / "evidence" / f"{date.fromordinal(date.today().toordinal() - 1):%Y-%m-%d}"
        yesterday.mkdir(parents=True)
        old = yesterday / "linkedin-mail.jsonl"
        old.write_text(json.dumps({"id": "m1", "date": "", "subject": "", "body": (FIX / "scouts/linkedin-alert.txt").read_text()}) + "\n")
        self.run_filter("linkedin", str(old))
        self.run_filter("linkedin", self.both_alerts())
        today = self.ws / "evidence" / f"{date.today():%Y-%m-%d}"
        self.assertEqual([json.loads(l)["id"] for l in (today / "linkedin-mail.jsonl").read_text().splitlines()], ["m1", "m2"])
        self.assertEqual(len(old.read_text().splitlines()), 1)  # an earlier day's file is never written
        for source, fixture in (("indeed", "indeed-mail.jsonl"), ("glassdoor-alerts", "glassdoor-mail.jsonl")):
            self.run_filter(source, str(FIX / "scouts" / fixture))
            ids = [json.loads(l)["id"] for l in (today / f"{source}-mail.jsonl").read_text().splitlines()]
            self.assertEqual(ids, [m["id"] for m in mail.messages_of(FIX / "scouts" / fixture)], source)

    def test_earlier_passes_still_count_as_seen_the_next_day(self):
        self.run_filter("linkedin", str(FIX / "scouts/linkedin-alert.txt"))
        self.run_filter("linkedin", str(FIX / "scouts/linkedin-alert-2026-10-29.txt"))
        kept = [p("Field CTO", url=r["url"]) for r in self.rows("linkedin") if not r["drop"]]
        self.assertTrue(kept)
        tomorrow = date.fromordinal(date.today().toordinal() + 1)
        from employmentcrew.tools.scouts import seen_before
        seen_before(self.ws, kept, today=tomorrow)
        self.assertTrue(all(k.drop == f"seen {date.today():%Y-%m-%d}" for k in kept))


class RunNamed(unittest.TestCase):
    """`run <entry>...` reads only the entries named (2026-11-03: `run apple` started all 55)."""

    def test_named_entries_run_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "state").mkdir()
            (ws / "applications").mkdir()
            (ws / "applications/log.json").write_text("[]")
            (ws / "state/targets.yaml").write_text(json.dumps({**TARGETS, "sources": ["hn", "himalayas"],
                                                                "companies": ["greenhouse:acme"]}))
            calls = []
            fake = lambda entry, queries, rotate=None: calls.append(entry) or (entry, [], None)
            with mock.patch.object(cli, "read", side_effect=fake), mock.patch("sys.stderr", io.StringIO()), \
                    mock.patch("sys.stdout", io.StringIO()):
                cli.main(["run", "apple", "--ws", str(ws)])
                self.assertEqual(calls, ["apple"])
                calls.clear()
                cli.main(["run", "--ws", str(ws)])
                self.assertEqual(calls, ["hn", "himalayas", "greenhouse:acme"])


class Quiet(unittest.TestCase):
    """`scouts quiet` is the Lead's whole quiet check but one Gmail search: a short summary, one line a
    kept posting and one a source error (owner, 2026-11-04)."""

    def test_the_summary_is_short_and_names_each_kept_posting_and_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "state").mkdir()
            (ws / "applications").mkdir()
            (ws / "applications/log.json").write_text("[]")
            (ws / "state/targets.yaml").write_text(json.dumps({**TARGETS, "sources": ["greenhouse", "hn", "linkedin"],
                                                                "companies": ["greenhouse:acme", "lever:gone"]}))

            def fake(entry, queries, rotate=None):
                if entry == "lever:gone":
                    raise OSError("HTTP Error 404: Not Found")
                if entry in ("greenhouse", "linkedin"):
                    return entry, [], {"source": entry, "next": "in Chrome or mail"}
                kept = p("Field CTO", url=f"https://x.example/{entry}", company=entry, salary="$250K")
                return cli.run_name(entry), [kept, p("Accountant", url=f"https://x.example/{entry}/2")], None

            out, err = io.StringIO(), io.StringIO()
            with mock.patch.object(cli, "read", side_effect=fake), mock.patch("sys.stdout", out), \
                    mock.patch("sys.stderr", err):
                cli.main(["quiet", "--ws", tmp])
            lines = out.getvalue().splitlines()
            self.assertEqual(err.getvalue(), "")
            self.assertLessEqual(len(lines), 15)
            self.assertTrue(lines[0].startswith("chrome due: greenhouse (never)"), lines[0])
            self.assertTrue(lines[1].startswith("chrome skipped: none"))
            self.assertRegex(lines[2], r"^inbox_query: in:inbox \{after:\d+ from:")
            self.assertRegex(lines[3], r"^api: 4 sources, 4 read, 2 new, 0 seen before, \d+ s$")
            self.assertEqual([l.split(" | ")[2] for l in lines if l.startswith("kept |")], ["hn", "greenhouse:acme"])
            self.assertEqual([l for l in lines if l.startswith("error:")], ["error: lever:gone: failed: HTTP Error 404: Not Found"])
            self.assertTrue(lines[-1].startswith("evidence: evidence/"))
            self.assertIn("hn", yaml.safe_load((ws / "state/scout-runs.yaml").read_text()))


class MailMessages(unittest.TestCase):
    def test_html_only_message_reads_as_text_with_links(self):
        m, = mail.messages_of(json.dumps({"id": "x", "htmlBody": '<p>Hi</p><a href="https://a.example/j?x=1&amp;y=2">View job</a>'}))
        self.assertEqual(m["body"], "Hi\nView job: https://a.example/j?x=1&y=2")


@unittest.skipUnless(os.environ.get("EMPLOYMENTCREW_LIVE"), "set EMPLOYMENTCREW_LIVE=1 to call the live sources")
class Live(unittest.TestCase):
    def test_hn_and_a_company_url(self):
        self.assertGreater(len(SOURCES["hn"]()), 50)
        self.assertEqual(company.find("https://ramp.com")["board"], "ashby:ramp")


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(shutil.which("node"), "node runs the page script")
class GateTest(unittest.TestCase):
    """`scouts gate` keeps in the page exactly the cards `screen()` passes on the title rules."""

    def run_gate(self, targets, rows, source="", seen=None):
        from employmentcrew.tools.scouts import gate
        store = {"__cards": json.dumps([json.dumps(r) for r in rows])}
        js = ("const sessionStorage = {getItem: k => S[k] ?? null, setItem: (k, v) => { S[k] = v; }};\n"
              f"const S = {json.dumps(store)};\n"
              f"const out = eval({json.dumps(gate.script(targets, source, seen))});\n"
              "console.log(JSON.stringify({out: JSON.parse(out), kept: JSON.parse(S.__gated).map(JSON.parse)}));")
        res = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True)
        return json.loads(res.stdout)

    def test_matches_screen_on_title_rules(self):
        targets = {**TARGETS, "levels": ["vp", "director"], "level_implied": ["cto", "field cto"],
                   "levels_by_company": {"initech": ["senior"]}, "company_exclude": ["vandelay"]}
        rows = [{"title": "Field CTO", "company": "Acme", "url": "https://a/1"},
                {"title": "Solutions Architect", "company": "Acme", "url": "https://a/2"},          # level
                {"title": "VP, Solutions Architect", "company": "Acme", "url": "https://a/3"},
                {"title": "Senior Solutions Architect", "company": "Initech", "url": "https://a/4"},  # by company
                {"title": "CTO Intern", "company": "Acme", "url": "https://a/5"},                   # excluded
                {"title": "Director of Sales", "company": "Acme", "url": "https://a/6"},            # title
                {"title": "Field CTO", "company": "Vandelay", "url": "https://a/7"},             # blocked
                {"title": "Field CTO", "company": "Acme", "url": "https://a/1"},                    # duplicate
                {"href": "https://my.greenhouse.io/jobs/acme/123", "text": "A\nField CTO\nAcme\nRemote"}]
        got = self.run_gate(targets, rows)
        expect = [r for r, q in zip(rows[:8], screen([Posting.of(r, "t") for r in rows[:8]], targets, []))
                  if q.drop not in ("title", "excluded", "level", "blocked", "duplicate")]
        self.assertEqual(got["kept"][:-1], expect)
        self.assertEqual(got["kept"][-1]["href"], rows[-1]["href"])  # a MyGreenhouse card's title is its first line
        self.assertEqual(got["out"]["dropped"], {"level": 1, "excluded": 1, "title": 1, "blocked": 1, "duplicate": 1})
        self.assertEqual((got["out"]["cards"], got["out"]["distinct"], got["out"]["kept"]), (9, 8, 4))

    def test_drops_cards_kept_in_an_earlier_run(self):
        from employmentcrew.tools.scouts import _b36, _role_key, fnv1a
        targets = {**TARGETS, "title_include": ["cto", "solutions engineering", "sales engineering"],
                   "levels": ["vp", "vice president", "director"], "level_implied": ["cto"]}
        rows = [{"title": "Vice President, Solutions Engineering", "company": "Tyrell", "url": "https://a/1"},
                {"title": "Field CTO", "company": "Acme", "url": "https://a/2"},
                {"href": "https://my.greenhouse.io/jobs/zed/9", "text": "Senior Director, Sales Engineering\nZed Co.\nRemote"}]
        seen = [_b36(fnv1a(_role_key("Tyrell", "VP Solutions Engineering"))),
                _b36(fnv1a(_role_key("Zed Co.", "Senior Director, Sales Engineering")))]
        got = self.run_gate(targets, rows, seen=seen)
        self.assertEqual([r.get("url") for r in got["kept"]], ["https://a/2"])
        self.assertEqual(got["out"]["dropped"], {"seen": 2})

    def test_filter_folds_the_gate_counts_into_its_summary(self):
        with tempfile.TemporaryDirectory() as d:
            ws = Path(d)
            (ws / "state").mkdir()
            (ws / "state/targets.yaml").write_text(json.dumps(TARGETS))
            dump = ws / "dump.txt"
            dump.write_text("CARDSDUMP " + json.dumps({"title": "Field CTO", "company": "Acme", "url": "https://a/1",
                                                       "locations": ["Remote, US"]}) + " CARDSEND")
            err = io.StringIO()
            with mock.patch("sys.stderr", err), mock.patch("sys.stdout", io.StringIO()):
                cli.main(["filter", "glassdoor", str(dump), "--ws", str(ws),
                          "--gated", json.dumps({"cards": 50, "kept": 1, "dropped": {"title": 49}})])
            self.assertIn("title (in page) 49", err.getvalue())
