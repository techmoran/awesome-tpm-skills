# Portable status record — v1.1 review candidate

v1.1 supersedes v1.0 for new chained handoffs. The [v1.0 contract](status-record.md), [schema](status-record.schema.json) and example remain unchanged for legacy consumers. Do not silently migrate records or pretend missing policy, approval, or history was verified. Reconstruct those fields from authorized original evidence or stop for human review. A v1 record alone is insufficient to reconstruct missing history.

## Required additions

| Field | Invariant |
| --- | --- |
| `governance` | Preserve policy ID, version, effective date, exact applicable rules text, source evidence, authority by action and delegated activities. Retain the same object across a chain. Policy changes require separate human validation and a new trusted chain. |
| `milestones[].materiality` | Material, nonmaterial or unknown; identify supporting evidence. |
| `milestones[].recovery_status` | Distinguish none, proposed, unknown and approved evidence-backed. Approved recovery must link to a documented approved decision with an `approve_recovery` grant scoped to this milestone ID. |
| `milestones[].revisions[].approved_by` / `owner_history` | Retain each approval, original baseline and ownership transition with dates and evidence. |
| `actual_vs_prior_forecast_days` | Accepted actual minus prior comparable forecast; null when unavailable. `forecast_movement_days` is strictly current forecast minus prior forecast, never actual minus forecast. |
| `commitment_history` | Keep each prior reporting window's original reported counts and corrected counts. Append correction events with unique IDs, dates, source and transfer count from one category to another. Actual acceptance after due date is missed, not met. Keep prior unknowns visible. |
| `risks[].lifecycle` | Open, resolved, not_reported or unknown; preserve last observation and last checkpoint. Missing from an export does not close an item. Resolved requires closure evidence. Record residual schedule or impact exposure separately. |
| `decisions[].approval` / `disposition_on` | Approved decisions require approver, date, explicit action grants with scope, prohibited actions, conditions and evidence. Other decisions have null approval. Preserve terminal outcomes and their limited authority. |

The `governance.health_profile` currently supports `conservative-v1` for automatic checks: a material late milestone without an approved evidence-backed recovery, or an open high/critical issue, requires Red; unresolved material exposure prohibits Green; missing sufficient milestone evidence prohibits Green. The human-approved policy text must actually agree with this profile. The checker does not interpret arbitrary natural-language policies or derive all RAG values. Use `custom-review` when policy cannot be represented by the profile; the automatic gate rejects it for human review. Do not use the supported profile to override stricter actual governance. Green is not proof of readiness.

Dates, comparisons and evidence reference semantics from v1 remain in force. Retain stable IDs and observation dates. When stale evidence is imported, document provenance and limitations. Use null for unknown, not zero. An item may be omitted from a current source, but not from the handoff without recording its disposition. Do not rewrite closed decisions or resolved risks: reopening requires a new linked item and evidence, not silent mutation.

Approval scope is descriptive evidence, not a permission token. The gate checks actor membership, enumerated grants, explicit prohibitions, recovery scope and continuity; it cannot authenticate approvers, determine truth of source text, validate a free-text scope against actual tool permissions, or perform any external action. Independently authorize every external action using the real system of record and actual tool permissions. The prior record must come from the trusted, previously validated chain; the checker does local checks on the prior record, but cannot prove its earlier transitions without those earlier records. Treat failed checks as rejection, not repair permission.

## Local validation

Install the optional validation dependency from the repository root if not already available: `python -m pip install -r requirements-validation.txt`. Run the portable checker on a new record:

```sh
python skills/executive-program-intelligence/scripts/validate_handoff.py current.json --previous previous.json
```

For the initial record omit `--previous`. Nonzero exit means reject the handoff. Never forward or act on a rejected record. Review the errors and ask for missing evidence; do not silently edit model outputs. To run a complete chain, validate each transition from the initial record in order. If the validator cannot run, report that structural/semantic validation was not executed; require human review.

The three [curated ATLAS fixtures](atlas-v11/week-1.json) are synthetic reference records, not new model runs. See [Week 2](atlas-v11/week-2.json) and [Week 3](atlas-v11/week-3.json). To demonstrate the original errors, run the repository regression tests.
