---
name: spreadsheet-design
description: "Design or review the presentation of a finance workbook. Improve hierarchy, number formats, alignment, charts and readability in the requested range while preserving formulas, source data, workbook structure and the approved company template."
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


## Resumable multi-sheet redesign

A whole-workbook redesign is a sequence of scoped, idempotent edits, not permission to rebuild the workbook. The user's request to redesign the entire workbook authorizes formatting of appropriate report regions across accessible sheets, but does not authorize rewriting source data or protected calculation areas.

1. **Discover:** Inspect the workbook's actual sheet order, used ranges, tables, charts, conditional rules, protected/add-in regions, print setup and relevant corporate style. Identify each sheet as report, planning/model, input, calculation, source extract, or mixed. Never infer unseen sheets from their names.
2. **Plan in working context:** Form a minimal per-sheet region inventory with actual source locators, design treatment and preservation constraints. Do not insert an audit/checking sheet, comment, hidden column, dashboard or tracking data into the workbook.
3. **Execute in bounded groups:** Style one accessible region at a time using existing named styles and a coherent palette. Make changes idempotent: rerunning the same action must not add decorative rows, duplicate titles, merged cells, extra worksheets, charts or conditional rules. Preserve formulas, table structure, source headers, filters, validations, print semantics and original values.
4. **Read back each group:** Inspect changed ranges and representative formulas, identifiers, totals and conditional formats, plus rendered screen/print output where supported. A successful edit call or save does not prove the visual result is correct. Never report recalculation without observing native recalculated results.
5. **Resume after interruption:** Reinspect actual workbook state instead of assuming earlier edits persisted. Identify already-correct regions by their real current formatting; skip them. Continue unfinished regions without replaying non-idempotent operations. Use only a brief in-conversation continuation point with sheet/range/status if a tool limit stops progress.
6. **Finish honestly:** A complete-workbook claim requires inspecting every relevant accessible sheet and confirming the scoped formatting there. If some sheets or charts remain untouched or unrendered, name the unfinished scope. Do not describe all sheets as completed because the first three actions succeeded.

For people labels use **HC** and for approved full-time-equivalent capacity use **PC**. Do not mechanically rename source columns, measures, named ranges or formula references. A requested complete redesign does not authorize audit artifacts or changes to business calculations.
