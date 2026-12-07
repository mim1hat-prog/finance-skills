# Fix and check Excel table alignment

Use the `spreadsheet-design` workflow when a workbook's tables do not line up. Inspect the actual ranges first and coordinate all affected sections on the worksheet's shared grid. This guide also documents an optional read-only local checker; importing a Markdown skill does not give Copilot access to local Python.

## Use the updated workflow in Excel

Replace the complete installed `finance-suite` folder with the updated Excel download, retain its reference files, wait for OneDrive synchronization and select Refresh in the host when that route is available. Then request:

> Use finance-suite's spreadsheet-design workflow to fix the misaligned tables in this workbook. Inspect the whole affected worksheet. Align related table edges, ACT/BP/CF columns, headers and spacing using coordinated column widths and row heights. Preserve formulas, values and workbook structures. Verify dimensions and inspect the actual view when possible. Identify any relocation conflict or unperformed visual check. Do not create audit tabs.

Column widths apply to entire columns; row heights apply to entire rows. Repeated AutoFit of independent tables can change earlier sections. A table placed in a different starting column may require a structural move; formatting authorization alone does not permit that move. Complete the safe formatting changes and identify the exact unresolved conflict.

## Optional local checker

From the extracted full project in an approved Python 3.10+ environment:

```powershell
py -3 scripts\workbook_layout.py C:\Work\report.xlsx --contract C:\Work\layout-contract.json
```

The checker needs only Python's standard library. It reads `.xlsx` or `.xlsm` ZIP/XML metadata, never saves the workbook, runs macros, refreshes connections or evaluates formulas. Source hashes are checked before and after inspection. Standard output contains JSON; optional `--output C:\Work\layout-result.json` creates a new file and refuses to overwrite an existing path. Keep real contracts and diagnostic output in approved private storage.

Start from [the invented example contract](../examples/layout-contract.json), replacing its sheet names, ranges and metric positions with observed locations. Do not run the example unchanged against an unrelated workbook or infer table purposes from cell formatting alone.

The contract declares tables with unique IDs, exact worksheet names, rectangular ranges, a header-row count and optional semantic column mappings. Groups describe the intended relationships between two or more tables on the same sheet. Choose `stacked` or `side_by_side` and only the comparisons that make sense for those tables.

| Check | What is compared |
| --- | --- |
| `left`, `right`, `top`, `bottom` | Corresponding saved table boundaries on the shared sheet grid |
| `width`, `height` | Total saved width or height, not merely the number of cells |
| `headerHeight` | Sum of saved heights for each declared header band |
| `bodyRowHeight` | Saved heights of all declared data rows; a missing body is not a passed comparison |
| `metricColumns` | Right edges of columns with the same declared semantic labels |
| `spacing` | Inter-table row counts and saved gap heights for a stack; optional `gapRows` sets the required row count |

The checker also flags overlapping declared cell ranges and fully collapsed tables. Hidden sheets leave native visibility unverified. Spacing measures intervening row geometry; it does not inspect whether those rows contain data. Tables with different structures need an appropriately scoped contract rather than a forced identical width.

## Interpret the result

| Exit code | Meaning |
| --- | --- |
| `0` | All requested saved-geometry checks passed |
| `1` | At least one confirmed geometry defect |
| `2` | Invalid contract, unreadable workbook, unsupported metadata or refused output path |
| `3` | A requested comparison remains unknown or incomplete |

`pass` is scoped to the declared relationships. Undeclared tables and omitted checks are not assessed. Unspecified dimensions remain symbolic; the tool does not invent a default pixel width. Equivalent unknown terms can establish equal boundaries on the same grid, but that does not measure their physical size.

Excel column widths are font-dependent character units; saved row heights are points. The checker keeps those units separate. Saved OOXML geometry does not establish native rendering, recalculation, styling quality, screen zoom, print layout, text clipping, chart/object overlap or automatic row height after a font change. Check those in Excel or a supported renderer. It does not discover the best design, edit the workbook or replace financial integrity checks.

## Maintainer verification

```powershell
py -3 -m unittest discover -s tests -p test_workbook_layout.py
py -3 scripts\evaluation.py validate-native-spec
```

The first command exercises independently invented local geometry cases. The second validates the unexecuted native acceptance specifications. Neither command proves that Copilot imported the suite or successfully redesigned a real workbook. [Validation record](VALIDATION.md) · [Native task protocol](NATIVE-ACCEPTANCE.md) · [Source decisions](SOURCE-INTEGRATION.md)
