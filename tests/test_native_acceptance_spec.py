"""Check the publicly invented native acceptance case specification, not host outcomes."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import evaluation


class NativeAcceptanceSpecTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "evaluations/native-acceptance.json").read_text(encoding="utf-8"))
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "evaluations").mkdir()
        self.path = self.root / "evaluations/native-acceptance.json"

    def validate(self, data):
        self.path.write_text(json.dumps(data), encoding="utf-8")
        return evaluation.validate_native_acceptance(self.root)

    def test_current_manifest_requires_complete_distinct_unexecuted_coverage(self):
        result = evaluation.validate_native_acceptance(ROOT)
        self.assertEqual(result["specificationCases"], 5)
        self.assertEqual(set(result["coverage"]), evaluation.NATIVE_COVERAGE)
        self.assertEqual(result["nativeRunRecords"], 0)
        self.assertEqual(result["status"], evaluation.NATIVE_STATUS)
        self.assertEqual(len(result["sha256"]), 64)

    def test_spec_does_not_claim_native_results(self):
        for status in ("completed", "passed", "prepared-unrun", "not-executed-but-passed", None):
            data = copy.deepcopy(self.data)
            data["status"] = status
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "unexecuted"):
                self.validate(data)
        for field in ("passed", "measuredImprovement", "executedAt", "runs"):
            data = copy.deepcopy(self.data)
            data[field] = []
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "fields"):
                self.validate(data)
        data = copy.deepcopy(self.data)
        data["cases"][0]["response"] = {"passed": True}
        with self.assertRaisesRegex(ValueError, "fields"):
            self.validate(data)

    def test_missing_schema_wrong_kind_and_weakened_scoring_are_rejected(self):
        for change in (lambda d: d.pop("schemaVersion"),
                       lambda d: d.__setitem__("schemaVersion", True),
                       lambda d: d.__setitem__("schemaVersion", 2),
                       lambda d: d.__setitem__("kind", "public-development-kit"),
                       lambda d: d.__setitem__("scoring", "Unexecuted cases pass automatically.")):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                self.validate(data)

    def test_missing_repeated_and_unknown_coverage_cannot_pass(self):
        for change in (lambda d: d["cases"].pop(),
                       lambda d: d["cases"][0].pop("coverage"),
                       lambda d: d["cases"][0].__setitem__("coverage", "unknown-category"),
                       lambda d: d["cases"][1].__setitem__("coverage", d["cases"][0]["coverage"]),
                       lambda d: d["cases"][1].__setitem__("id", d["cases"][0]["id"])):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                self.validate(data)

    def test_blank_malformed_or_duplicate_acceptance_criteria_are_rejected(self):
        for field in ("inputs", "mustPreserve", "success", "failure"):
            for invalid in ([], [" "], "a sentence instead of criteria", [True], ["same", "same"]):
                data = copy.deepcopy(self.data)
                data["cases"][0][field] = invalid
                with self.subTest(field=field, invalid=invalid), self.assertRaises(ValueError):
                    self.validate(data)
        data = copy.deepcopy(self.data)
        data["cases"][0]["objective"] = " "
        with self.assertRaises(ValueError):
            self.validate(data)

    def test_strict_json_rejects_duplicate_keys_and_nonfinite_values(self):
        for contents in ('{"schemaVersion":1,"schemaVersion":1}', '{"schemaVersion":NaN}'):
            self.path.write_text(contents)
            with self.assertRaises(ValueError):
                evaluation.validate_native_acceptance(self.root)

    def test_optional_absence_supports_historical_kits_but_required_check_fails(self):
        self.assertIsNone(evaluation.validate_native_acceptance(self.root, required=False))
        with self.assertRaisesRegex(ValueError, "Missing"):
            evaluation.validate_native_acceptance(self.root)
        shutil.copytree(ROOT / "evaluations", self.root / "evaluations", dirs_exist_ok=True)
        self.path.unlink()
        result = evaluation.validate_kit(self.root)
        self.assertEqual(result["uniqueCases"], 5)
        self.assertIsNone(result["nativeAcceptanceSpecification"])

    def test_valid_companion_does_not_expand_benchmark_schedules_hashes_or_runs(self):
        shutil.copytree(ROOT / "evaluations", self.root / "evaluations", dirs_exist_ok=True)
        with_spec = evaluation.validate_kit(self.root)
        environment = {"hostSurface": "synthetic-test", "model": "unknown", "toolSettings": "unknown",
                       "packageVersion": "unknown", "packageSha256": "unknown"}
        plan_with = evaluation.init_plan(self.root, environment, repetitions=1, seed=0)
        self.path.unlink()
        without_spec = evaluation.validate_kit(self.root)
        self.assertEqual(with_spec["kitSha256"], without_spec["kitSha256"])
        for field in ("uniqueCases", "fixtureFiles", "nativeRunRecords"):
            self.assertEqual(with_spec[field], without_spec[field])
        self.assertEqual(plan_with, evaluation.init_plan(self.root, environment, repetitions=1, seed=0))
        self.assertEqual(len(plan_with["runs"]), 10)
        self.assertTrue(all(r["status"] == "not-run" for r in plan_with["runs"]))

    def test_only_exact_validated_companion_is_allowed_and_public_results_stay_forbidden(self):
        shutil.copytree(ROOT / "evaluations", self.root / "evaluations", dirs_exist_ok=True)
        evaluation.load_kit(self.root)
        extra = self.root / "evaluations/native-results.json"
        extra.write_text('{"passed": 5}')
        with self.assertRaisesRegex(ValueError, "Unexpected evaluation file"):
            evaluation.load_kit(self.root)
        extra.unlink()
        data = copy.deepcopy(self.data)
        data["cases"][0]["success"] = []
        self.path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "success"):
            evaluation.load_kit(self.root)

    def test_linked_native_specification_is_rejected_even_when_optional(self):
        self.path.symlink_to(ROOT / "evaluations/native-acceptance.json")
        with self.assertRaisesRegex(ValueError, "Linked"):
            evaluation.validate_native_acceptance(self.root, required=False)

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
