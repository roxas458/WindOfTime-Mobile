import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from tools.audit_compatibility import inventory
from tools.verify_apk import inspect_elf, verify, REQUIRED

def elf(machine=183, alignment=16384):
    data = bytearray(120)
    data[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<H", data, 18, machine)
    struct.pack_into("<Q", data, 32, 64)
    struct.pack_into("<HH", data, 54, 56, 1)
    struct.pack_into("<I", data, 64, 1)
    struct.pack_into("<Q", data, 112, alignment)
    return data

class CompatibilityTests(unittest.TestCase):
    def test_overlay_conflict_and_archive_uncertainty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mod, overlay = root / "mod", root / "overlay"
            (mod / "gamedata/scripts").mkdir(parents=True)
            (overlay / "scripts").mkdir(parents=True)
            (mod / "gamedata/scripts/story.script").write_bytes(b"mod")
            (overlay / "scripts/story.script").write_bytes(b"upstream")
            (overlay / "scripts/menu.script").write_bytes(b"menu")
            (mod / "gamedata.db0").write_bytes(b"archive")
            result = inventory(mod, overlay)
            self.assertEqual(result["overlay_counts"], {"unknown-archived-content":1,"conflicting-loose":1})
            self.assertFalse(result["archive_contents_inspected"])
            self.assertEqual((mod / "gamedata/scripts/story.script").read_bytes(), b"mod")
    def test_elf(self):
        self.assertEqual(inspect_elf(elf()), 16384)
        with self.assertRaises(ValueError):
            inspect_elf(elf(machine=62))
        with self.assertRaises(ValueError):
            inspect_elf(b"bad")
        with self.assertRaises(ValueError):
            inspect_elf(elf(alignment=12288))
        invalid = elf()
        struct.pack_into("<Q", invalid, 96, 999)
        with self.assertRaises(ValueError):
            inspect_elf(invalid)
    def test_apk(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.apk"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("AndroidManifest.xml", b"fixture")
                for name in REQUIRED:
                    z.writestr("lib/arm64-v8a/" + name, elf())
            self.assertEqual(verify(p)["below_16k"], [])
            with zipfile.ZipFile(p, "a") as z:
                z.writestr("lib/x86_64/libbad.so", elf(machine=62))
            with self.assertRaises(ValueError):
                verify(p)

if __name__ == "__main__":
    unittest.main()
