import tempfile
import unittest
from pathlib import Path
from tools.reviewed_overlay import apply, digest

class ReviewedOverlayTests(unittest.TestCase):
    def test_explicit_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile, overlay = root / "profile", root / "overlay"
            (profile / "gamedata/scripts").mkdir(parents=True)
            (overlay / "scripts").mkdir(parents=True)
            (profile / ".windof-time-profile").write_text("{}")
            old = profile / "gamedata/scripts/menu.script"
            new = overlay / "scripts/menu.script"
            old.write_bytes(b"old")
            new.write_bytes(b"new")
            entry = {"path": "gamedata/scripts/menu.script", "before_sha256": digest(old),
                     "after_sha256": digest(new), "review_note": "fixture review"}
            manifest = {"replacements": [entry]}
            self.assertFalse(apply(profile, overlay, manifest)["applied"])
            self.assertEqual(old.read_bytes(), b"old")
            self.assertTrue(apply(profile, overlay, manifest, True)["applied"])
            self.assertEqual(old.read_bytes(), b"new")
            with self.assertRaises(ValueError):
                apply(profile, overlay, manifest, True)

    def test_no_archive_shadowing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile, overlay = root / "profile", root / "overlay"
            profile.mkdir()
            overlay.mkdir()
            (profile / ".windof-time-profile").write_text("{}")
            entry = {"path": "gamedata/scripts/missing.script", "before_sha256": "0"*64,
                     "after_sha256": "0"*64, "review_note": "fixture"}
            with self.assertRaises(ValueError):
                apply(profile, overlay, {"replacements": [entry]}, True)

if __name__ == "__main__":
    unittest.main()
