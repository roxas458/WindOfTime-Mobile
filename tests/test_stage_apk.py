import json
import tempfile
import unittest
from pathlib import Path
from tools.stage_apk import candidate, check_badging

class StageApkTests(unittest.TestCase):
    def test_dynamic_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app-debug.apk").write_bytes(b"fixture")
            entry = {"outputFile": "app-debug.apk", "versionCode": 12,
                     "versionName": "0.6.1-dev", "filters": []}
            metadata = {"applicationId": "org.windof.mobile", "variantName": "debug",
                        "elements": [entry]}
            (root / "output-metadata.json").write_text(json.dumps(metadata))
            _, selected, name = candidate(root)
            self.assertEqual(name, "WindOfTime-Mobile-0.6.1-arm64.apk")
            check_badging("package: name='org.windof.mobile' versionCode='12' versionName='0.6.1-dev'", selected)
            with self.assertRaises(ValueError):
                check_badging("package: name='org.windof.mobile' versionCode='11' versionName='0.6.0-dev'", selected)
            entry["outputFile"] = "../other.apk"
            (root / "output-metadata.json").write_text(json.dumps(metadata))
            with self.assertRaises(ValueError):
                candidate(root)

if __name__ == "__main__":
    unittest.main()
