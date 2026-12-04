import unittest

from employmentcrew.tools.build_resume import bold_title


class BoldTitle(unittest.TestCase):
    def test_book_with_year(self):
        self.assertEqual(bold_title("TaskFlow: Making Everyday Teams Faster (2026)"),
                         "<b>TaskFlow: Making Everyday Teams Faster</b> (2026)")

    def test_book_with_publisher_and_year(self):
        line = "Widget Meshes and Unified Gadgets: Modern Strategies for Distributed Widgets (Example Press, 2025)"
        self.assertEqual(bold_title(line), "<b>Widget Meshes and Unified Gadgets: Modern Strategies for "
                                           "Distributed Widgets</b> (Example Press, 2025)")

    def test_talk_bolds_its_venue(self):
        self.assertEqual(bold_title("DeveloperWeek Enterprise, Main Stage: &quot;Talk&quot; (2023)"),
                         "<b>DeveloperWeek Enterprise, Main Stage:</b> &quot;Talk&quot; (2023)")


if __name__ == "__main__":
    unittest.main()
