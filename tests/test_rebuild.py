"""The workspace rebuild: every file in the fixture workspace has a maker, the rebuild is a fixed point, and the
onboarding answers it holds start a fresh workspace with the same fields."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml
from crewkit.interview import onboard
from crewkit.workspace import rebuild

from employmentcrew.tools import tracker, workspace

WORKDIR = Path(__file__).parent / "fixtures" / "workdir"


class Rebuild(unittest.TestCase):
    def setUp(self):
        self.spec = workspace.spec()

    def test_every_fixture_file_has_a_rule(self):
        loose = [p for p in rebuild.walk(WORKDIR) if self.spec.classify(p) is None]
        self.assertEqual(loose, [])

    def test_the_rebuild_is_a_fixed_point(self):
        first, second = rebuild.verify(WORKDIR, self.spec)
        self.assertNotIn("unclassified", {s for s, _ in first.values()})
        self.assertEqual({p: s for p, (s, _) in second.items() if s not in rebuild.KEEP}, {})
        self.assertEqual(first["applications/status.md"][1].kind, "derived")

    def test_a_rebuild_copies_every_source_and_two_rebuilds_match(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t, "a"), Path(t, "b")
            report = rebuild.build(WORKDIR, a, self.spec)
            rebuild.build(a, b, self.spec)
            self.assertEqual(rebuild.digest(a), rebuild.digest(b))
            kept = [p for p, (s, _) in report.items() if s == "kept"]
            self.assertTrue(kept)
            for p in kept:
                self.assertEqual((a / p).read_bytes(), (WORKDIR / p).read_bytes(), p)

    def test_an_unclassified_file_stops_a_rebuild(self):
        with tempfile.TemporaryDirectory() as t:
            ws = Path(t, "ws")
            shutil.copytree(WORKDIR, ws)
            (ws / "stray.bin").write_bytes(b"x")
            with self.assertRaisesRegex(ValueError, "stray.bin"):
                rebuild.build(ws, Path(t, "out"), self.spec)

    def test_init_leaves_nothing_for_a_rebuild_to_change(self):
        with tempfile.TemporaryDirectory() as t:
            workspace.init(Path(t))
            first, second = rebuild.verify(Path(t), self.spec)
            self.assertEqual({p: s for p, (s, _) in first.items() if s not in rebuild.KEEP}, {})

    def test_onboarding_answers_round_trip(self):
        layout = self.spec.layout.data
        answers = {"owner": {"name": "Pat Doe", "email": "pat@example.com", "location": "Austin, TX"},
                   "work": {"authorized": True, "sponsorship": False}, "target": {"title": "Field CTO"},
                   "search": {"titles": ["field cto"], "skip": ["intern"], "places": ["remote-us"], "min_fit": 70},
                   "mail": {"source": "imap", "address": "pat@example.com"}}
        with tempfile.TemporaryDirectory() as t:
            workspace.init(Path(t))
            onboard.apply(Path(t), layout, answers)
            self.assertEqual(onboard.extract(Path(t), layout, self.spec.template), answers)
            settings = yaml.safe_load((Path(t) / workspace.SETTINGS).read_text())
            self.assertEqual(settings["mail"], {"source": "imap", "address": "pat@example.com"})
            self.assertIn("# as on the resume", (Path(t) / workspace.FACTS).read_text())
            self.assertEqual(rebuild.restart(Path(t), self.spec), [])

    def test_the_status_table_is_dated_by_its_log(self):
        log = [{"company": "Acme", "role": "CTO", "status": "applied 2026-03-02", "applied": "2026-03-01"}]
        self.assertIn("Updated 2026-03-02 from", tracker.render(log))
        self.assertIn("Built from `log.json`", tracker.render([]))
        self.assertEqual(tracker.render(json.loads(json.dumps(log))), tracker.render(log))


if __name__ == "__main__":
    unittest.main()


RESUME = """PAT EXAMPLE
Staff Engineer | Springfield, IL | pat@example.com

Acme Data, Staff Engineer, 2020-01 to present
- Grew the platform team from 3 to 12 engineers.
"""
BANK = """person: {name: Pat Example, location: "Springfield, IL", email: pat@example.com}
target: {title: Staff Engineer}
roles:
  - id: acme
    company: Acme Data
    start: 2020-01
    end: present
    titles: [{title: Staff Engineer, start: 2020-01, end: present}]
    facts:
      - {id: acme-team, text: Grew the platform team from 3 to 12 engineers., source: resume-resume.md, keywords: [hiring]}
education: []
publications: []
skills: {Leadership: [hiring]}
"""


BASE = """PAT EXAMPLE
Staff Engineer
Springfield, IL | pat@example.com

SUMMARY

Staff engineer who grows platform teams.

EXPERIENCE

Staff Engineer | Acme Data | Springfield, IL | Jan 2020 - Present
- Grew the platform team from 3 to 12 engineers.

SKILLS

