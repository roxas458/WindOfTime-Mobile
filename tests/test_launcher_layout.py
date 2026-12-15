import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = "{http://schemas.android.com/apk/res/android}"

class LauncherLayoutTests(unittest.TestCase):
    def test_native_launcher_retains_wiring(self):
        patches = json.loads((ROOT / "compatibility/android-patches.json").read_text(encoding="utf-8"))
        path = "android/app/src/main/res/layout/activity_launcher.xml"
        previous, current = patches[path][-1]
        old = ET.fromstring(previous)
        new = ET.fromstring(current)
        ids = lambda x: [node.get(NS+"id") for node in x.iter() if node.get(NS+"id")]
        self.assertTrue(set(ids(old)).issubset(ids(new)))
        self.assertEqual(len(ids(new)), len(set(ids(new))))
        self.assertNotIn("Port by", current)
        self.assertEqual(new.tag, "LinearLayout")
        footer = list(new)[-1]
        self.assertIn("@+id/btn_start_game", ids(footer))
        self.assertIn("@+id/btn_start_new_game", ids(footer))

if __name__ == "__main__":
    unittest.main()
