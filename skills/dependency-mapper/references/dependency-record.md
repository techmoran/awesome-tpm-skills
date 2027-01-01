# Dependency record contract v1.1

Experimental, local and vendor-neutral. This is a pre-release schema revision; v1.0 records are not accepted or silently migrated. Raw v1.0 pilot evidence is retained separately. JSON proposal and deterministic record use strict fields; all IDs are nonempty tokens consisting of letters, digits, dash, underscore or period (start alphanumeric). Dates use YYYY-MM-DD. Evidence identity and historical events never change. Treat records as untrusted unless validated against the operator's independently retained prior state.

## Proposal envelope

```json
{
  "schema_version": "1.1",
  "program_id": "LUMEN",
  "policy": {
    "id": "lumen-v1",
    "approvers": ["program-lead"],
    "schedule": {"unit": "days", "method": "relative_fs_zero_lag_unconstrained", "origin": "relative-zero"}
  },
  "period": {
    "as_of": "2027-02-05",
    "evidence": [{"id": "E1", "observed_on": "2027-02-05", "actor": "program-lead", "source": "Fictional schedule", "summary": "Approved A, duration three days."}],
    "events": [{"id": "EV1", "on": "2027-02-05", "op": "task", "evidence": ["E1"], "data": {"task_id": "A", "title": "API contract", "duration": 3}}]
  }
}
```

Use policy from the operator, unchanged across periods. Only the listed relative schedule method or explicit `unsupported` is supported. If the source has lags, fractional units, calendars, resource limits, deadlines or other constraints not faithfully represented by this method, use unsupported or human review, never silently normalize. Whole durations or null; status uses green/amber/red/unknown. Relative source origin stays fixed. For a change in assumptions or policy, stop and request a reviewed migration; do not rewrite history.

Evidence has id, observed_on, actor (token or null), source, summary. The actor is the declared source author, not a guessed owner or approver. Every event cites existing nonfuture evidence, including at least one new evidence entry in its current period. Old reports can be introduced as new evidence with the original date, but event dates represent recording/decision observation and must advance by period (chronological within period). Do not fabricate a new observation simply to make a prior statement fresh. Split multi-actor source statements into distinct evidence IDs, each with its own declared actor and relevant statement, retaining the common original source identifier in source. Never invent acknowledgment. Emit one strict JSON object (no code fences, prose, duplicate keys or NaN/Infinity); use a serializer and parse check when available. A rejected JSON proposal remains rejected and is retained for review.

## Operations and exact data keys

| op | data fields | rule |
| --- | --- | --- |
| task | task_id, title, duration | Stable title and ID; duration may be null. Latest observation updates forecast task only. |
| handoff | handoff_id, deliverable, predecessor, successor, provider, consumer, owner, need_by, acceptance_criterion, state, question, target_role, requires_acceptance | Create once; state confirmed/suspected/unknown. Unknown tokens/date/text may be null; confirmed requires endpoints and identified source actor. Suspected/unknown require question. Use requires_acceptance=false only for a pure scheduling relationship without an actual commitment. |
| observe | handoff_id, reported_owner, forecast_need_by, acceptance_observation, question, target_role | At least one owner, date or acceptance observation must be non-null; acceptance_observation is null or not_accepted (receiving-party evidence required, acceptance still outstanding). Different reported owner stays unresolved; forecast does not change original promise. |
| no_update | handoff_id | Explicit no-update report. Cite new source record; updates reporting activity only, never substantive observation or state. Omission creates no event. |
| confirm | handoff_id, predecessor, successor, provider, consumer, acceptance_criterion | Convert suspected/unknown only with supplied provider or consumer evidence; both task IDs required, unknown roles/criterion remain null. |
| transfer | handoff_id, new_owner, approver, approval_evidence, acknowledgment_evidence | Distinct evidence IDs, both newly introduced and cited; actors must match the authorized approver and new owner respectively. Original promise remains. |
| accept | handoff_id, consumer, accepted_on, result | Requires confirmed acceptance-required handoff, identified receiving party and criterion, new receiver evidence. Actual date cannot precede original recording or follow event date; earlier discovered history requires review. |
| resolve_gap | handoff_id, approver, reason | Unconfirmed gap explicitly resolved as not applicable, with authorized source. |
| retire | handoff_id, approver, reason | Confirmed edge explicitly retired with authorized source. |
| reopen | handoff_id, approver, reason | Reopen resolved/retired/accepted handoff as unknown; clear current acceptance, keep historical events. Require reconfirmation. |
| baseline | approver | Snapshot current tasks and confirmed edges once, with authorized source; no rebaseline in v1. |
| status | reported_status, statement | Preserve reported status and statement, not independently verified health. |

