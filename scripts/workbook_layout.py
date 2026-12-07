"""Read-only, offline geometry checks for explicitly declared Excel report tables.

Uses saved OOXML row/column metadata, not rendered pixels. Never saves a workbook,
runs macros, refreshes links or recalculates formulas. No optional dependencies.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import itertools
import json
from pathlib import Path
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

from finance_tools import source_info, write_result


CHECKS = {"left", "right", "top", "bottom", "width", "height", "headerHeight",
          "bodyRowHeight", "metricColumns", "spacing"}
MAX_COLUMN, MAX_ROW = 16384, 1048576
MAX_XML_BYTES = 128 * 1024 * 1024


def _decimal(value, label):
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{label}: expected a finite nonnegative number") from exc
    if not result.is_finite() or result < 0 or result > 1000000:
        raise ValueError(f"{label}: expected a finite dimension between 0 and 1000000")
    return result


def _boolean(value, label):
    """Parse the XML Schema boolean forms used by OOXML visibility flags."""
    if value is None:
        return False
    if isinstance(value, str):
        value = value.strip()
        if value in ("1", "true"):
            return True
        if value in ("0", "false"):
            return False
    raise ValueError(f"{label}: expected an OOXML boolean (true, false, 1 or 0)")


def _integer(value, label, minimum=1, maximum=MAX_ROW):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{label}: expected integer from {minimum} to {maximum}")
    return value


def _keys(obj, allowed, required, label):
    if not isinstance(obj, dict) or set(obj) - allowed or required - set(obj):
        raise ValueError(f"{label}: expected keys {sorted(required)}, optional {sorted(allowed-required)}")


def _column(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Z]{1,3}", value):
        raise ValueError("Columns must be uppercase Excel letters, for example B or AA")
    result = 0
    for char in value:
        result = result * 26 + ord(char) - 64
    return _integer(result, "column", maximum=MAX_COLUMN)


def _range(value):
    if not isinstance(value, str):
        raise ValueError("Table range must be a string")
    match = re.fullmatch(r"([A-Z]{1,3})([1-9][0-9]*):([A-Z]{1,3})([1-9][0-9]*)", value or "")
    if not match:
        raise ValueError("Table ranges must be explicit rectangles, for example B4:F12")
    left, top, right, bottom = _column(match[1]), int(match[2]), _column(match[3]), int(match[4])
    _integer(top, "first row")
    _integer(bottom, "last row")
    if left > right or top > bottom:
        raise ValueError("Table ranges must run from top-left to bottom-right")
    return left, top, right, bottom


def validate_contract(contract):
    """Reject typos or ambiguous intent instead of silently ignoring checks."""
    _keys(contract, {"schemaVersion", "tables", "groups", "description"},
          {"schemaVersion", "tables", "groups"}, "contract")
    if type(contract["schemaVersion"]) is not int or contract["schemaVersion"] != 1:
        raise ValueError("Only layout contract schemaVersion 1 is supported")
    if not isinstance(contract["tables"], list) or not 1 <= len(contract["tables"]) <= 200:
        raise ValueError("Declare between 1 and 200 logical tables")
    if not isinstance(contract["groups"], list) or not 1 <= len(contract["groups"]) <= 200:
        raise ValueError("Declare between 1 and 200 alignment groups")
    tables = {}
    for table in contract["tables"]:
        _keys(table, {"id", "sheet", "range", "headerRows", "columns"},
              {"id", "sheet", "range"}, "table")
        if not isinstance(table["id"], str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", table["id"]):
            raise ValueError("Table ids must be short lowercase names with optional digits or hyphens")
        if table["id"] in tables or not isinstance(table["sheet"], str) or not table["sheet"]:
            raise ValueError("Table ids must be unique and each table needs an exact sheet name")
        bounds = _range(table["range"])
        _integer(table.get("headerRows", 1), "headerRows", maximum=bounds[3]-bounds[1]+1)
        columns = table.get("columns", {})
        if not isinstance(columns, dict):
            raise ValueError("Table columns must map semantic labels to Excel column letters")
        for label, column in columns.items():
            if not isinstance(label, str) or not label or not bounds[0] <= _column(column) <= bounds[2]:
                raise ValueError("Every semantic column must fall inside its declared table")
        tables[table["id"]] = {**table, "bounds": bounds, "headerRows": table.get("headerRows", 1),
                                "columns": columns}
    group_ids = set()
    for group in contract["groups"]:
        _keys(group, {"id", "tables", "layout", "checks", "gapRows"},
              {"id", "tables", "layout", "checks"}, "group")
        if not isinstance(group["id"], str) or not group["id"] or group["id"] in group_ids:
            raise ValueError("Group ids must be nonempty and unique")
        group_ids.add(group["id"])
        members = group["tables"]
        if (not isinstance(members, list) or not 2 <= len(members) <= 200
                or any(not isinstance(t, str) or t not in tables for t in members)
                or len(set(members)) != len(members)):
            raise ValueError("Each group needs at least two distinct declared table ids")
        if len({tables[t]["sheet"] for t in members}) != 1:
            raise ValueError("An alignment group must use a single worksheet grid")
        if group["layout"] not in ("stacked", "side_by_side"):
            raise ValueError("Group layout must be stacked or side_by_side")
        checks = group["checks"]
        if (not isinstance(checks, list) or not checks or any(not isinstance(c, str) or c not in CHECKS for c in checks)
                or len(set(checks)) != len(checks)):
            raise ValueError(f"Group checks must be a nonempty unique selection of {sorted(CHECKS)}")
        if "spacing" in checks and group["layout"] != "stacked":
            raise ValueError("spacing checks use intervening row gaps between stacked tables")
        if "gapRows" in group:
            _integer(group["gapRows"], "gapRows", minimum=0)
            if "spacing" not in checks:
                raise ValueError("gapRows requires a spacing check")
        if "metricColumns" in checks:
            labels = set(tables[members[0]]["columns"])
            if not labels or any(set(tables[t]["columns"]) != labels for t in members):
                raise ValueError("metricColumns requires the same nonempty semantic labels on each member")
        if "bodyRowHeight" in checks:
            no_body = [t for t in members if tables[t]["headerRows"] ==
                       tables[t]["bounds"][3] - tables[t]["bounds"][1] + 1]
            if no_body:
                raise ValueError("bodyRowHeight requires a body row in every member; "
                                 f"no body rows: {', '.join(no_body)}")
    return tables


@dataclass(frozen=True)
class Measure:
    known: Decimal = Decimal(0)
    defaults: int = 0

    def plus(self, other, multiplier=1):
        return Measure(self.known + other.known * multiplier, self.defaults + other.defaults * multiplier)

    def json(self):
        return {"known": str(self.known), "unresolvedDefaultDimensions": self.defaults}


class Axis:
    def __init__(self, default=None, default_hidden=False):
        self.visible_default = Measure(default) if default is not None else Measure(defaults=1)
        self.default = Measure() if default_hidden else self.visible_default
        self.overrides = {}

    def set(self, index, value, hidden=False):
        dimension = Measure() if hidden else Measure(value) if value is not None else self.visible_default
        if dimension != self.default:
            self.overrides[index] = dimension

    def span(self, start, stop):
        total = Measure().plus(self.default, stop-start)
        for index, value in self.overrides.items():
            if start <= index < stop:
                total = total.plus(value).plus(self.default, -1)
        return total

    def samples(self, start, stop):
        """One representative per saved height; do not enumerate a million blank rows."""
        samples, present = {}, []
        for index, value in self.overrides.items():
            if start <= index < stop:
                samples.setdefault(value, index)
                present.append(index)
        if stop-start > len(present):
            missing = start
            for index in sorted(present):
                if index > missing:
                    break
                missing = index+1
            samples.setdefault(self.default, missing)
        return samples


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _xml(archive, name):
    info = archive.getinfo(name)
    if info.file_size > MAX_XML_BYTES:
        raise ValueError(f"XML entry exceeds the {MAX_XML_BYTES}-byte inspection limit")
    return archive.open(name)


def _dimensions(archive, name):
    columns, rows = Axis(), Axis()
    claimed_columns = set()
    last_row = 0
    with _xml(archive, name) as stream:
        for _, element in ET.iterparse(stream, events=("end",)):
            tag, attr = _local(element.tag), element.attrib
            if tag == "sheetFormatPr":
                columns = Axis(_decimal(attr["defaultColWidth"], "default column width") if "defaultColWidth" in attr else None)
                rows = Axis(_decimal(attr["defaultRowHeight"], "default row height") if "defaultRowHeight" in attr else None,
                            default_hidden=_boolean(attr.get("zeroHeight"), "zeroHeight"))
            elif tag == "col":
                first, last = int(attr["min"]), int(attr["max"])
                _integer(first, "first column", maximum=MAX_COLUMN)
                _integer(last, "last column", minimum=first, maximum=MAX_COLUMN)
                width = _decimal(attr["width"], "column width") if "width" in attr else None
                hidden = _boolean(attr.get("hidden"), "column hidden")
                for index in range(first, last+1):
                    if index in claimed_columns:
                        raise ValueError("Overlapping column-dimension records require native Excel inspection")
                    claimed_columns.add(index)
                    columns.set(index, width, hidden)
            elif tag == "row":
                index = int(attr.get("r", last_row+1))
                _integer(index, "row")
                if index <= last_row:
                    raise ValueError("Duplicate or unordered row records require native Excel inspection")
                last_row = index
                height = _decimal(attr["ht"], "row height") if "ht" in attr else None
                rows.set(index, height, _boolean(attr.get("hidden"), "row hidden"))
            element.clear()
    return columns, rows


def _sheets(archive, required):
    names = archive.namelist()
    if len(names) != len(set(names)):
        raise ValueError("Ambiguous duplicate ZIP entries")
    with _xml(archive, "xl/_rels/workbook.xml.rels") as stream:
        relations = ET.parse(stream).getroot()
    targets = {}
    for rel in relations:
        if not rel.get("Type", "").endswith("/worksheet") or rel.get("TargetMode") == "External":
            continue
        target = rel.get("Target", "")
        name = posixpath.normpath(target.lstrip("/") if target.startswith("/") else posixpath.join("xl", target))
        if not name.startswith("xl/") or "\\" in name:
            raise ValueError("Unsupported worksheet relationship target")
        targets[rel.get("Id")] = name
    with _xml(archive, "xl/workbook.xml") as stream:
        workbook = ET.parse(stream).getroot()
    sheets = {}
    for element in workbook.iter():
        if _local(element.tag) != "sheet" or element.get("name") not in required:
            continue
        name = element.get("name")
        relation = next((v for k, v in element.attrib.items() if _local(k) == "id"), None)
        if relation not in targets or name in sheets:
            raise ValueError("Ambiguous or unavailable worksheet relationship")
        columns, rows = _dimensions(archive, targets[relation])
        sheets[name] = {"columns": columns, "rows": rows, "visibility": element.get("state", "visible")}
    missing = required - set(sheets)
    if missing:
        raise ValueError(f"Declared worksheets were not found: {sorted(missing)}")
    return sheets


def _equal(measures):
    reference = measures[0]
    unknown = False
    for measure in measures[1:]:
        known = measure.known - reference.known
        defaults = measure.defaults - reference.defaults
        if not defaults:
            if known:
                return "fail"
        elif (known >= 0 and defaults > 0) or (known <= 0 and defaults < 0):
            # Visible unspecified default dimensions are positive; hidden axes were zeroed.
            return "fail"
        else:
            unknown = True
    return "unknown" if unknown else "pass"


def audit(path: Path, contract: dict) -> dict:
    tables = validate_contract(contract)
    if path.suffix.lower() not in (".xlsx", ".xlsm"):
        raise ValueError("Use .xlsx or .xlsm; legacy workbooks are not converted")
    before = source_info(path)
    with zipfile.ZipFile(path) as archive:
        sheets = _sheets(archive, {t["sheet"] for t in tables.values()})
    checks, geometry = [], []
    for table in tables.values():
        left, top, right, bottom = table["bounds"]
        sheet = sheets[table["sheet"]]
        width, height = sheet["columns"].span(left, right+1), sheet["rows"].span(top, bottom+1)
        geometry.append({"id": table["id"], "sheet": table["sheet"], "range": table["range"],
                         "savedWidthCharacterUnits": width.json(), "savedHeightPoints": height.json()})
        if sheet["visibility"] != "visible":
            checks.append({"check": "visibility", "tables": [table["id"]], "status": "unknown",
                           "detail": "Declared worksheet is hidden; no rendered inspection occurred"})
        if width == Measure() or height == Measure():
            checks.append({"check": "visibility", "tables": [table["id"]], "status": "fail",
                           "detail": "Declared table has zero saved visible width or height"})
    for a, b in itertools.combinations(tables.values(), 2):
        if a["sheet"] != b["sheet"]:
            continue
        al, at, ar, ab = a["bounds"]
        bl, bt, br, bb = b["bounds"]
        if max(al, bl) <= min(ar, br) and max(at, bt) <= min(ab, bb):
            checks.append({"check": "overlap", "tables": [a["id"], b["id"]], "status": "fail",
                           "detail": "Declared logical table cell ranges overlap"})
    for group in contract["groups"]:
        members = [tables[t] for t in group["tables"]]
        sheet = sheets[members[0]["sheet"]]
        for check in group["checks"]:
            item = {"group": group["id"], "check": check, "tables": group["tables"]}
            if check == "spacing":
                ordered = sorted(members, key=lambda t: t["bounds"][1])
                gaps = [b["bounds"][1] - a["bounds"][3] - 1 for a, b in zip(ordered, ordered[1:])]
                if any(gap < 0 for gap in gaps):
                    status = "fail"
                elif "gapRows" in group:
                    status = "pass" if all(gap == group["gapRows"] for gap in gaps) else "fail"
                else:
                    status = "pass" if len(set(gaps)) == 1 else "fail"
                measures = [sheet["rows"].span(a["bounds"][3]+1, b["bounds"][1])
                            for a, b in zip(ordered, ordered[1:]) if b["bounds"][1] > a["bounds"][3]]
                if status == "pass" and len(measures) > 1:
                    status = _equal(measures)
                item.update(status=status, interTableRowGaps=gaps,
                            gapContentInspection="not performed",
                            savedGapPoints=[m.json() for m in measures])
            else:
                measures, labels = [], []
                for table in members:
                    left, top, right, bottom = table["bounds"]
                    cols, rows = sheet["columns"], sheet["rows"]
                    if check in ("left", "right"):
                        measure = cols.span(1, left if check == "left" else right+1)
                    elif check in ("top", "bottom"):
                        measure = rows.span(1, top if check == "top" else bottom+1)
                    elif check == "width":
                        measure = cols.span(left, right+1)
                    elif check == "height":
                        measure = rows.span(top, bottom+1)
                    elif check == "headerHeight":
                        measure = rows.span(top, top+table["headerRows"])
                    elif check == "bodyRowHeight":
                        for value, index in rows.samples(top+table["headerRows"], bottom+1).items():
                            measures.append(value)
                            labels.append(f"{table['id']}:row:{index}")
                        continue
                    elif check == "metricColumns":
                        continue
                    measures.append(measure)
                    labels.append(table["id"])
                if check == "metricColumns":
                    results = {}
                    for label in sorted(members[0]["columns"]):
                        positions = [sheet["columns"].span(1, _column(t["columns"][label])+1) for t in members]
                        results[label] = {"status": _equal(positions), "savedRightEdges": [m.json() for m in positions]}
                    statuses = [v["status"] for v in results.values()]
                    item.update(status="fail" if "fail" in statuses else "unknown" if "unknown" in statuses else "pass",
                                metrics=results)
                else:
                    item.update(status=_equal(measures) if measures else "unknown",
                                measurements=[{"location": label, **measure.json()} for label, measure in zip(labels, measures)])
            checks.append(item)
    if source_info(path) != before:
        raise ValueError("Workbook changed while being inspected; use a stable copy")
    statuses = [c["status"] for c in checks]
    return {"operation": "workbook-layout", "source": before, "contractSchemaVersion": 1,
            "status": "fail" if "fail" in statuses else "incomplete" if "unknown" in statuses else "pass",
            "evidence": "saved OOXML structural geometry; not native rendered measurement",
            "tables": geometry, "checks": checks, "recalculation": "not performed",
            "limits": ["Only declared table ranges and requested relationships are checked; table semantics are not inferred.",
                       "Spacing counts intervening rows and their saved heights; cell-content emptiness is not inspected.",
                       "Column widths are character-unit proxies, not pixels. Missing default dimensions remain symbolic.",
                       "Row heights are saved point values; native auto-fit, fonts, zoom and pagination can change appearance.",
                       "Clipping, colors, charts, floating objects, merged-cell text and overall visual quality need native review.",
                       "Formulas, values, caches, macros, connections and financial correctness are not evaluated."]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--contract", type=Path, required=True, help="Explicit local table ranges and alignment checks")
    parser.add_argument("--output", type=Path, help="Optional new private JSON file; an existing path is never overwritten")
    args = parser.parse_args()
    try:
        contract_before = source_info(args.contract)
        result = audit(args.file, json.loads(args.contract.read_text(encoding="utf-8")))
        if source_info(args.contract) != contract_before:
            raise ValueError("Layout contract changed while being inspected")
        result["contract"] = contract_before
        write_result(result, args.output)
        return {"pass": 0, "fail": 1, "incomplete": 3}[result["status"]]
    except (ValueError, OSError, KeyError, TypeError, ET.ParseError, zipfile.BadZipFile) as exc:
        print(f"Layout inspection stopped: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
