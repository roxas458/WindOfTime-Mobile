import unittest
from tools.runtime_report import analyze

class RuntimeReportTests(unittest.TestCase):
    def test_classifies_failures(self):
        result = analyze("dlopen failed\nLua error: test\nEGL_BAD_ALLOC\ntrim-memory level=10")
        self.assertEqual(result["counts"]["loader"], 1)
        self.assertEqual(result["counts"]["lua"], 1)
        self.assertEqual(result["counts"]["graphics"], 1)
        self.assertEqual(result["counts"]["memory"], 1)
        self.assertFalse(result["campaign_boot_verified"])

    def test_no_false_success(self):
        result = analyze("Engine starting\n")
        self.assertEqual(sum(result["counts"].values()), 0)
        self.assertFalse(result["campaign_boot_verified"])

if __name__ == "__main__":
    unittest.main()