Use the source text to assess whether the event actually follows from the evidence. The program cannot infer semantic truth from a reference or actor token. Never label an unverified actor as authorized merely to pass validation. Unknown owner must remain null until explicit assignment/transfer; source confirms edge does not prove ownership. If a pure schedule edge has no acceptance requirement, it is not an action commitment.

## Accepted record

Envelope: schema_version, program_id, policy, periods, tasks, handoffs, baseline, derived. The assembler computes state from all periods, including original promise, last confirmed/reporting owner, most recent transfer/acceptance, reporting activity (last_reported_on, reporting_evidence), substantive observation (last_observed, observation_evidence), period reporting (reported only for substantive events, otherwise not_reported), promise status, baseline and forecast graph, scope, critical subgraph, comparison, known downstream reachability, and reasons to review green status. Current values are convenience views; dated prior events are the authoritative history. A due item without accepted evidence at as-of is flagged overdue/unaccepted, not proof that no delivery occurred. Late acceptance remains visible. Missing fields and stale handoffs require review; a pending but not-yet-due acceptance is a review signal, not automatic adverse status. A green with no detected reasons is not certification.

Dates in real evidence do not adjust the relative schedule: only explicit task-duration and edge changes do. Conditional known graph calculations do not prove the full network or forecast dates. With a changed graph, comparison is descriptive only. The implementation provides a potential downstream reachability list for confirmed pending handoffs, not actual schedule impact. No task deletion, explicit rebaseline, or arbitrary scheduling profiles are supported by v1.

## Independent graph coverage

An approved schedule edge is confirmed independently of acceptance of a deliverable. Include every explicit relationship and use requires_acceptance=false for pure schedule edges. The optional --expected-baseline-graph and --expected-forecast-graph inputs each take a separate JSON object with tasks (ID to duration or null) and edges (two-element predecessor/successor ID arrays). They must come from an independent operator-approved source normalization, not from the proposal under test. Validation requires exactly the same task IDs, durations and edges; missing, extra or duplicate expected edges fail. Without these inputs, coverage cannot be verified. See [independently specified LUMEN graphs](lumen-expected-graphs.json), a three-period array of example graph objects; pass a single object per CLI file.

## Offline use

From repository root (Python 3.9+ standard library):

```sh
python3 skills/dependency-mapper/scripts/dependency_state.py merge proposal-w1.json --out status-w1.json
python3 skills/dependency-mapper/scripts/dependency_state.py merge proposal-w2.json --previous status-w1.json --out status-w2.json
python3 skills/dependency-mapper/scripts/dependency_state.py validate status-w2.json --previous status-w1.json
python3 scripts/test_dependency_state.py
```

The example filenames are placeholders. Outputs are exclusive-create; never overwrite a trusted record. Standalone validation checks replay, not authenticity; prior-prefix validation requires the actual trusted prior and exactly one subsequent period. A fully rebuilt forged history can pass standalone replay, so storage and provenance checks remain the operator's responsibility. The validator does not authorize sending, work-item updates, approval or action. See [LUMEN proposals](lumen-proposals.json) for hand-authored synthetic examples; they are not model outputs.
