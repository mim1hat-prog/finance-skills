"""Check the publicly invented native acceptance case specification, not host outcomes."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NativeAcceptanceSpecTests(unittest.TestCase):
    def test_manifest_has_complete_distinct_cases(self):
        path = ROOT / "evaluations" / "native-acceptance.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(1, data["schemaVersion"])
        self.assertIn("not-executed", data["status"])
        ids = [case["id"] for case in data["cases"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual({"excel-complete-redesign", "excel-resume-interruption",
                          "powerpoint-full-design", "mixed-source-reconciliation"}, set(ids))
        for case in data["cases"]:
            for field in ("host", "mode", "objective"):
                self.assertIsInstance(case[field], str)
                self.assertTrue(case[field])
            for field in ("inputs", "mustPreserve", "success", "failure"):
                self.assertIsInstance(case[field], list)
                self.assertGreater(len(case[field]), 0)

    def test_spec_does_not_claim_native_results(self):
        data = json.loads((ROOT / "evaluations" / "native-acceptance.json").read_text(encoding="utf-8"))
        self.assertNotIn("passed", data)
        self.assertNotIn("measuredImprovement", data)
        self.assertIn("unexecuted", data["scoring"])

    def test_skill_instructions_keep_preservation_boundary(self):
        sheet = (ROOT / "skills" / "spreadsheet-design" / "SKILL.md").read_text(encoding="utf-8")
        slides = (ROOT / "skills" / "presentation-design" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Resumable multi-sheet redesign", sheet)
        self.assertIn("HC", sheet)
        self.assertIn("PC", sheet)
        self.assertIn("Multi-slide completeness", slides)
        self.assertIn("do not", sheet.lower())
        self.assertIn("preserve", slides.lower())


if __name__ == "__main__":
    unittest.main()
