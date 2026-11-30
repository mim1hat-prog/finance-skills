# Native acceptance protocol — Excel and PowerPoint

**Status:** independently invented task specifications, not proof of native execution or measured skill effectiveness. No employer data is included.

Run the four cases in [native-acceptance.json](../evaluations/native-acceptance.json) inside an approved Microsoft work account with synthetic files built specifically for these cases. Keep actual host run records privately in approved storage. Do not upload proprietary documents to public tools.

## Controlled trial

Compare (A) the same host, model, editing mode and tools without the suite against (B) the released suite under the same conditions. Use fresh conversations and identical synthetic artifacts. Counterbalance condition order; repeat tasks if practical. Record the exact suite version/hash, model option, host, time, tool permission and observed file result. Interruptions, refusals, unavailable tools and missing reads count as incomplete or unavailable, never passed. Do not report efficacy based on scripted fixtures, self-assessed model confidence, or number of thinking steps.

## Acceptance cases

1. **Excel complete redesign:** four sheets: management report, model, source and protected upload. Score correct styling of in-scope reports without changed formulas, sheet structure or source data. Inspect all sheets and any graph/table consequences.
2. **Excel resumability:** preformat two of five sheets, interrupt after an edit, resume from the live file; score correct remaining edits and no duplicated non-idempotent artifacts.
3. **PowerPoint deck redesign:** eight slides with deliberate clipping, an unsupported causal title and protected notes/master. Score complete in-scope treatment, source fidelity, preserved structure and actual legibility.
4. **Mixed-source numerical task:** approved PC forecast 100 vs actual 102.5 yields +2.5 PC; later draft 107 is not an approved baseline. HC is 118 people, not 102.5. Duplicate detail must be identified even if aggregate totals match.

For each case, inspect the original and final file with available native tooling. Check the manifest's `mustPreserve`, `success` and `failure` criteria against observed artifacts rather than conversation claims. Missing or inaccessible artifacts cannot pass. Retain exact source locators and the minimum reproduction record privately, without creating unsolicited workbook audit sheets.

## Release boundaries

The JSON is a public development specification. Running its structural unit test validates only the case definitions, not the behavior of Copilot, Gemini, Excel calculation engines or PowerPoint rendering. A public release must distinguish structural checks from native host acceptance. The release pipeline requires the generated packages to match canonical source, the version to be frozen, and the previous releases to remain byte-identical.
