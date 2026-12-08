import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import yaml

from crewkit import app
from crewkit.interview import questions
from employmentcrew.tools import facts as bank_facts, workspace

ROOT = Path(__file__).resolve().parents[1]


def cli(*argv) -> int:
    """`employmentcrew questions ...`, through the crew's command table: crewkit.interview.questions with the layout's words."""
    return app.run("employmentcrew", "questions", "crewkit.interview.questions", list(argv), root=ROOT)


class facts:  # the bank's questions are crewkit.interview.questions over the layout's store; check is the crew's own
    Refused = questions.Refused
    check = staticmethod(bank_facts.check)
    store = staticmethod(lambda ws: questions.Store.of(Path(ws), workspace.LAYOUT))
    ask = staticmethod(lambda ws, *a, **k: questions.ask(facts.store(ws), *a, **k))
    answer = staticmethod(lambda ws, *a, **k: questions.answer(facts.store(ws), *a, **k))
    file = staticmethod(lambda ws, *a, **k: questions.file(facts.store(ws), *a, **k))
    withdraw = staticmethod(lambda ws, *a, **k: questions.withdraw(facts.store(ws), *a, **k))
    for_console = staticmethod(lambda ws: questions.for_console(facts.store(ws)))
    main = staticmethod(lambda argv: cli(*argv))

BANK = """# The fact bank. A comment the owner's crew wrote, which must survive every change.

person:
  name: Pat Example   # as on the resume
  travel:

roles:
  - id: acme
    company: Acme Data
    facts:
      - id: acme-revenue
        text: Grew revenue 40%.
        source: linkedin-2026-12
  - id: globex
    company: Globex
    facts: []

retired: []
"""
DAY = date(2026, 12, 5)


