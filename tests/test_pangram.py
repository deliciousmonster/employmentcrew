# The Pangram tool: the paste text, the run report and the markers it sets in the document.
import importlib.util
import unittest
from pathlib import Path

# loaded by path, as the flows run it: the tools package imports crewai, which the plain test run lacks
_spec = importlib.util.spec_from_file_location(
    "pangram", Path(__file__).resolve().parents[1] / "src/employmentcrew/tools/pangram.py")
pangram = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pangram)

DOC = """# Jane Doe
jane@example.com | (555) 555-0100 | linkedin.com/in/jane

<!--pangram run1 AI high 9w-->The supervisor nodes were already sampling the data.<!--/pangram-->

I patched it live, and the dashboard held. Then the hard questions came, which nobody had planned for at all.
"""
SEGS = [{"n": 1, "label": "Human", "confidence": "high", "words": 9, "text": "The supervisor nodes were already sampling the data."},
        {"n": 2, "label": "AI", "confidence": "medium", "words": 4, "text": "I patched it live,"},
        {"n": 3, "label": "AI", "confidence": "high", "words": 12, "text": "Then the hard questions came, which nobody…"},
        {"n": 4, "label": "AI", "confidence": "low", "words": 3, "text": "Not in the document."}]


class Pangram(unittest.TestCase):
    def test_prepare_drops_markers_and_the_contact_line(self):
        text = pangram.prepare(DOC)
        self.assertNotIn("@", text)
        self.assertNotIn("pangram", text)
        self.assertIn("The supervisor nodes", text)

    def test_prepare_drops_a_letters_header_and_signature_contact(self):
        # 2026-11-09: the name and title above the greeting and the contact line under the
        # signature went to Pangram and had to be cut by hand
        letter = ("JANE DOE\nField CTO\nAnytown, CO | jane@example.com | +1 555 555 0100\n\nDear Acme hiring team,\n\n"
                  "I build data planes.\n\nKindest regards,\nJane Doe\njane@example.com | +1 555 555 0100 | linkedin.com/in/jane\n")
        text = pangram.prepare(letter)
        self.assertTrue(text.startswith("Dear Acme hiring team,"))
        self.assertNotIn("@", text)
        self.assertTrue(text.rstrip().endswith("Jane Doe"))

    def test_mark_replaces_the_old_run(self):
        md, missed = pangram.mark(DOC, SEGS, "run2")
        self.assertNotIn("run1", md)
        self.assertIn("<!--pangram run2 AI medium 4w-->I patched it live,<!--/pangram-->", md)
        self.assertIn("<!--pangram run2 AI high 12w-->Then the hard questions came, which nobody had planned for at all.<!--/pangram-->", md)
        self.assertEqual([s["n"] for s in missed], [4])
        self.assertEqual(pangram.strip(md), pangram.strip(DOC))

    def test_report_lists_the_ai_segments(self):
        out = pangram.report(SEGS, "run2", "Mixed, 60% human", "resume")
        self.assertIn("3 of 4 segments AI, 19 of 28 words", out)
        self.assertEqual(out.count("\n| "), 3 + 1)


if __name__ == "__main__":
    unittest.main()
