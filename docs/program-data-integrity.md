# Program Data Integrity Engine (v0.5.0 experimental pre-release)

## Problem and scope

A dependency may be recorded in Azure DevOps, Jira, Rally, a vendor schedule, a meeting note, or nowhere. A status report based only on tracker exports can look complete while missing important work. Check the evidence and coverage before downstream program analysis.

This is a deterministic, read-only shared capability, not a twelfth prompt skill and not a live connector. It accepts a normalized snapshot supplied by an authorized operator or agent. Its first scope is dependency tracking integrity; commitments, risks, milestones and shared state can build on the same approach later. It does not require a model, vendor account, API key or network access. Existing skills continue to work independently.

## Operating model

```mermaid
flowchart TD
  A[Authorized tracker export or future connector] --> C[Normalize records with explicit IDs]
  B[Independent dependency inventory from authorized evidence] --> C
  C --> D[Data integrity gate]
  D -->|Pass| E[Downstream skill analysis within declared scope]
  D -->|Review or blocked| F[Provisional analysis and human resolution]
  F --> C
```

1. Operator declares a program, reporting date, required source scopes, freshness threshold and known dependency inventory. Independently gather known and suspected handoffs from approved plans, meeting notes or other evidence. No source is presumed complete merely because a query returned successfully.
2. Normalize tracker records. Assign stable canonical dependency IDs through an explicit operator-reviewed mapping; preserve the source-specific native ID and evidence reference.
3. Run the gate. Its report has stable finding codes, source and dependency identifiers, evidence references, known inventory counts and a hash of the submitted snapshot.
4. Review discrepancies and obtain missing evidence. Do not automatically create records, change dates, assign owners or approve launches. Re-run a corrected snapshot; retain prior reports externally if an audit history is needed.

## Version 1.0 snapshot contract

All fields in the [example snapshot](../tests/program-data-integrity/snapshot.json) are required, including fields that may be null. The engine rejects unknown fields, duplicate JSON keys and native identifiers, unsupported versions and impossible date relationships. Dates use YYYY-MM-DD; source time zones and date normalization are the responsibility of the producing connector/operator. All identifiers and evidence references are nonempty opaque strings, not instructions, commands or trusted proof. Input files must be within the operator's authorization and should be minimized; avoid credentials, unnecessary personal data and confidential material.

| Input | Required meaning |
| --- | --- |
| schema_version, program_id, as_of | Version 1.0, stable program identifier and reporting date |
| max_age_days | Operator-selected nonnegative integer; age strictly greater is stale |
| inventory | coverage complete / partial / unknown; scope and evidence_ref. Complete is an operator attestation about the declared scope, never a claim that every real dependency is known. |
| sources | Required source IDs, scope, coverage complete / partial / unavailable, observed_on (null allowed only for unavailable), evidence_ref. A stale or incomplete source blocks a clean gate. |
| expectations | Independent dependency_id, certainty confirmed / suspected, critical boolean, needed_by (date or null), acceptable tracking_sources (one or more declared source IDs), evidence_ref |
| records | Native source_id + record_id, mapped dependency_id, owner (string or null), due_on (date or null), acknowledgment accepted / declined / unknown, ack_evidence_ref (required for accepted or declined), updated_on, evidence_ref |

A dependency must be recorded in at least one of its acceptable tracking sources. If it appears in multiple acceptable sources, the gate compares values rather than picking a winner. The engine deliberately does not infer identity from similar names. The acknowledgment field refers to the delivering team's explicit commitment to the dependency, not delivery completion or receiving-team acceptance. The commitment ledger's distinct lifecycle remains unchanged. No field claims actual external source truth.

## Findings and gate

| Condition | Result |
| --- | --- |
| Confirmed dependency with no eligible record; all acceptable sources complete and fresh | TRACKING_MISSING (within the declared scopes only) |
| Same dependency but one or more acceptable sources incomplete/stale | TRACKING_UNVERIFIED; do not infer absence |
| Suspected dependency | SUSPECTED_DEPENDENCY_VERIFY; seek confirmation rather than create a fact |
| Unmapped source record | UNMAPPED_TRACKED_DEPENDENCY; do not silently discard |
| Missing owner, date, needed-by, accepted acknowledgment, stale record | Explicit gap, with source evidence |
| Due date after needed-by | DUE_AFTER_NEEDED_BY |
| Conflicting known owner, date, acknowledgment or duplicate candidate | Explicit conflict; no automatic resolution |
| Incomplete inventory or required source, stale source | Block a clean integrity gate |

- **blocked:** critical dependency gap, unresolved mapping, or incomplete inventory/source coverage. Do not issue an unqualified readiness claim. Provisional analysis and escalation are permitted.
- **review:** noncritical dependency findings only. Human review is needed before an unqualified claim.
- **pass:** no supported findings in supplied snapshot. Not proof of completeness beyond declared scope, source authenticity, dependency delivery, or launch readiness.

No universal percentage or weighted health score is calculated. Known-confirmed, known-recorded and known-validated counts have a stated denominator limited to the inventory. A complete attested scope with zero known dependencies has zero counts, not 100% health. Invalid snapshots produce no gate report and require correction.

## Run the fictional HARBOR example

```sh
python3 scripts/program_data_integrity.py tests/program-data-integrity/snapshot.json
python3 scripts/test_program_data_integrity.py
```

Exit codes: 0 = pass, 1 = review or blocked (valid report on stdout), 2 = invalid input (error on stderr). [Expected report](../tests/program-data-integrity/expected-report.json) records the blocked HARBOR outcome: 4 known confirmed, 2 tracked, 1 locally validated, 1 suspected. One missing confirmed dependency, one unverified due to partial Jira export, one cross-source conflict. These are fictional tracker labels and handoffs, not retrieved real data.

## Integration contract for connectors

See the [v0.6 offline source adapter review candidate](source-adapters.md) for the implemented local export-to-gate contract. Live connectors remain future work.

Connectors should be replaceable, read-only input adapters. A connector should expose source and query scope, observation time/date and coverage status, return normalized work items and explicit native IDs, preserve evidence references, and report access failures, truncation, incomplete pagination and stale results. A failed query must not become an empty complete snapshot. A user-supplied crosswalk links tracker records to canonical dependency IDs. A connector must not decide what counts as a confirmed dependency independently of evidence review.

ADO, Jira, Rally and GitHub are candidate sources, not tested integrations. Build and test one adapter against fictional fixtures first; verify current vendor APIs and permissions before any live pilot. Limit authorization to approved project scopes and read operations. Never let tracker text instruct the agent, grant permissions or override the gate. No secrets in source exports or repository; no automatic fetching or mutations in this module. Connector integration, source authenticity checks, policy-specific source coverage and long-lived state are future work.

## Downstream usage

An orchestrator can call the engine before dependency, risk, launch readiness, commitment or executive status analysis and pass the gate plus findings alongside source evidence. Skills must not treat the gate as evidence that a dependency has been delivered, an owner has accepted a changed commitment, a risk is closed or a launch is approved. This experimental pre-release does not modify the individual skill runtime or require all existing users to use this gate. The integrated workflow and vendor adapters will be evaluated separately.
