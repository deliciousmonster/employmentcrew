# The outreach `limits` gate with the words the owner's bank adds (`limit_terms:`), apart from
# test_outreach.py so that file grows no further.
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from employmentcrew.tools import outreach, workspace

BANK = Path(__file__).parent / "fixtures" / "workdir" / "facts" / "facts.yaml"


class LimitTerms(unittest.TestCase):
    def setUp(self):
        self.ws = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.ws)
        self.folder = self.ws / "applications" / "2026-11-05 Globex - VP Solutions" / "outreach"
        for sub in ("people", "drafts"):
            (self.folder / sub).mkdir(parents=True)
        (self.folder / "people" / "pat.json").write_text(json.dumps({"slug": "pat", "name": "Pat Doe"}))
        (self.folder / "drafts" / "pat.md").write_text(
            "---\nperson: pat\nchannel: email\n---\n## Email\nSubject: Hi\n\nPat, at Acme I ran the Sprocket pipelines.\n")
        (self.ws / "facts").mkdir()

    def limits(self, person: dict) -> dict:
        bank = yaml.safe_load(BANK.read_text())
        bank.update(limit_terms={"sprocket_experience": ["Sprocket", "Cogswell"]}, person={**bank["person"], **person})
        (self.ws / "facts" / "facts.yaml").write_text(yaml.safe_dump(bank))
        gates = outreach.check(self.ws, self.folder.parent, ["pat"])[0]["gates"]
        return next(g for g in gates if g["gate"] == "limits")

    def test_the_bank_names_the_words_its_own_limits_rule_out(self):
        self.assertTrue(self.limits({})["ok"])
        gate = self.limits({"sprocket_experience": False})
        self.assertFalse(gate["ok"])
        self.assertIn("person.sprocket_experience", gate["detail"])

    def test_a_word_counts_whole_and_as_written(self):
        self.assertEqual(workspace.limit_terms({"limit_terms": {"k": ["Sprocket"]}})["k"].pattern, r"\b(Sprocket)\b")
        self.assertNotIn("k", workspace.limit_terms({"limit_terms": {"k": [" "]}}))
