import tempfile
import unittest
from pathlib import Path
from tools.inspect_ui_layouts import inspect, inspect_xml

class UILayoutTests(unittest.TestCase):
    def test_geometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "menu.xml"
            p.write_text('<menu><item x="nan" width="-2"/><hud width="1200"/></menu>')
            result = inspect_xml(p)
            self.assertEqual(result["status"], "parsed")
            self.assertEqual(len(result["issues"]), 3)

    def test_engine_includes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "hud.xml"
            p.write_text('#include "shared.xml"\n<hud/>')
            self.assertEqual(inspect_xml(p)["status"], "requires-engine-preprocessing")

    def test_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ui = root / "gamedata/configs/ui"
            ui.mkdir(parents=True)
            (ui / "menu.xml").write_text("<menu/>")
            (ui / "menu_16.xml").write_text("<menu/>")
            result = inspect(root)
            normal = next(item for item in result["layouts"] if item["path"].endswith("/menu.xml"))
            self.assertTrue(normal["widescreen_loose_variant"])
            self.assertFalse(result["campaign_verified"])

if __name__ == "__main__":
    unittest.main()
