"""The workspace rebuild: every file in the fixture workspace has a maker, the rebuild is a fixed point, and the
onboarding answers it holds start a fresh workspace with the same fields."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml
from crewkit import onboard, rebuild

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
            self.assertEqual(onboard.extract(Path(t), layout), answers)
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
