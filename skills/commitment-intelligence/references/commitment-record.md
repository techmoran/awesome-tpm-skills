# Commitment record v1.0

Experimental, standard-library Python 3.9+ and vendor-neutral. Strict JSON. IDs are alphanumeric-start tokens containing letters, digits, periods, dashes or underscores. Dates are ISO YYYY-MM-DD. Unknown optional fields are null, not invented values.

## Proposal envelope

```json
{
  "schema_version": "1.0",
  "program_id": "NEXUS",
  "policy": {"id": "nexus-policy", "approvers": ["program-lead"]},
  "period": {
    "as_of": "2027-01-08",
    "evidence": [{"id": "E1", "observed_on": "2027-01-08", "actor": "alex", "source": "Fictional NEXUS E1", "summary": "I commit to deliver the versioned API specification by Jan 15."}],
    "events": [{"id": "EV1", "on": "2027-01-08", "op": "promise", "evidence": ["E1"], "data": {"commitment_id": "C1", "scope_id": "api-v1", "deliverable": "Versioned API specification", "receiver": "integration-lead", "acceptance_criterion": "Receiving lead approves versioned specification", "owner": "alex", "due_on": "2027-01-15", "promise_evidence": "E1"}}]
  }
}
```

Use the operator-approved policy unchanged. Evidence entries have the exact five fields shown. Source identifies the original artifact, not the agent's summary; actor is the source author (or null), not an inferred owner. Separate distinct actors' statements with unique evidence IDs and retain the common source. Duplicate IDs and identical source/date/actor/summary observations are rejected. Semantic deduplication and scope identity require human judgment. Evidence dates may precede a reporting period for archival context, but state-changing events need new source observations dated within the current period; old-only evidence cannot refresh state. Event dates must advance from prior period and be chronological within this period.

## Operations

The following are exact data keys; every event also includes id, on, op, evidence and data as shown above.

| Operation | Data fields | Validation |
| --- | --- | --- |
| request | commitment_id, scope_id, deliverable, receiver, acceptance_criterion | Track a requested obligation, not a promise. Receiver and criterion may be null. Unique scope ID. |
| promise | commitment_id, scope_id, deliverable, receiver, acceptance_criterion, owner, due_on, promise_evidence | New commitment or same requested scope; promising owner must be named source actor. Due, receiver, criterion may be null. Original promise date is source observation date; recording date is separate. |
| report | commitment_id, reported_owner, reported_due_on, forecast_due_on | At least one non-null substantive assertion. Never alters accountable owner or approved date. Null means no update, not erase or clear. |
| no_update | commitment_id | Explicit no substantive update; reporting date/evidence only, preserves observation date. Omission has no event. |
| transfer | commitment_id, new_owner, approver, approval_evidence, acknowledgment_evidence | Authorized approver and new owner, distinct matching current-period evidence IDs, both cited. |
| revise_due | commitment_id, due_on, approver, approval_evidence, acknowledgment_evidence | Authorized approver and current owner acknowledgment separately evidenced. Original date immutable. |
| identify_receiver | commitment_id, receiver, acceptance_criterion, approver, approval_evidence, acknowledgment_evidence | Fill unknown receiver and/or criterion with approval and receiver acknowledgment; may not rewrite existing known fields. |
| claim_delivery | commitment_id, result, claim_evidence | Current-owner statement, does not fulfill commitment. |
| partial | commitment_id, accepted_on, result, acceptance_evidence | Named receiver evidence, known criterion, dated partial acceptance; does not fulfill. |
| fulfill | commitment_id, accepted_on, result, acceptance_evidence | Named receiver and known criterion; evidence must establish full acceptance, not reuse prior partial proof. |
| cancel | commitment_id, approver, approval_evidence, reason | Authorized cancellation of active commitment; history remains. |

Approval references must be distinct from acknowledgment even when the actor token is the same. Receiving acceptance evidence must be observed on or after the stated acceptance date. Acceptance must lie between original promise and recording event. The engine checks declared actors, dates, identity and references; it cannot authenticate intent, source truth or whether text really establishes full acceptance. Semantic review remains required.

## Accepted record and diagnostics

Envelope: schema_version, program_id, policy, periods, commitments, derived. All historical periods remain exact. Each current row includes original_promise, request, owner, approved_due_on, reported_owner, reported_due_on, forecast_due_on, last_observed, last_reported_on, observation/reporting evidence, changes, partial_acceptances, delivery_claim, fulfillment, cancellation and state.

Reporting is substantive, no_update or not_reported. A row with a substantive event remains substantive for the period even if a later no-update is logged. A late-discovered historical decision needing backdated changes is unsupported; route to review. Original and current due outcomes are calculated independently. Past-due status uses as-of strictly after due date; absence of accepted evidence is unverified, not proved failure. A cancelled late item remains unverified against its original promise. Forecast beyond approved due, ownership/date conflicts, missing fields, stale rows, unverified delivery and partial receipts are explicit review signals, not automatic escalation or action authorization.

Only active commitments can be updated, fulfilled or cancelled; requests can be promoted to a promise. Terminal records cannot be reopened or rewritten in v1.0. Scope change, cancellation of an unaccepted request, correction of historical facts and policy migration require separate reviewed workflows. No quantity-based partial accounting, due-date calendar logic, automatic commitment discovery, cross-skill synchronization or signed provenance is implemented.

## Offline use

From repository root:

```sh
python3 skills/commitment-intelligence/scripts/commitment_state.py merge proposal-w1.json --out accepted-w1.json
python3 skills/commitment-intelligence/scripts/commitment_state.py merge proposal-w2.json --previous accepted-w1.json --out accepted-w2.json
python3 skills/commitment-intelligence/scripts/commitment_state.py validate accepted-w2.json --previous accepted-w1.json
python3 scripts/test_commitment_state.py
```

Example filenames are placeholders. Output creation is exclusive; retain raw failed proposals separately. Duplicate keys, nonfinite constants and malformed JSON fail. Standalone replay cannot establish provenance; trusted-prefix validation requires the actual prior and precisely one additional period. See [NEXUS proposals](nexus-proposals.json) for hand-authored examples, not actual model results.
