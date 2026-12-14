"""Offline test for `ac_lookup.py` reading the command index of Tapir >= 3.0.0 (groups split into parts).

Run from the skill folder:  python -m unittest discover -s tests -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

import ac_lookup  # noqa: E402


class GroupFilesTest(unittest.TestCase):
    def test_split_group_loads_its_parts(self):
        index = {"groups": [
            {"slug": "application", "json": "https://archicad-api.com/commands/application.json",
             "parts": [{"json": "https://archicad-api.com/commands/application-1.json"},
                       {"json": "https://archicad-api.com/commands/application-2.json"}]},
            {"slug": "zone", "json": "https://archicad-api.com/commands/zone.json"},
        ]}
        self.assertEqual(ac_lookup.group_files(index), [
            "commands/application-1.json", "commands/application-2.json", "commands/zone.json"])

    def test_unsplit_index_of_older_releases(self):
        index = {"groups": [{"slug": "element"}, {"slug": "layout", "parts": []}]}
        self.assertEqual(ac_lookup.group_files(index), ["commands/element.json", "commands/layout.json"])


if __name__ == "__main__":
    unittest.main()
