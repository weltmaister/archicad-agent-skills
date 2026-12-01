"""Offline tests for `ac_lookup.py fields` (field coverage of archicad-api.com).

Run from the skill folder:  python -m unittest discover -s tests -v
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

import ac_lookup  # noqa: E402

SAMPLE = {
    "generatedAt": "2026-11-29 10:05 UTC",
    "devkit": 30,
    "counts": {},
    "types": [
        {"struct": "API_WallType", "members": ["wall"], "fields": [
            {"path": "thickness", "kind": "Real", "readOnly": False, "variant": None, "status": "key, written"},
            {"path": "refInd", "kind": "SignedInt", "readOnly": False, "variant": None, "status": "generic only"},
            {"path": "flipped", "kind": "Bool", "readOnly": False, "variant": None, "status": "key, read"},
        ]},
        {"struct": "API_RoofType", "members": ["roof"], "fields": [
            {"path": "shellBase.edgeTrim.sideAngle", "kind": "Real", "readOnly": False, "variant": None,
             "status": "generic only"},
        ]},
        {"struct": "API_RailingRailEndType", "members": ["railingToprailEnd", "railingRailEnd"], "fields": [
            {"path": "segmentData.x", "kind": "Real", "readOnly": False, "variant": None, "status": "not needed",
             "reason": "placed segments are their own elements"},
        ]},
    ],
}


class FieldsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = ac_lookup.DATA
        ac_lookup.DATA = Path(self.tmp.name)
        (ac_lookup.DATA / "field-coverage.json").write_text(json.dumps(SAMPLE), encoding="utf-8")

    def tearDown(self):
        ac_lookup.DATA = self.old
        self.tmp.cleanup()

    def run_fields(self, type_, path=None, status=None, n=60):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ac_lookup.cmd_fields(SimpleNamespace(type=type_, path=path, status=status, n=n, refresh=False))
        return out.getvalue()

    def test_type_names_match_struct_and_member(self):
        types = SAMPLE["types"]
        for q in ("wall", "API_WallType", "WallType", "Wall"):
            self.assertEqual([t["struct"] for t in ac_lookup.match_types(types, q)], ["API_WallType"], q)
        self.assertEqual(ac_lookup.match_types(types, "railingRailEnd")[0]["struct"], "API_RailingRailEndType")
        self.assertEqual(len(ac_lookup.match_types(types, "all")), 3)

    def test_overview_lists_only_fields_needing_generic_commands(self):
        out = self.run_fields("wall")
        self.assertIn("refInd", out)
        self.assertIn("flipped", out)
        self.assertNotIn("thickness ", out)
        self.assertIn("generic only: 1", out)

    def test_path_regex_and_status_filter(self):
        out = self.run_fields("all", path="sideangle")
        self.assertIn("API_RoofType", out)
        self.assertNotIn("API_WallType", out)
        out = self.run_fields("all", status="needed")
        self.assertIn("placed segments are their own elements", out)
        self.assertNotIn("refInd", out)

    def test_cached_copy_is_used_without_network(self):
        ac_lookup.fetch = lambda *a, **k: (_ for _ in ()).throw(AssertionError("network used"))
        try:
            self.assertEqual(ac_lookup.field_coverage()["devkit"], 30)
        finally:
            import importlib
            importlib.reload(ac_lookup)
            ac_lookup.DATA = Path(self.tmp.name)

    def test_stale_cache_survives_offline_refresh(self):
        f = ac_lookup.DATA / "field-coverage.json"
        os.utime(f, (0, 0))
        orig = ac_lookup.fetch
        ac_lookup.fetch = lambda *a, **k: (_ for _ in ()).throw(OSError("offline"))
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(ac_lookup.field_coverage()["devkit"], 30)
            self.assertIn("offline", out.getvalue())
        finally:
            ac_lookup.fetch = orig


if __name__ == "__main__":
    unittest.main()
