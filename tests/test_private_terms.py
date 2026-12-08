# No owner's name, place, employer or path in a tracked file: crewkit's denylist, with the list kept
# outside the repository (README, "Private terms"), and its structural check, which needs no list.
import unittest
from pathlib import Path

from crewkit.machine import denylist

ROOT = Path(__file__).resolve().parents[1]


class PrivateTerms(unittest.TestCase):
    def test_clean(self):
        denylist.assert_clean(self, ROOT)


if __name__ == "__main__":
    unittest.main()