Leadership: hiring
"""
VOICE = """voice_md: |
  # The owner's voice

  ## Approved summary

  Approved 2026-12-05:

  > Staff engineer who grows platform teams.

  ## Diction

  Plain, first-person, short sentences.

  ## Pedigree

  Acme Data.
phrases:
  - {id: staff-engineer, use: Staff Engineer, facts: [acme-team], text: "I grow platform teams."}
"""


class Onboarding(unittest.TestCase):
    """Onboard as an interview: the bank drafted from the resume (here by the relaying agent), checked, confirmed and
    written; then the same resume and the same recorded answers onboard a second folder to the same bytes."""

    def run_ws(self, *argv):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = rebuild.main(list(argv), self.spec, workspace.root_of)
        return code, out.getvalue()

    def step(self, ws, *argv):
        code, out = self.run_ws("interview", str(ws), *argv)
        self.assertIn(code, (0, 1), out)
        return json.loads(out)

    def setUp(self):
        self.spec = workspace.spec()
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def start(self, name):
        ws = self.base / name
        ws.mkdir()
        (ws / "resume.md").write_text(RESUME)
        workspace.init(ws)
        return ws

    def test_a_resume_onboards_through_the_interview_and_replays_to_the_same_bytes(self):
        ws = self.start("one")
        q = self.step(ws, "next")
        self.assertEqual((q["id"], q["default"]), ("resume", "resume.md"))
        q = self.step(ws, "answer", "resume")  # the default; its text is read, then the bank is drafted
        self.assertEqual((q["id"], q["kind"], q["model"]), ("bank", "draft", "deep"))
        self.assertIn("Grew the platform team from 3 to 12 engineers.", q["prompt"])
        self.assertEqual(self.step(ws, "answer", "bank", "person: {}\nroles: []")["errors"], ["person.name: the owner's name is needed"])
        q = self.step(ws, "answer", "bank", BANK)
        self.assertEqual((q["id"], q["kind"]), ("bank", "confirm"))
        q = self.step(ws, "answer", "bank", "--accept")
        self.assertEqual((q["id"], q["default"]), ("name", "Pat Example"))
        while not q.get("done"):
            if q.get("kind") == "draft":  # the relaying agent writes what the prompt asks, then the owner confirms it
                drafts = {"base_resume": [BASE.replace("3 to 12", "3 to 13"), BASE], "voice": [VOICE.replace("acme-team", "acme-x"), VOICE]}
                bad, good = drafts[q["id"]]
                self.assertTrue(self.step(ws, "answer", q["id"], bad)["errors"])  # the check refuses a claim the bank lacks
                self.assertEqual(self.step(ws, "answer", q["id"], good)["kind"], "confirm")
                q = self.step(ws, "answer", q["id"], "--accept")
                continue
            self.assertIn("id", q, q)
            given = [] if "default" in q else ["no"] if q["type"] == "bool" else \
                [q["options"][0]["value"]] if q.get("options") else ["x"]
            q = self.step(ws, "answer", q["id"], *given)
        self.assertEqual(self.run_ws("onboard", str(ws))[0], 0)
        bank = yaml.safe_load((ws / "facts/facts.yaml").read_text())
        self.assertEqual(bank["roles"][0]["facts"][0]["id"], "acme-team")
        self.assertEqual((bank["person"]["name"], bank["target"]["title"]), ("Pat Example", "Staff Engineer"))
        self.assertIn("# The fact bank.", (ws / "facts/facts.yaml").read_text())  # the template's comments stay
        self.assertEqual((ws / "resumes/base/staff-engineer.md").read_text(), BASE)
        self.assertIn("Staff engineer who grows platform teams.", (ws / "voice/voice.md").read_text())
        self.assertEqual(yaml.safe_load((ws / "record/letters.yaml").read_text())["phrases"][0]["facts"], ["acme-team"])
        self.assertTrue((ws / "record/history.yaml").is_file())  # built from the base resume by onboard's after-step
        self.assertEqual(self.run_ws("verify", str(ws))[0], 0)

        two = self.start("two")  # the same resume, the same recorded answers and replies: nobody is asked anything
        for f in ("state/onboard.yaml", "state/onboard.answers.yaml", "state/onboard.replies.yaml"):
            (two / f).write_text((ws / f).read_text())
        self.assertTrue(self.step(two, "next").get("done"))
        self.run_ws("onboard", str(two))
        self.assertEqual(rebuild.digest(two), rebuild.digest(ws))

        three = self.start("three")  # only the model's reply on record: the draft replays, the owner still confirms it
        (three / "state/onboard.replies.yaml").write_text((ws / "state/onboard.replies.yaml").read_text())
        self.step(three, "answer", "resume")
        q = self.step(three, "next")
        self.assertEqual((q["id"], q["kind"]), ("bank", "confirm"))
        self.assertEqual(q["draft"]["roles"][0]["id"], "acme")
