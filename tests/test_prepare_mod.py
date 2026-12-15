import tempfile
import unittest
from pathlib import Path
from tools.prepare_mod import merge_config, prepare

BASE = b"$app_data_root$ = true|false|$fs_root$|_appdata_\\\n$game_data$ = false|true|$fs_root$|gamedata\\\n$arch_dir$ = false|false|$fs_root$\n"
class ProfileTests(unittest.TestCase):
    def test_merge_preserves_custom(self):
        custom = BASE.split(b"$arch_dir$")[0] + b"; custom comment\n"
        result = merge_config(custom, BASE)
        self.assertIn(b"; custom comment", result)
        self.assertIn(b"$arch_dir$", result)
    def test_rejects_nonportable_path(self):
        with self.assertRaises(ValueError):
            merge_config(BASE.replace(b"_appdata_", b"C:\\data"), BASE)
    def test_stage_preserves_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "source"
            (src / "gamedata/scripts").mkdir(parents=True)
            (src / "gamedata/scripts/story.script").write_bytes(b"mod data")
            (src / "gamedata.db0").write_bytes(b"test archive")
            (src / "bin").mkdir()
            (src / "bin/xrGame.dll").write_bytes(b"windows")
            template = root / "fsgame.ltx"
            template.write_bytes(BASE)
            dst = root / "cop"
            info = prepare(src, dst, template)
            self.assertEqual(info["archives"], 1)
            self.assertEqual((dst / "gamedata/scripts/story.script").read_bytes(), b"mod data")
            self.assertFalse((dst / "bin").exists())
            self.assertTrue((dst / ".windof-time-profile").exists())
            with self.assertRaises(ValueError):
                prepare(src, dst, template)
    def test_no_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "source"
            src.mkdir()
            template = root / "fsgame.ltx"
            template.write_bytes(BASE)
            with self.assertRaises(ValueError):
                prepare(src, root / "cop", template)

if __name__ == "__main__":
    unittest.main()
