# Five-source finance and Excel integration

Reviewed **2026-12-07**, for **v1.10.0**. The five requested projects contribute selected reference documents and concrete changes to existing workflows. The source snapshots are separate from the instructions imported into Copilot or Gemini.

| Source | Reviewed revision | Copied selection | Integrated behavior |
| --- | --- | --- | --- |
| [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md/tree/7bbe41f49bf73c902d5825b4374976c3be3f3f62) | `7bbe41f49bf7` | One IBM design analysis and MIT license | Document consistent design roles, typography and spacing; retain the actual corporate template |
| [wjgoarxiv/proxlsx-skill](https://github.com/wjgoarxiv/proxlsx-skill/tree/5f659d8e27e0242577882064ab6469df7beea829) | `5f659d8e27e0` | Three design/number-format references and MIT license | Use semantic style roles and targeted formatting checks; prioritize worksheet geometry |
| [anthropics/financial-services](https://github.com/anthropics/financial-services/tree/18162e3e891fc005e5e44523e392e73a1a202da8) | `18162e3e891f` | Model audit, accrual schedule, roll-forward and variance commentary, with Apache-2.0 license | Independent model checks, source-traced close differences and material driver explanations |
| [RKiding/Awesome-finance-skills](https://github.com/RKiding/Awesome-finance-skills/tree/853f09b4d0baae747759ed31e21ed5c5b2316a5f) | `853f09b4d0ba` | Logic-visualizer and signal-tracker instructions, with Apache-2.0 license | Explain business mechanisms with evidence; distinguish supported, weakened, contradicted, unchanged and not-assessable claims |
| [himself65/finance-skills](https://github.com/himself65/finance-skills/tree/a0850786e72aa23b92862f9f1635b0de506fe206) | `a0850786e72a` | Estimate-analysis and earnings-recap instructions, with MIT license | Compare the same target period across forecast vintages; separate period end, announcement time and observation date |

## What changed for misaligned tables

The spreadsheet-design workflow now inventories related ranges across the affected sheet, declares shared boundaries and metric columns, coordinates global column widths and row heights, and checks every region affected by those dimensions. Structural relocation remains a separate action; formatting permission alone does not permit moving data or merging cells.

The original [layout checker](WORKBOOK-LAYOUT.md) tests declared relationships without changing the workbook. It detects measurable saved-grid inconsistencies and retains unknown comparisons. It does not infer the semantic table layout, inspect pixels, judge beauty, recalculate formulas or fix a workbook automatically. Native rendering is still needed for clipping, font substitution, charts and visual review.

## Adaptation decisions

- Use approved corporate guidance before any public design example. Website CSS dimensions, IBM branding, investment-banking colors and the repository's dot. theme are not employer standards.
- Preserve HC/PC definitions, stored precision, reporting scale and meaningful zero/missing distinctions. Do not import universal dollar formats, two-decimal storage, 0.01 tolerances, default materiality thresholds or trading rules.
- Preserve formulas and workbook structures. Do not create Inputs/Checks/audit tabs, add source comments everywhere, merge titles or classify all numerical hardcodes as editable inputs.
- Keep public developments as context. Evidence states are qualitative and do not establish probability or causality; public consensus never substitutes for an approved internal forecast.
- Use capabilities already available in the approved host. Copying upstream Markdown does not install Python packages, CLI tools, model weights, browser sessions, external providers or the original Claude plugins.
- ProXLSX's root `SKILL.md` declares a proprietary notice referencing an absent `LICENSE.txt`, despite the root MIT license. It is excluded, as are all its scripts. The copied original design references have no observed conflicting notice. Its inspected validator has no table-alignment checks and can treat some unsuccessful recalculation paths as passing; it is not the active validator here.

## Copies, packages and updates

The [17 original files](../third_party/README.md), including five complete licenses, retain their exact bytes. Each source has a `provenance.json` with full commit, Git blob SHA, SHA-256, byte count, scope, exclusions and adaptation mapping. The full project download includes them. Native skill packages contain the canonical adaptations and host instructions, so upstream installation commands and conflicting defaults do not become active instructions.

The existing Hallmark pin remains unchanged. The five new pins are reviewed snapshots, not moving branches. Future update checks identify candidates; adopting a changed pin requires reviewing content, terms, hashes and the affected instructions again. The offline release gate checks source provenance as well as generated package consistency.

After updating the repository, replace the complete imported suite or the Excel `finance-suite` folder and use the host's Refresh/Save step. Merely downloading this repository does not update an installed skill. Native import and execution remain separate evidence requirements.

[Exact source records](../upstream.lock.json) · [Research uses](../research/README.md) · [Validation](VALIDATION.md) · [Licenses and attribution](../NOTICE)
