import struct
import tempfile
import unittest
from pathlib import Path
from tools.resource_preflight import inspect_archive, resolve_reference, inspect

class PreflightTests(unittest.TestCase):
    def test_archive_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "gamedata.db0"
            p.write_bytes(struct.pack("<II", 1, 3) + b"abc")
            self.assertIsNone(inspect_archive(p)["structural_issue"])
            self.assertFalse(inspect_archive(p)["contents_verified"])
            p.write_bytes(struct.pack("<II", 1, 100) + b"x")
            self.assertEqual(inspect_archive(p)["structural_issue"], "chunk exceeds archive bounds")
    def test_case_and_path(self):
        index = {"gamedata/configs/foo.ltx": "gamedata/configs/Foo.ltx"}
        self.assertEqual(resolve_reference(index, "gamedata/configs", "foo.ltx"), "case-mismatch")
        self.assertEqual(resolve_reference(index, "gamedata/configs", "Foo.ltx"), "exact")
        self.assertEqual(resolve_reference(index, "gamedata", "../../outside"), "nonportable")
        self.assertEqual(resolve_reference(index, "gamedata", "missing.ltx"), "unknown-possibly-archived")
    def test_resource_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "gamedata/scripts").mkdir(parents=True)
            (root / "gamedata/scripts/test.script").write_text('require("module")\nfunction on_game_start() end\n')
            (root / "gamedata/configs").mkdir()
            (root / "gamedata/configs/system.ltx").write_text('#include "missing.ltx"\n')
            result = inspect(root)
            self.assertEqual(len(result["lua_import_candidates"]), 1)
            self.assertEqual(result["lua_event_candidates"][0]["candidate"], "on_game_start")
            self.assertEqual(result["include_references"][0]["status"], "unknown-possibly-archived")
            self.assertFalse(result["campaign_verified"])

if __name__ == "__main__":
    unittest.main()
