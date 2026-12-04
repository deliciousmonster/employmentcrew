import re
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from employmentcrew.tools import record

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT / "tests/fixtures/workdir"


class Record(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ws = self.tmp / "ws"
        shutil.copytree(WS, self.ws)
        record.import_record(self.ws)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def rec(self):
        return record.Record(self.ws)

    def edit(self, rel, fn):
        p = self.ws / rel
        data = yaml.safe_load(p.read_text())
        fn(data)
        p.write_text(record.dump(data))

    def test_import_round_trips(self):
        self.assertEqual(record.pending(self.rec()), {})
        r = self.rec()
        self.assertEqual([p["id"] for p in r.history], ["acme", "initech"])
        self.assertEqual(r.specs["field-cto"]["title"], "Field CTO")

    def test_import_links_facts_by_figure(self):
        b = self.rec().bullets()
        self.assertEqual(b["acme-1"][1]["facts"], ["acme-winrate"])
        intro = self.rec().position("initech")["linkedin"][0]
        self.assertEqual(intro["facts"], ["initech-cache"])

    def test_clean_record_passes(self):
        issues = record.check(self.rec())
        self.assertFalse([i for i in issues if i[0] in ("FAIL", "STALE")], issues)

    def test_changed_fact_makes_bullet_stale_until_stamped(self):
        self.edit("facts/facts.yaml", lambda d: d["roles"][0]["facts"][0].update(
            text="Won 75% of competitive evaluations against three hyperscalers."))
        stale = [i for i in record.check(self.rec()) if i[0] == "STALE"]
        self.assertIn("bullet acme-1", [i[1] for i in stale])
        record.stamp(self.rec(), ["acme-1"])
        stale = [i for i in record.check(self.rec()) if i[0] == "STALE"]
        self.assertNotIn("bullet acme-1", [i[1] for i in stale])

    def test_bullet_edit_regenerates_both_outputs(self):
        self.edit("record/history.yaml", lambda d: d["positions"][0]["bullets"][1].update(
            text="Cut the average sales cycle 30% with one path from discovery to POC."))
        changed = record.pending(self.rec())
        self.assertEqual(set(changed), {"profile/linkedin.md", "resumes/base/field-cto.md"})
        record.regen(self.rec(), ROOT)
        self.assertIn("one path from discovery", (self.ws / "resumes/base/field-cto.md").read_text())
        self.assertEqual(record.pending(self.rec()), {})

    def test_skill_order_is_not_drift(self):
        # LinkedIn lists new skills first; the record keeps its own order (2026-10-30).
        md = (self.ws / "profile/linkedin.md").read_text()
        old = "Names exactly as LinkedIn spells them, in its display order."
        live = self.ws / "profile/linkedin.live.md"
        live.write_text(md.replace(record.SKILLS_NOTE, old).replace(
            "Distributed Systems, Technical Discovery, Proof of Concept",
            "Proof of Concept, Distributed Systems, Technical Discovery"))
        self.assertFalse(record.linkedin_pending(self.rec()))
        self.assertNotIn("LinkedIn has pending edits", " ".join(record.regen(self.rec(), ROOT)))
        live.write_text(live.read_text().replace("Proof of Concept, ", "Proof of Concept, Sales, "))
        self.assertTrue(record.linkedin_pending(self.rec()))

    def test_old_skills_note_reads_as_no_skill(self):
        p = self.ws / "profile/linkedin.md"
        p.write_text(p.read_text().replace(record.SKILLS_NOTE,
                                           "Names exactly as LinkedIn spells them, in its display order."))
        record.import_record(self.ws)
        self.assertEqual(self.rec().profile["linkedin"]["skills"],
                         ["Distributed Systems", "Technical Discovery", "Proof of Concept"])

    def test_unstamped_draft_is_not_stale(self):
        record.write_md(self.ws / "record/narratives/career.md",
                        {"id": "career", "facts": ["acme-winrate"], "status": "draft"},
                        "I won 75% of competitive evaluations.")
        issues = [i for i in record.check(self.rec()) if i[1] == "narrative career"]
        self.assertEqual([i[0] for i in issues], ["WARN"])

    def test_unsourced_figure_fails(self):
        self.edit("record/history.yaml", lambda d: d["positions"][0]["bullets"][0].update(
            text="Won 90% of competitive evaluations against two hyperscalers."))
        fails = [i for i in record.check(self.rec()) if i[0] == "FAIL"]
        self.assertTrue(any("90%" in i[2] for i in fails), fails)

    def test_retired_claim_fails(self):
        self.edit("record/history.yaml", lambda d: d["positions"][0]["bullets"][0].update(
            text="Founded Acme Data."))
        fails = [i for i in record.check(self.rec()) if i[0] == "FAIL"]
        self.assertTrue(any("retired" in i[2] for i in fails), fails)

    def test_resume_may_tell_what_linkedin_leaves_out(self):
        def drop(d):
            d["positions"][0]["linkedin"][0]["bullets"] = ["acme-1"]   # acme-2 (the sales cycle) leaves LinkedIn
        self.edit("record/history.yaml", drop)
        fails = [i for i in record.check(self.rec()) if i[0] == "FAIL"]
        self.assertEqual(fails, [])

    def test_description_limit(self):
        self.edit("record/history.yaml", lambda d: d["positions"][1]["linkedin"][0].update(
            intro=["Built a cache that held responses under 20 ms for 5M users. " + "x" * 2000]))
        fails = [i for i in record.check(self.rec()) if i[0] == "FAIL"]
        self.assertTrue(any("LinkedIn allows 2000" in i[2] for i in fails), fails)

    def test_hidden_name_fails_until_replaced_on_linkedin_only(self):
        self.edit("record/profile.yaml", lambda d: d["linkedin"].update(hide=["cache"]))
        fails = [i for i in record.check(self.rec()) if i[0] == "FAIL"]
        self.assertTrue(any("linkedin hide cache" in i[1] for i in fails), fails)
        self.edit("record/profile.yaml", lambda d: d["linkedin"].update(
            replace=[{"from": "a cache", "to": "an edge store"}]))
        self.assertFalse([i for i in record.check(self.rec()) if i[0] == "FAIL"])
        self.assertIn("Built an edge store", record.render_linkedin(self.rec()))
        self.assertIn("Built a cache", record.render_resume(self.rec(), "field-cto"))

    def test_live_only_sections_render_from_profile(self):
        self.edit("record/profile.yaml", lambda d: d["linkedin"].update(
            publications_note="Listed in LinkedIn's order.",
            sections=[{"heading": "Interests", "text": "Top Voices: X."},
                      {"heading": "Other", "items": ["one", "two"]}]))
        text = record.render_linkedin(self.rec())
        self.assertIn("## Publications\n\nListed in LinkedIn's order.\n\n- ", text)
        self.assertIn("## Interests\n\nTop Voices: X.\n", text)
        self.assertIn("## Other\n\n- one\n- two\n", text)
        self.assertLess(text.index("## Causes"), text.index("## Interests"))

    def test_skills_and_publications_render_from_profile(self):
        self.edit("record/profile.yaml", lambda d: d["linkedin"]["skills"].append("Kubernetes"))
        text = record.render_linkedin(self.rec())
        self.assertIn("## Skills (4)", text)
        self.assertTrue(re.search(r"Proof of Concept, Kubernetes\n", text))


class Tailored(unittest.TestCase):
    """A tailored resume is a spec over the record; new wording enters the record first."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ws = self.tmp / "ws"
        shutil.copytree(WS, self.ws)
        record.import_record(self.ws)
        self.folder = self.ws / "applications/2026-10-18-acme-field-cto"
        self.folder.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def rec(self):
        return record.Record(self.ws)

    def test_import_keeps_summaries_as_sentences(self):
        spec = self.rec().specs["field-cto"]
        self.assertIsInstance(spec["summary"], list)
        self.assertEqual(record.pending(self.rec()), {})

    def test_spec_inherits_base_and_renders_contained(self):
        (self.folder / "resume.yaml").write_text(record.dump(
            {"base": "field-cto", "positions": {"acme": ["acme-2", "acme-1"], "initech": []}}))
        md = record.tailor(self.rec(), self.folder).read_text()
        self.assertLess(md.index("sales cycle"), md.index("75%"))
        self.assertIn("Principal Architect | Initech", md)
        self.assertEqual(record.contained(self.rec(), md), [])

    def test_wording_outside_the_record_is_flagged(self):
        md = (self.ws / "resumes/base/field-cto.md").read_text()
        md = md.replace("- Won 75%", "- Beat two hyperscalers and won 75%")
        md = md.replace("most at home", "happiest")
        loose = record.contained(self.rec(), md)
        self.assertTrue(any(l.startswith("bullet: Beat") for l in loose), loose)
        self.assertTrue(any(l.startswith("summary:") for l in loose), loose)

    def test_new_sentence_added_to_the_record_is_then_contained(self):
        lib = yaml.safe_load((self.ws / "record/summaries.yaml").read_text())
        lib["sentences"].append({"id": "acme-posting", "facts": ["acme-cycle"],
                                 "text": "I shorten the path from discovery to POC."})
        (self.ws / "record/summaries.yaml").write_text(record.dump(lib))
        ids = self.rec().specs["field-cto"]["summary"] + ["acme-posting"]
        (self.folder / "resume.yaml").write_text(record.dump({"base": "field-cto", "summary": ids}))
        md = record.tailor(self.rec(), self.folder).read_text()
        self.assertIn("I shorten the path", md)
        self.assertEqual(record.contained(self.rec(), md), [])

    def test_retired_claim_in_a_letter_phrase_fails(self):
        (self.ws / "record/letters.yaml").write_text(record.dump(
            {"phrases": [{"id": "x", "use": "Field CTO", "text": "I founded Acme Data."}]}))
        fails = [i for i in record.check(self.rec()) if i[0] == "FAIL"]
        self.assertTrue(any("letter phrase" in i[1] for i in fails), fails)

    def test_upgrade_moves_letter_snippets(self):
        letter = self.ws / "letters/base/cover-letter.md"
        letter.parent.mkdir(parents=True)
        letter.write_text("Rules: `{{fit}}` is one sentence.\n\n---\n\nDear {{company}},\n\n"
                          "<!-- Field CTO -->I carry evaluations into production.\n{{fit}}\n")
        record.upgrade(self.ws)
        self.assertEqual(self.rec().letters[0]["text"], "I carry evaluations into production.")
        text = letter.read_text()
        self.assertNotIn("<!-- Field CTO -->", text)
        self.assertIn("`{{fit}}` is one sentence", text)
        self.assertIn("{{snippet}}\n{{fit}}", text)


class SkillTerms(unittest.TestCase):
    def test_resume_skill_term_missing_from_linkedin_warns(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            ws = tmp / "ws"
            shutil.copytree(WS, ws)
            record.import_record(ws)
            prof = yaml.safe_load((ws / "record/profile.yaml").read_text())
            key = next(iter(prof["resume"]["skill_lines"]))
            prof["resume"]["skill_lines"][key] += "; Zanzibar"
            (ws / "record/profile.yaml").write_text(record.dump(prof))
            warns = [i for i in record.check(record.Record(ws)) if i[0] == "WARN"]
            self.assertTrue(any("Zanzibar" in i[1] for i in warns), warns)
        finally:
            shutil.rmtree(tmp)


class ResumeOnly(unittest.TestCase):
    """The resume never conflicts with LinkedIn; it may tell what LinkedIn leaves out (2026-10-30).
    A line whose facts LinkedIn doesn't tell passes and is noted as resume-only."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ws = self.tmp / "ws"
        shutil.copytree(WS, self.ws)
        record.import_record(self.ws)
        f = yaml.safe_load((self.ws / "facts/facts.yaml").read_text())
        f["roles"][0]["facts"].append({"id": "acme-trainers", "text": "Trained partner field architects."})
        f["roles"][0]["facts"].append({"id": "acme-teacher", "text": "Taught partner workshops."})
        (self.ws / "facts/facts.yaml").write_text(record.dump(f))
        h = yaml.safe_load((self.ws / "record/history.yaml").read_text())
        acme = next(p for p in h["positions"] if p["id"] == "acme")
        acme["bullets"].append({"id": "acme-new", "facts": ["acme-trainers"], "text": "Trained partners."})
        acme["bullets"][0]["clauses"] = [
            {"id": "acme-1-trainers", "text": "and trained the partner architects", "facts": ["acme-trainers"]}]
        (self.ws / "record/history.yaml").write_text(record.dump(h))
        s = yaml.safe_load((self.ws / "record/summaries.yaml").read_text())
        s["sentences"].append({"id": "summary-teacher", "facts": ["acme-teacher"], "text": "Teacher by temperament."})
        (self.ws / "record/summaries.yaml").write_text(record.dump(s))
        record.stamp(record.Record(self.ws), all_=True)
        self.folder = self.ws / "applications/2026-10-30 Acme - Field CTO"
        self.folder.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def spec(self, **extra):
        return {"base": "field-cto", "summary": ["summary-1", "summary-teacher"],
                "positions": {"acme": ["acme-1 + acme-1-trainers", "acme-new"], "initech": []}, **extra}

    def tailor(self, spec):
        import contextlib
        import io
        (self.folder / "resume.yaml").write_text(record.dump(spec))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = record.main(["tailor", str(self.folder), "--ws", str(self.ws)])
        return code, out.getvalue()

    def test_absence_passes_and_is_noted(self):
        fails, notes = record.linkedin_gate(record.Record(self.ws), self.spec())
        self.assertEqual(fails, [])
        self.assertEqual(notes, ["resume-only: summary-teacher: acme-teacher", "resume-only: acme-1-trainers: acme-trainers",
                                 "resume-only: acme-new: acme-trainers"])
        code, out = self.tailor(self.spec())
        self.assertEqual(code, 0, out)
        self.assertIn("note  resume-only: acme-new", out)
        self.assertIn("note  resume-only: summary-teacher", out)
        self.assertNotIn("FAIL", out)

    def test_old_linkedin_exceptions_still_pass(self):
        spec = self.spec(linkedin_exceptions=[{"bullet": "acme-new", "approved": "answer-2026-10-29", "reason": "r"},
                                              {"reason": "an old entry with no id"}])
        code, out = self.tailor(spec)
        self.assertEqual(code, 0, out)
        self.assertIn("note  resume-only: acme-new", out)

    def test_a_base_resume_with_resume_only_bullets_or_old_exceptions_passes(self):
        p = self.ws / "record/resumes/field-cto.yaml"
        base = yaml.safe_load(p.read_text())
        base["positions"]["acme"].append("acme-new")
        base["linkedin_exceptions"] = [{"bullet": "acme-new", "approved": "answer-2026-10-29"}]
        p.write_text(record.dump(base))
        fails = [i for i in record.check(record.Record(self.ws)) if i[0] == "FAIL"]
        self.assertEqual(fails, [])


class LinkedInConflicts(unittest.TestCase):
    """What an ATS or a recruiter cross-checks fails when the resume and LinkedIn differ: the
    positions, employers, titles and dates, and a figure both cite from one fact."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ws = self.tmp / "ws"
        shutil.copytree(WS, self.ws)
        record.import_record(self.ws)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def rec(self):
        return record.Record(self.ws)

    def edit(self, rel, fn):
        p = self.ws / rel
        data = yaml.safe_load(p.read_text())
        fn(data)
        p.write_text(record.dump(data))

    def acme(self, fn):
        self.edit("record/history.yaml", lambda d: fn(next(p for p in d["positions"] if p["id"] == "acme")))

    def gate(self, **spec):
        return record.linkedin_gate(self.rec(), {"base": "field-cto", **spec})[0]

    def check_fails(self):
        return [i[2] for i in record.check(self.rec()) if i[0] == "FAIL" and i[1] == "resume field-cto"]

    def test_the_fixture_has_no_conflict(self):
        self.assertEqual(self.gate(), [])
        self.assertEqual(self.check_fails(), [])

    def test_formatting_differences_are_not_conflicts(self):
        headers = {"acme": ["Field Chief Technology Officer (Field CTO) | Acme Data, Inc. | Springfield, IL | 2019-03 – present"],
                   "initech": ["Principal Architect | INITECH | Springfield, IL | January 2014 to 03/2019"]}
        self.assertEqual(self.gate(headers=headers), [])
        self.acme(lambda p: p["linkedin"][0].update(heading="Senior Vice President, Client Strategy | Acme Data"))
        hdr = {"acme": ["SVP, Client Strategy | Acme Data | Springfield, IL | Mar 2019 - Present"]}
        self.assertEqual(self.gate(headers=hdr), [])

    def test_title_mismatch_fails(self):
        fails = self.gate(headers={"acme": ["Chief Architect | Acme Data | Springfield, IL | Mar 2019 - Present"]})
        self.assertTrue(any("title 'Chief Architect'" in f and "'Field CTO'" in f for f in fails), fails)

    def test_target_title_as_a_past_title_fails_and_says_so(self):
        fails = self.gate(title="Chief Product Officer",
                          headers={"initech": ["Chief Product Officer | Initech | Springfield, IL | Jan 2014 - Mar 2019"]})
        self.assertTrue(any("target title, shown as a past job title" in f for f in fails), fails)
        fails = self.gate(title="Field CTO | Acme Data | Mar 2019 - Present")
        self.assertTrue(any("reads as a past position" in f for f in fails), fails)

    def test_date_mismatch_fails(self):
        fails = self.gate(headers={"initech": ["Principal Architect | Initech | Springfield, IL | Jan 2013 - Mar 2019"]})
        self.assertTrue(any("dates Jan 2013 - Mar 2019 are not LinkedIn's Jan 2014 - Mar 2019" in f for f in fails), fails)

    def test_employer_mismatch_fails_unless_an_alias(self):
        hdr = {"acme": ["Field CTO | Acme | Springfield, IL | Mar 2019 - Present"]}
        fails = self.gate(headers=hdr)
        self.assertTrue(any("employer 'Acme', LinkedIn 'Acme Data'" in f for f in fails), fails)
        self.acme(lambda p: p.update(employer_aliases=["Acme"]))
        self.assertEqual(self.gate(headers=hdr), [])

    def test_base_resume_conflict_fails_record_check(self):
        self.acme(lambda p: p["resume"].update(lines=["Field CTO | Acme Data | Springfield, IL | Mar 2018 - Present"]))
        self.assertTrue(any("not LinkedIn's Mar 2019 - Present" in f for f in self.check_fails()), self.check_fails())

    def test_a_position_linkedin_doesnt_list_fails(self):
        self.edit("record/history.yaml", lambda d: next(p for p in d["positions"] if p["id"] == "initech").pop("linkedin"))
        self.assertTrue(any("position initech (Initech) is on the resume but LinkedIn doesn't list it" in f
                            for f in self.check_fails()), self.check_fails())

    def test_merged_titles_match_the_span_of_linkedin_entries(self):
        def two(p):
            p["linkedin_group"] = "Acme Data"
            p["linkedin"] = [
                {"heading": "Field CTO | Acme Data", "fields": {"Dates": "Mar 2021 - Present"}, "bullets": ["acme-1", "acme-2"]},
                {"heading": "Solutions Architect | Acme Data", "fields": {"Dates": "Mar 2019 - Mar 2021"}}]
        self.acme(two)
        merged = {"acme": ["Solutions Architect / Field CTO | Acme Data | Springfield, IL | Mar 2019 - Present"]}
        self.assertEqual(self.gate(headers=merged), [])
        one = {"acme": ["Field CTO | Acme Data | Springfield, IL | Mar 2021 - Present"]}
        self.assertEqual(self.gate(headers=one), [])
        wrong = {"acme": ["Field CTO | Acme Data | Springfield, IL | Mar 2020 - Present"]}
        self.assertTrue(any("dates" in f for f in self.gate(headers=wrong)))

    def test_same_fact_figure_mismatch_fails(self):
        self.edit("facts/facts.yaml", lambda d: d["roles"][0]["facts"].append(
            {"id": "acme-pipeline", "text": "Built $20MM of qualified pipeline.", "source": "fixture"}))
        def lines(p):
            p["bullets"] += [{"id": "acme-pipe-r", "facts": ["acme-pipeline"], "text": "Built $20MM of qualified pipeline."},
                             {"id": "acme-pipe-l", "facts": ["acme-pipeline"], "text": "Built $20M+ of pipeline."}]
            p["linkedin"][0]["bullets"].append("acme-pipe-l")
        self.acme(lines)
        fails = self.gate(positions={"acme": ["acme-1", "acme-pipe-r"], "initech": []})
        self.assertTrue(any("figure for acme-pipeline" in f and "$20MM" in f and "$20M+" in f for f in fails), fails)
        # The same figure under different facts is no conflict: there is nothing tying them.
        self.acme(lambda p: p["bullets"][-1].update(facts=["acme-cycle"]))
        self.assertEqual(self.gate(positions={"acme": ["acme-1", "acme-pipe-r"], "initech": []}), [])


class Clauses(unittest.TestCase):
    """A bullet is a base sentence; tailored resumes chain its approved clauses onto it."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ws = self.tmp / "ws"
        shutil.copytree(WS, self.ws)
        record.import_record(self.ws)
        p = self.ws / "record/history.yaml"
        h = yaml.safe_load(p.read_text())
        acme = next(x for x in h["positions"] if x["id"] == "acme")
        self.base = acme["bullets"][0]
        self.base["clauses"] = [
            {"id": "acme-1-why", "text": "so buyers saw the trade-offs", "facts": [self.base["facts"][0]]},
            {"id": "acme-1-how", "join": " by ", "text": "running every POC on their data", "facts": []},
        ]
        p.write_text(record.dump(h))
        record.stamp(record.Record(self.ws), all_=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_linkedin_and_bases_keep_the_base_sentence(self):
        rec = record.Record(self.ws)
        self.assertEqual(record.pending(rec), {})
        self.assertIn(self.base["text"], rec and record.render_linkedin(rec))

    def test_chained_clauses_render_and_are_contained(self):
        rec = record.Record(self.ws)
        spec = {"base": "field-cto", "positions": {"acme": ["acme-1 + acme-1-how + acme-1-why"], "initech": []}}
        md = record.render_resume(rec, "field-cto", spec)
        stem = self.base["text"].rstrip(".")
        self.assertIn(f"- {stem} by running every POC on their data, so buyers saw the trade-offs.", md)
        self.assertEqual(record.contained(rec, md), [])
        self.assertEqual(record.contained(rec, md.replace("their data", "our data")) != [], True)
        spec["positions"]["acme"] = [{"acme-1": ["acme-1-why"]}]
        self.assertIn(f"- {stem}, so buyers saw the trade-offs.", record.render_resume(rec, "field-cto", spec))

    def test_clause_of_another_bullet_fails_and_stale_clause_is_flagged(self):
        p = self.ws / "record/resumes/field-cto.yaml"
        spec = yaml.safe_load(p.read_text())
        pid, ids = next(iter(spec["positions"].items()))
        spec["positions"][pid] = [f"{ids[0]} + acme-1-why"] + ids[1:]
        p.write_text(record.dump(spec))
        issues = record.check(record.Record(self.ws))
        if ids[0] != "acme-1":
            self.assertTrue(any("is not a clause of" in i[2] for i in issues), issues)
        h = yaml.safe_load((self.ws / "record/history.yaml").read_text())
        h["positions"][0]["bullets"][0]["clauses"][0]["basis"] = "00000000"
        (self.ws / "record/history.yaml").write_text(record.dump(h))
        stale = [i for i in record.check(record.Record(self.ws)) if i[0] == "STALE"]
        self.assertIn("clause acme-1-why", [i[1] for i in stale])

