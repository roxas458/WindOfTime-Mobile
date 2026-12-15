import struct
import tempfile
import unittest
from pathlib import Path
from tools.inspect_world_assets import inspect_dds, inspect_model, inspect

class WorldAssetTests(unittest.TestCase):
    def test_dds_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sample.dds"
            h = bytearray(128)
            h[:4] = b"DDS "
            struct.pack_into("<7I", h, 4, 124, 0, 64, 128, 0, 0, 8)
            struct.pack_into("<I", h, 76, 32)
            h[84:88] = b"DXT1"
            p.write_bytes(h + b"x")
            self.assertIsNone(inspect_dds(p)["issue"])
            self.assertFalse(inspect_dds(p)["payload_decoded"])
            struct.pack_into("<I", h, 28, 99)
            p.write_bytes(h + b"x")
            self.assertIn("mip count", inspect_dds(p)["issue"])
            p.write_bytes(b"DDS ")
            self.assertIn("truncated", inspect_dds(p)["issue"])
    def test_model_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sample.ogf"
            p.write_bytes(struct.pack("<II", 1, 4) + b"test")
            self.assertEqual(inspect_model(p)["chunks"], 1)
            p.write_bytes(struct.pack("<II", 1, 999))
            self.assertIn("bounds", inspect_model(p)["issue"])
    def test_level_candidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            level = root / "gamedata/levels/test"
            level.mkdir(parents=True)
            (level / "level.ltx").write_text("[test]")
            (level / "level").write_bytes(b"fixture")
            result = inspect(root)
            self.assertTrue(result["levels"][0]["geometry_loose"])
            self.assertFalse(result["levels"][0]["collision_loose"])
            self.assertFalse(result["campaign_verified"])

if __name__ == "__main__":
    unittest.main()
