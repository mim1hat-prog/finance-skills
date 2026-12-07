"""Synthetic OOXML cases for the read-only layout contract checker."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from workbook_layout import audit, validate_contract


ROOT = Path(__file__).resolve().parents[1]
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RELS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def contract():
    return {
        "schemaVersion": 1,
        "tables": [
            {"id": "monthly", "sheet": "Report", "range": "B4:F10", "headerRows": 1,
             "columns": {"ACT": "D", "BP": "E", "variance": "F"}},
            {"id": "forecast", "sheet": "Report", "range": "B13:F19", "headerRows": 1,
             "columns": {"ACT": "D", "BP": "E", "variance": "F"}},
        ],
        "groups": [{"id": "stack", "tables": ["monthly", "forecast"], "layout": "stacked",
                    "checks": ["left", "right", "headerHeight", "metricColumns", "spacing"], "gapRows": 2}],
    }


def fixture(path, *, columns='<col min="2" max="6" width="12" customWidth="1"/>',
            rows='<row r="4" ht="24" customHeight="1"/><row r="13" ht="24" customHeight="1"/>',
            defaults='defaultColWidth="10" defaultRowHeight="15"', visibility="visible"):
    """Minimal package contains a formula and opaque extras the helper must not rewrite."""
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("xl/workbook.xml",
                         f'<workbook xmlns="{NS}" xmlns:r="{RELS}"><sheets>'
                         f'<sheet name="Report" sheetId="1" r:id="rId1" state="{visibility}"/>'
                         '</sheets></workbook>')
        archive.writestr("xl/_rels/workbook.xml.rels",
                         f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                         f'<Relationship Id="rId1" Type="{RELS}/worksheet" Target="worksheets/sheet1.xml"/>'
                         f'<Relationship Id="external" Type="{RELS}/externalLink" Target="https://invalid.example/data" TargetMode="External"/>'
                         '</Relationships>')
        archive.writestr("xl/worksheets/sheet1.xml",
                         f'<worksheet xmlns="{NS}"><sheetFormatPr {defaults}/>'
                         f'<cols>{columns}</cols><sheetData>{rows}'
                         '<row r="100"><c r="A100"><f>1+1</f><v>2</v></c></row>'
                         '</sheetData></worksheet>')
        archive.writestr("xl/vbaProject.bin", b"opaque-macro-preservation-fixture")
        archive.writestr("unrelated.bin", b"\x00\xff\x01")


class LayoutChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "report.xlsx"

    def by_check(self, result, name):
        return [item for item in result["checks"] if item["check"] == name]

    def test_aligned_tables_pass_saved_geometry_and_preserve_all_bytes(self):
        fixture(self.path)
        before = self.path.read_bytes()
        result = audit(self.path, contract())
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["tables"][0]["savedWidthCharacterUnits"]["known"], "60")
        self.assertEqual(result["tables"][0]["savedHeightPoints"]["known"], "114")
        self.assertEqual(result["recalculation"], "not performed")
        self.assertIn("not native rendered", result["evidence"])
        self.assertEqual(self.path.read_bytes(), before)
        self.assertNotIn("1+1", json.dumps(result))

    def test_shifted_table_and_comparable_metric_columns_fail(self):
        fixture(self.path)
        spec = contract()
        spec["tables"][1].update(range="C13:G19", columns={"ACT": "E", "BP": "F", "variance": "G"})
        result = audit(self.path, spec)
        self.assertEqual(result["status"], "fail")
        for name in ("left", "right", "metricColumns"):
            self.assertEqual(self.by_check(result, name)[0]["status"], "fail")

    def test_one_global_column_grid_applies_to_both_stacked_tables(self):
        fixture(self.path, columns='<col min="2" max="2" width="30"/><col min="3" max="6" width="8.5"/>')
        result = audit(self.path, contract())
        self.assertEqual(result["status"], "pass")
        self.assertEqual([t["savedWidthCharacterUnits"]["known"] for t in result["tables"]], ["64.0", "64.0"])

    def test_equal_cell_counts_do_not_establish_equal_width(self):
        fixture(self.path, columns='<col min="2" max="3" width="12"/><col min="5" max="6" width="18"/>')
        spec = contract()
        spec["tables"] = [{"id": "left", "sheet": "Report", "range": "B4:C10"},
                          {"id": "right", "sheet": "Report", "range": "E4:F10"}]
        spec["groups"] = [{"id": "pair", "tables": ["left", "right"], "layout": "side_by_side", "checks": ["top", "width"]}]
        result = audit(self.path, spec)
        self.assertEqual(self.by_check(result, "top")[0]["status"], "pass")
        self.assertEqual(self.by_check(result, "width")[0]["status"], "fail")

    def test_missing_default_width_never_becomes_an_invented_pixel_measurement(self):
        fixture(self.path, columns='<col min="2" max="3" width="12"/>', defaults='defaultRowHeight="15"')
        spec = contract()
        spec["tables"] = [{"id": "left", "sheet": "Report", "range": "B4:C10"},
                          {"id": "right", "sheet": "Report", "range": "E4:F10"}]
        spec["groups"] = [{"id": "pair", "tables": ["left", "right"], "layout": "side_by_side", "checks": ["width"]}]
        result = audit(self.path, spec)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(self.by_check(result, "width")[0]["status"], "unknown")
        self.assertEqual(result["tables"][1]["savedWidthCharacterUnits"]["unresolvedDefaultDimensions"], 2)

    def test_shared_boundaries_can_be_verified_when_default_width_is_unspecified(self):
        fixture(self.path, columns="", defaults='defaultRowHeight="15"')
        result = audit(self.path, contract())
        self.assertEqual(result["status"], "pass")
        self.assertGreater(result["tables"][0]["savedWidthCharacterUnits"]["unresolvedDefaultDimensions"], 0)

    def test_hidden_column_is_zero_width_in_the_shared_grid(self):
        fixture(self.path, columns='<col min="2" max="2" width="25" hidden="1"/><col min="3" max="6" width="12"/>')
        spec = contract()
        spec["tables"][1]["range"] = "C13:F19"
        result = audit(self.path, spec)
        self.assertEqual(self.by_check(result, "left")[0]["status"], "pass")

    def test_ooxml_boolean_spellings_preserve_row_column_and_default_visibility(self):
        for flag in ("row", "column", "zeroHeight"):
            observations = {}
            for value in ("1", "true", "0", "false"):
                with self.subTest(flag=flag, value=value):
                    options = {}
                    if flag == "row":
                        options["rows"] = ('<row r="4" ht="24"/>'
                                           f'<row r="13" ht="24" hidden="{value}"/>')
                    elif flag == "column":
                        options["columns"] = f'<col min="2" max="6" width="12" hidden="{value}"/>'
                    else:
                        options.update(rows="", defaults=('defaultColWidth="10" defaultRowHeight="15" '
                                                          f'zeroHeight="{value}"'))
                    fixture(self.path, **options)
                    result = audit(self.path, contract())
                    observations[value] = (result["tables"], result["checks"])
                    self.assertEqual(result["status"], "fail" if value in ("1", "true") else "pass")
            self.assertEqual(observations["1"], observations["true"])
            self.assertEqual(observations["0"], observations["false"])

    def test_invalid_visibility_booleans_stop_instead_of_assuming_visible(self):
        for flag in ("row", "column", "zeroHeight"):
            for value in ("yes", "2", "True", ""):
                with self.subTest(flag=flag, value=value):
                    options = {}
                    if flag == "row":
                        options["rows"] = f'<row r="4" ht="24" hidden="{value}"/><row r="13" ht="24"/>'
                    elif flag == "column":
                        options["columns"] = f'<col min="2" max="6" width="12" hidden="{value}"/>'
                    else:
                        options["defaults"] = ('defaultColWidth="10" defaultRowHeight="15" '
                                               f'zeroHeight="{value}"')
                    fixture(self.path, **options)
                    with self.assertRaisesRegex(ValueError, "OOXML boolean"):
                        audit(self.path, contract())

    def test_different_header_heights_are_detected(self):
        fixture(self.path, rows='<row r="4" ht="24"/><row r="13" ht="30"/>')
        self.assertEqual(self.by_check(audit(self.path, contract()), "headerHeight")[0]["status"], "fail")

    def test_body_row_height_is_opt_in_and_checks_actual_dimensions(self):
        fixture(self.path, rows='<row r="4" ht="24"/><row r="7" ht="25"/><row r="13" ht="24"/>')
        spec = contract()
        self.assertEqual(audit(self.path, spec)["status"], "pass")
        spec["groups"][0]["checks"].append("bodyRowHeight")
        self.assertEqual(self.by_check(audit(self.path, spec), "bodyRowHeight")[0]["status"], "fail")

    def test_body_row_height_rejects_a_member_with_only_header_rows(self):
        fixture(self.path)
        spec = contract()
        spec["tables"][0]["range"] = "B4:F4"
        spec["groups"][0]["checks"] = ["bodyRowHeight"]
        del spec["groups"][0]["gapRows"]
        with self.assertRaisesRegex(ValueError, "bodyRowHeight.*no body rows: monthly"):
            audit(self.path, spec)
        # Multiple header rows consuming the full table are equally unsupported.
        spec["tables"][0].update(range="B4:F10", headerRows=7)
        with self.assertRaisesRegex(ValueError, "no body rows: monthly"):
            validate_contract(spec)

    def test_identical_inter_table_row_counts_can_still_have_unequal_saved_spacing(self):
        fixture(self.path, rows='<row r="4" ht="24"/><row r="11" ht="30"/><row r="13" ht="24"/><row r="22" ht="24"/>')
        spec = contract()
        third = copy.deepcopy(spec["tables"][1])
        third.update(id="annual", range="B22:F28")
        spec["tables"].append(third)
        spec["groups"][0]["tables"].append("annual")
        item = self.by_check(audit(self.path, spec), "spacing")[0]
        self.assertEqual(item["interTableRowGaps"], [2, 2])
        self.assertEqual(item["status"], "fail")

    def test_spacing_does_not_claim_intervening_rows_are_empty(self):
        fixture(self.path, rows=('<row r="4" ht="24"/>'
                                '<row r="11"><c r="B11" t="inlineStr"><is>'
                                '<t>Populated gap row</t></is></c></row>'
                                '<row r="13" ht="24"/>'))
        result = audit(self.path, contract())
        item = self.by_check(result, "spacing")[0]
        self.assertEqual(item["status"], "pass")
        self.assertEqual(item["interTableRowGaps"], [2])
        self.assertEqual(item["gapContentInspection"], "not performed")
        self.assertNotIn("blankRowGaps", item)
        self.assertTrue(any("emptiness is not inspected" in limit for limit in result["limits"]))
        self.assertNotIn("Populated gap row", json.dumps(result))

    def test_incorrect_blank_row_count_and_overlapping_tables_fail(self):
        fixture(self.path)
        spec = contract()
        spec["tables"][1]["range"] = "B8:F14"
        result = audit(self.path, spec)
        self.assertEqual(self.by_check(result, "overlap")[0]["status"], "fail")
        self.assertEqual(self.by_check(result, "spacing")[0]["status"], "fail")

    def test_hidden_sheet_is_incomplete_and_collapsed_table_is_failure(self):
        fixture(self.path, visibility="hidden")
        self.assertEqual(audit(self.path, contract())["status"], "incomplete")
        fixture(self.path, columns='<col min="2" max="6" width="12" hidden="1"/>')
        self.assertEqual(audit(self.path, contract())["status"], "fail")

    def test_ambiguous_column_metadata_and_missing_sheet_stop_inspection(self):
        fixture(self.path, columns='<col min="2" max="4" width="12"/><col min="3" max="6" width="8"/>')
        with self.assertRaisesRegex(ValueError, "Overlapping column"):
            audit(self.path, contract())
        fixture(self.path)
        spec = contract()
        for table in spec["tables"]:
            table["sheet"] = "Missing"
        with self.assertRaisesRegex(ValueError, "not found"):
            audit(self.path, spec)

    def test_contract_typos_and_undeclared_metrics_are_rejected(self):
        spec = contract()
        spec["groups"][0]["checks"].append("pixelPerfect")
        with self.assertRaises(ValueError):
            validate_contract(spec)
        spec = contract()
        spec["tables"][1]["columns"]["ACT"] = "A"
        with self.assertRaises(ValueError):
            validate_contract(spec)
        spec = contract()
        del spec["tables"][1]["columns"]["BP"]
        with self.assertRaises(ValueError):
            validate_contract(spec)

    def test_changed_input_is_not_reported_as_pass(self):
        fixture(self.path)
        with patch("workbook_layout.source_info", side_effect=[{"sha256": "before"}, {"sha256": "after"}]):
            with self.assertRaisesRegex(ValueError, "changed"):
                audit(self.path, contract())

    def test_cli_exit_codes_and_refusal_to_overwrite(self):
        fixture(self.path)
        spec_path = Path(self.tmp.name) / "contract.json"
        output = Path(self.tmp.name) / "result.json"
        spec_path.write_text(json.dumps(contract()), encoding="utf-8")
        command = [sys.executable, str(ROOT / "scripts/workbook_layout.py"), str(self.path), "--contract", str(spec_path)]
        result = subprocess.run(command+ ["--output", str(output)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(output.read_text())["status"], "pass")
        existing = output.read_bytes()
        self.assertEqual(subprocess.run(command+["--output", str(output)], capture_output=True).returncode, 2)
        self.assertEqual(output.read_bytes(), existing)
        spec = contract()
        spec["groups"][0]["gapRows"] = 1
        spec_path.write_text(json.dumps(spec))
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)
        fixture(self.path, visibility="hidden")
        spec_path.write_text(json.dumps(contract()))
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 3)

    def test_shipped_synthetic_contract_is_valid(self):
        spec = json.loads((ROOT / "examples/layout-contract.json").read_text())
        validate_contract(spec)
        fixture(self.path)
        self.assertEqual(audit(self.path, spec)["status"], "pass")


if __name__ == "__main__":
    unittest.main()
