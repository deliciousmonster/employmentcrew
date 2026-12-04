import unittest
from employmentcrew.tools.flow import sections


class FlowSections(unittest.TestCase):
    def test_heading_inside_fence_stays_in_its_section(self):
        text = "head\n## Write\nintro\n```markdown\n## Email\nbody\n```\nafter\n## Next\nx\n"
        head, secs = sections(text)
        self.assertEqual(head, "head\n")
        self.assertEqual([h for h, _ in secs], ["Write", "Next"])
        self.assertIn("after", secs[0][1])


if __name__ == "__main__":
    unittest.main()
