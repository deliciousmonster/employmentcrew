"""The owner's LinkedIn profile is a workspace's primary knowledge source, declared once onboarding writes the facts."""
import tempfile
import unittest
from pathlib import Path

from crewkit.workspace import knowledge

from employmentcrew.tools import record


class LinkedinSource(unittest.TestCase):
    def test_onboarding_declares_the_profile_first_and_only_once(self):
        with tempfile.TemporaryDirectory() as t:
            ws = Path(t)
            (ws / "facts").mkdir()
            (ws / "facts/facts.yaml").write_text("person:\n  linkedin: linkedin.com/in/pat-example\n")
            (ws / "context").mkdir()
            knowledge.declare(ws, ws / "knowledge", "context")
            self.assertEqual(len(record.linkedin_source(ws, {})), 1)
            self.assertEqual(record.linkedin_source(ws, {}), [])
            first, second = knowledge.load(ws / "knowledge")
            self.assertEqual(first, {"name": "linkedin", "kind": "web", "url": "https://www.linkedin.com/in/pat-example/",
                                     "via": "profile-sync", "copy": "profile/linkedin.live.md"})
            self.assertEqual(second["name"], "context")

    def test_no_profile_no_source(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(record.linkedin_source(Path(t), {}), [])


if __name__ == "__main__":
    unittest.main()
