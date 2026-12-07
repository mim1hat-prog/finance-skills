---
name: spreadsheet-design
description: "Fix misaligned Excel tables and improve finance workbook presentation. Use for uneven table edges, inconsistent column widths, row heights, headings, number formats or charts, or a complete workbook redesign. Inspect the whole affected sheet, coordinate its shared grid, preserve financial logic and verify actual output where available."
---

# Spreadsheet design

Identify who will use the workbook, the comparison or decision it supports, and the range or output to review. Inspect the actual workbook and use the supplied corporate template and named styles where available. Keep existing labels that carry business meaning. For workforce outputs use **HC (Headcount)** for people and **PC (Personnel Capacity)** for capacity expressed in approved full-time equivalents. Preserve original source headers, mappings and calculations.

## Improve the requested output

1. Review the existing sheets, table headers, filters, freeze panes, print settings and related charts within scope. Identify protected, spill and add-in ranges. Keep source tables and formula dependencies intact.
2. Use a restrained visual hierarchy. Make the title, reporting period, currency or scale, column headers, subtotals and totals easy to scan. Use alignment, spacing and limited emphasis before adding color. Keep data tables compact and existing navigation usable. Use explicit labels or symbols when color carries information.
3. Use consistent number formats for comparable measures. Align figures for comparison and show material precision, signs and units. Keep true zero, missing data and suppressed values distinguishable. Keep identifiers stored as text where the source uses text. Formatting must preserve stored precision and values.
4. Use charts only when they serve the request. For magnitude comparisons, use aligned marks on a common scale when appropriate. Check axes, signs, units, labels and contrast. Preserve relevant uncertainty and avoid decoration that competes with the figures.
5. Apply authorized changes only to the relevant workbook region. Preserve existing structure, table names, formulas, data types, conditional rules and anything outside that scope. Use no extra sheets, dashboards or review artifacts unless requested.

## Verify the result

Read back the changed ranges and spot-check representative formulas and values against the original. If Excel or a supported renderer is available, inspect the actual output at its intended zoom, screen size or print layout. Check for clipping, unreadable labels, hidden negative values and ambiguous units. If visual inspection is unavailable, give specific located observations from the available evidence and state the visual limit. Return the improved workbook or requested findings and material unresolved issues.

## Fix table geometry before styling

For misaligned tables, inspect the complete affected worksheet rather than formatting each table independently. Identify real report regions from their headers, values and purpose; do not assume every used cell is part of a table. Record the ranges, title/header rows, metric columns, neighboring objects and intended relationships in working context only.

1. **Declare the relationships.** Related stacked tables should share a left edge; share a right edge only when their structures permit it. Map comparable metrics such as ACT, BP, CF and variance to the same vertical boundaries. Align side-by-side sections at the top when they belong to the same comparison. Do not force unrelated tables to match widths or reorder scenarios without authority.
2. **Respect the shared grid.** Excel column width affects the entire column and row height affects the entire row. Inspect every report, input or calculation region affected by a dimension change, including regions outside the visible selection. Set one coordinated set of dimensions. Independent AutoFit calls can undo earlier work; use them only when their sheet-wide effect is acceptable.
3. **Measure what is available.** Prefer native range/object positions and dimensions in a common unit. Cell counts alone do not establish equal physical widths. OOXML column widths use font-dependent character units; row heights use points. Do not mix the two, label an approximation pixels, or treat cached dimensions as rendered proof. Hidden rows/columns, merged cells, wrapping, font substitution and automatic row heights require explicit inspection.
4. **Correct authorized formatting.** Align titles with their tables; align numbers right and labels left unless approved conventions say otherwise. Remove unintended indentation. Use consistent header/data-row heights, modest section gaps and compatible widths for comparable columns. Fit the longest relevant labels without concealing material precision. Recheck all sections that share edited rows or columns.
5. **Preserve structure.** Do not merge cells, move tables, insert/delete rows, convert ranges to Tables, or rewrite formulas to make edges line up. If a table starts in the wrong column and fixing it requires relocation, retain its data and identify the exact range and dependency conflict. Continue all safe formatting improvements already authorized. Keep existing intentional merges and working input conventions unless a change is specifically in scope.
6. **Check the whole result.** After each bounded group, reread dimensions and relevant formulas/values, then inspect the rendered report at a useful zoom if available. Check shared edges, metric boundaries, header heights, gaps, clipping and chart overlaps. Reapply the same rules without accumulating extra styles, rules or objects. A geometry check cannot certify visual quality or financial correctness by itself.