class Questions(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.ws = Path(d.name)
        (self.ws / "facts").mkdir()
        (self.ws / "facts" / "facts.yaml").write_text(BANK)

    def bank(self) -> str:
        return (self.ws / "facts" / "facts.yaml").read_text()

    def test_asking_adds_a_block_at_the_end_and_changes_nothing_above_it(self):
        self.assertEqual(facts.ask(self.ws, "acme", "How large was your team?", "Adds a team size.", today=DAY), "q-001")
        self.assertEqual(facts.ask(self.ws, "person.travel", "How much travel is fine?", today=DAY), "q-002")
        text = self.bank()
        self.assertTrue(text.startswith(BANK))
        self.assertIn("questions:\n  - id: q-001\n    about: acme\n    asked: 2026-12-05 (lead)\n", text)
        self.assertEqual([q["id"] for q in yaml.safe_load(text)["questions"]], ["q-001", "q-002"])

    def test_a_question_must_point_at_something_in_the_bank_and_not_repeat(self):
        for about in ("nowhere", "education.school", "roles"):
            with self.subTest(about=about), self.assertRaises(facts.Refused):
                facts.ask(self.ws, about, "x")
        facts.ask(self.ws, "globex", "What did you sell?")
        with self.assertRaises(facts.Refused):
            facts.ask(self.ws, "globex", "What did you sell?")

    def test_the_owners_words_are_kept_verbatim_and_a_block_between_keys_stays_put(self):
        (self.ws / "facts" / "facts.yaml").write_text(
            BANK.replace("retired: []\n", "questions: []\n\n# Claims the owner no longer makes.\nretired: []\n"))
        qid = facts.ask(self.ws, "acme", "How large was your team?")
        words = 'About 40, "give or take".\n\nTwo of them managed teams.'
        facts.answer(self.ws, qid, words, today=DAY)
        data = yaml.safe_load(self.bank())
        q = data["questions"][0]
        self.assertEqual((q["answer"], q["state"], q["answered"]), (words, "answered", "2026-12-05 (owner)"))
        self.assertEqual(data["retired"], [])
        self.assertTrue(self.bank().endswith("\n\n# Claims the owner no longer makes.\nretired: []\n"))

    def test_deferring_needs_no_words_and_answering_does(self):
        qid = facts.ask(self.ws, "acme", "How large was your team?")
        with self.assertRaises(facts.Refused):
            facts.answer(self.ws, qid, "   ")
        facts.answer(self.ws, qid, "", state="deferred")
        self.assertEqual(yaml.safe_load(self.bank())["questions"][0]["state"], "deferred")
        self.assertNotIn("answered:", self.bank())

    def test_filing_moves_the_question_to_the_interview_history_with_the_facts_it_became(self):
        qid = facts.ask(self.ws, "acme", "How large was your team?", "Adds a team size.", today=DAY)
        with self.assertRaises(facts.Refused):
            facts.file(self.ws, qid, ["acme-revenue"])  # not answered yet
        facts.answer(self.ws, qid, "About 40.", today=DAY)
        with self.assertRaises(facts.Refused):
            facts.file(self.ws, qid, ["acme-team"])  # no such fact
        path = facts.file(self.ws, qid, ["acme-revenue"], today=DAY)
        self.assertEqual(path, self.ws / "interviews" / "2026-12-05.md")
        self.assertIn('## q-001 acme\n- Asked: 2026-12-05 (lead)\n- Question: How large was your team?\n'
                      '- Why: Adds a team size.\n- Answer: "About 40."\n- Answered: 2026-12-05 (owner)\n'
                      '- Filed: 2026-12-05 as acme-revenue\n', path.read_text())
        self.assertEqual(yaml.safe_load(self.bank())["questions"], [])
        self.assertEqual(facts.ask(self.ws, "acme", "What did you build?"), "q-002")  # ids never come back

    def test_withdrawing_keeps_the_question_in_the_history(self):
        qid = facts.ask(self.ws, "globex", "What did you sell?")
        path = facts.withdraw(self.ws, qid, "the LinkedIn read answered it", today=DAY)
        self.assertIn("- Withdrawn: 2026-12-05: the LinkedIn read answered it\n", path.read_text())
        self.assertEqual(facts.for_console(self.ws), {"questions": []})

    def test_the_console_sees_where_each_answer_goes_and_what_it_adds(self):
        facts.ask(self.ws, "acme", "How large was your team?", "Adds a team size.")
        facts.ask(self.ws, "person.travel", "How much travel is fine?")
        out = facts.for_console(self.ws)["questions"]
        self.assertEqual([(q["topic"], q["notes"], q["state"]) for q in out],
                         [("Acme Data", ["What it adds: Adds a team size."], "open"), ("About you", [], "open")])
        json.dumps(out)

    def test_the_cli_reads_the_answer_from_stdin(self):
        import contextlib
        import io
        import sys
        from unittest import mock

        qid = facts.ask(self.ws, "acme", "How large was your team?")
        out = io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO("About 40.")), contextlib.redirect_stdout(out):
            self.assertEqual(facts.main(["--ws", str(self.ws), "answer", qid]), 0)
        self.assertEqual(out.getvalue(), "q-001: answered\n")
        self.assertEqual(yaml.safe_load(self.bank())["questions"][0]["answer"], "About 40.")



class Check(unittest.TestCase):
    def test_the_banks_shape_is_checked_and_each_problem_named(self):
        good = yaml.safe_load(BANK)
        self.assertEqual(facts.check(good), [])
        bad = yaml.safe_load(BANK)
        bad["person"]["name"] = ""
        bad["roles"][1]["id"] = "acme"
        bad["roles"][0]["facts"].append({"id": "acme-revenue", "text": "", "source": "a guess"})
        self.assertEqual(facts.check(bad), [
            "person.name: the owner's name is needed",
            "roles.acme.facts.acme-revenue: the id acme-revenue is used twice",
            "roles.acme.facts.acme-revenue: text",
            "roles.acme.facts.acme-revenue: source, where the fact came from (resume-<file>, answer-<date>, linkedin-<date>)",
            "roles.acme: the id acme is used twice"])
        self.assertEqual(facts.check([]), ["the bank is a mapping: person, roles, education, skills, ..."])

    def test_the_cli_checks_a_workspace_bank(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            ws = Path(d)
            (ws / "facts").mkdir()
            (ws / "facts" / "facts.yaml").write_text(BANK)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(facts.main(["check", "--ws", str(ws)]), 0)
            (ws / "facts" / "facts.yaml").write_text(BANK.replace("source: linkedin-2026-12", "source: hearsay"))
            with contextlib.redirect_stdout(out):
                self.assertEqual(facts.main(["check", "--ws", str(ws)]), 1)


if __name__ == "__main__":
    unittest.main()
