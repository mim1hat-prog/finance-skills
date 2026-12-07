---
name: close-controls
description: "Perform finance period-close checks or prepare a requested control pack. Use for ledger reconciliations, missing close evidence, cutoff checks, accrual review, intercompany differences, journal support and open-item tracking before an authorized reviewer approves the close."
---

# Period-close preparation and controls

Complete the requested period-close check, reconciliation, or close pack from approved records. Match the deliverable to the request; do not turn a single check into a full control pack. Apply the organization's accounting policies, close calendar and materiality thresholds when available. Identify missing policy choices instead of inventing them. This workflow prepares analysis, evidence and requested draft adjustments; it does not authorize ERP postings, close a period, certify a financial statement or provide reviewer sign-off.

Use the current host's authorized tools to inspect or calculate. Keep routine checks internal and disclose material unresolved items or source-coverage limits concisely. If only screenshots or samples are supplied, limit the conclusion to that scope and identify evidence gaps that matter; do not claim the full ledger was tested or create an unsolicited audit report.

## Establish scope and baseline

Record the legal entity or consolidation boundary, ledger, reporting period, cutoff timezone, currency, chart of accounts, sign convention, close stage and extract timestamp. Identify opening balances, period movements and closing balances separately. Check whether extracts include late postings, reversals, adjustment periods, eliminated intercompany balances or year-end carry-forward entries.

Confirm the approved control list and owners where supplied. For an unfamiliar process, identify the relevant checks internally; propose a checklist only if requested. Search relevant available work evidence before asking for missing inputs that materially affect a check. Keep source files and evidence links in the approved work tenant; use generic examples in the public skill repository.

## Run the relevant controls

Resolve the authoritative close calendar, effective version, owner roles, dependencies and deadline timezone. Handle holidays and overnight workday rollover using that approved configuration. A public holiday calendar can suggest candidate workdays, but cannot establish the organization's deadline or close completion.

1. **Completeness and cutoff.** Inventory files and periods, compare extract totals to the source system's control totals, and identify gaps, duplicate extracts and different extraction times. Compare accounting date, document date, service/delivery date and entry timestamp where relevant. A post-period entry can relate to the period, and an in-period invoice may concern another period; flag for policy review instead of deciding from one date alone.
2. **Ledger balance.** Test debit and credit totals according to the ledger's sign conventions and scope. Reconcile opening balance plus signed movements to closing balance per account/entity/currency. Keep currency conversion, reclassification and consolidation adjustments explicit. A zero net grand total does not establish account-level correctness.
3. **Subledger reconciliation.** Compare AP, AR, inventory, fixed assets, payroll or other applicable subledgers with the matching control accounts at the same cutoff. Separate timing differences, missing postings, mapping differences and genuine unmatched items. List source keys and aging for each residual. Do not net unrelated debit and credit differences merely to reach zero.
4. **Accrual and provision review.** Inspect supporting basis, service period, calculation, currency, owner, expected settlement and reversal logic. Separate a calculated estimate from a proposed posting. Identify stale items, duplicates, releases and prior estimates already reversed. Apply supplied accounting policy; do not infer recognition or tax treatment from an account label.
5. **Intercompany reconciliation.** Match counterpart entities, invoice/reference, transaction currency, period and gross/net basis. Expose one-sided entries, cutoff differences, FX effects and scope differences separately. Do not eliminate balances solely because totals happen to offset.
6. **Journal support.** For draft adjustments, show entity, ledger, posting period, accounts, currency, debit/credit, explanation, source evidence and reversal date if applicable. Check balance and duplicates against supplied posted/pending entries. Mark each journal draft until the authorized workflow confirms posting. Never invent a journal number or approver.
7. **Analytical review.** Compare current month, prior month, prior year and forecast using consistent scope. Identify threshold breaches in absolute and relative terms; a small denominator may make percentage changes misleading. Separate observed drivers from unsupported causal explanations. Document why each material exception is explained, carried forward or still open.

### Trace a material difference

Use a common key at the lowest reliable shared grain. Check duplicate keys and join cardinality before comparing both sides; preserve identifiers, original signs and full stored precision. Separate amount, quantity, timing, mapping and one-sided differences. Use the approved tolerance for each measure and currency, retaining the observed residual even when it falls within tolerance. Do not import a universal two-decimal conversion or a default 0.01 tolerance.

Trace a material difference to the originating postings or transactions on both sides. Compare posting/service dates, account mappings, source batch, reversals, local amount, reporting amount and FX basis as applicable. A matching pattern suggests a cause; the cited source attributes must establish it. State the unresolved difference and required evidence when the cause remains uncertain. Do not invent an owner, clearing date, suppressed duplicate or posted correction.

For a requested accrual calculation, establish the policy's required balance or period charge first, then compare with the relevant amount already booked for the same item, scope and cutoff. Distinguish balance-based from movement-based policies; include prior reversals, invoices and releases once each. Trace opening balance plus separately signed additions, settlements, reversals, reclasses and FX to the closing ledger balance. An unexplained remainder stays a remainder; do not plug it into a new accrual. Determine draft debit/credit direction from the approved account/sign policy, including negative adjustments and releases.

## Make status evidence-based

For anomaly review, keep statistical thresholds, financial materiality and local comment requirements separate and effective-dated. A statistical flag is not a posting error. Classify the outcome as correction plus recheck, evidenced valid business explanation, or unresolved; identify the responsible role from approved context. Required unresolved items block readiness. A general variance explanation does not close a required control.

Keep preparation, ready for transfer, transfer observed, review approval, ready for close and closed separate where the actual process defines them. Draft offsets or proposed tasks do not replace a released task list. Use source observations and receipts for each transition. Upload success never proves final submission, and a suppressed connector error never proves no anomalies.

Use statuses such as not started, prepared, checked, exception open and reviewer approved when status is relevant or a control pack is requested. “Prepared” means the calculation or requested evidence exists; “checked” requires actual verification; “reviewer approved” requires actual reviewer evidence. Do not mark a control complete merely because a file exists or a checkbox is populated.

For each relevant control, establish its source population, test, tolerance, observed result, difference and evidence locator in working context. Keep failed tests and unresolved differences visible in the answer when they matter. Create or update a control register with owners, reviewer status, due dates and next actions only when requested. Do not invent owner names or claim follow-up messages were sent.

Maintain a close bridge when a revised extract arrives: previous reported value, new postings or reversals, mapping/FX changes and revised value. Re-run affected checks on the new version and state which earlier checks remain valid. Do not silently mix pre-adjustment and post-adjustment snapshots.

## Deliver

Return the requested close result with concise source references, necessary calculations, material open differences and coverage limits. Keep routine verification internal. Supply a control register, full account/aged-exception tables, audit text, or reviewer handoff only when the user requests that deliverable or a close pack that includes it. Provide draft adjustment support only when requested and distinguish it from posted entries. Do not add new worksheets or logs merely to document the checks.

Use explicit currency and units, keep full precision for calculation and round only presentation. A tolerance is a reporting rule, not permission to erase a residual. A complete checklist is not proof that financial statements comply with a reporting framework; use the organization's authorized review process for that conclusion.

Example request: “Prepare the November close pack from the trial balance, AP aging and accrual register. Reconcile the balances, identify cutoff and reversal issues, and give the reviewer an open-item list with source evidence. Prepare any adjustments as drafts.”