When an approved local Python environment and the repository helpers are available, `scripts/workbook_layout.py` checks declared relationships against an existing workbook using a separate layout contract. It is read-only and does not repair, render or recalculate the workbook. The skill text does not install or execute that helper in Microsoft 365 Copilot or Gemini. Keep contracts and diagnostic output private; use available native inspection when the helper is unavailable.

## Apply consistent roles, not a borrowed brand

Choose the approved template first, then retain useful existing conventions. Where no approved style is available, use a neutral, restrained draft with roles for title, section, header, label, editable assumption, calculation, subtotal, total and source. Reuse existing named styles when appropriate. A role is semantic: a hardcoded imported actual is not automatically an editable assumption.

Use typography, alignment and subtle separators to express hierarchy. Avoid full-cell border grids, gratuitous banners, dense fill colors, duplicate KPI cards and decorative objects. Do not require a banner, colored tab, hidden gridlines, particular font, fixed zoom or identical print orientation on every sheet. Source and operational sheets can need different treatment from management reports.

Select number formats by measure and approved locale: HC normally needs whole people, PC may require fractions, personnel cost needs its declared currency/scale, and ratios differ from percentage-point changes. Preserve displayed negative/zero/missing conventions where meaningful; do not blindly replace zeros with dashes or all negatives with parentheses. Explain a color's business meaning with labels when needed. A positive variance is not automatically favorable.

The reviewed ProXLSX references inform explicit style roles and checks; the DESIGN.md collection informs documenting a coherent design system. Their brand palettes, dollar formats, input-color rules, merge behavior and universal checklist thresholds are not company standards. Keep these references subordinate to the actual workbook and approved template.


## Resumable multi-sheet redesign

A whole-workbook redesign is a sequence of scoped, idempotent edits, not permission to rebuild the workbook. The user's request to redesign the entire workbook authorizes formatting of appropriate report regions across accessible sheets, but does not authorize rewriting source data or protected calculation areas.

1. **Discover:** Inspect the workbook's actual sheet order, used ranges, tables, charts, conditional rules, protected/add-in regions, print setup and relevant corporate style. Identify each sheet as report, planning/model, input, calculation, source extract, or mixed. Never infer unseen sheets from their names.
2. **Plan in working context:** Form a minimal per-sheet region inventory with actual source locators, design treatment and preservation constraints. Do not insert an audit/checking sheet, comment, hidden column, dashboard or tracking data into the workbook.
3. **Execute in bounded groups:** Style one accessible region at a time using existing named styles and a coherent palette. Make changes idempotent: rerunning the same action must not add decorative rows, duplicate titles, merged cells, extra worksheets, charts or conditional rules. Preserve formulas, table structure, source headers, filters, validations, print semantics and original values.
4. **Read back each group:** Inspect changed ranges and representative formulas, identifiers, totals and conditional formats, plus rendered screen/print output where supported. A successful edit call or save does not prove the visual result is correct. Never report recalculation without observing native recalculated results.
5. **Resume after interruption:** Reinspect actual workbook state instead of assuming earlier edits persisted. Identify already-correct regions by their real current formatting; skip them. Continue unfinished regions without replaying non-idempotent operations. Use only a brief in-conversation continuation point with sheet/range/status if a tool limit stops progress.
6. **Finish honestly:** A complete-workbook claim requires inspecting every relevant accessible sheet and confirming the scoped formatting there. If some sheets or charts remain untouched or unrendered, name the unfinished scope. Do not describe all sheets as completed because the first three actions succeeded.

For people labels use **HC** and for approved full-time-equivalent capacity use **PC**. Do not mechanically rename source columns, measures, named ranges or formula references. A requested complete redesign does not authorize audit artifacts or changes to business calculations.
