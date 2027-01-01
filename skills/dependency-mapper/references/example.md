# Worked example — Dependency and critical path mapper

All names, dates and figures below are fictional and are not derived from employer data.

## Input

A 3 days → B 5 days → D 2 days; A → C 2 days → D. All relative calendar days; no resource constraints.

## Illustrative output

Duration 10 days; critical A–B–D. C earliest start 3, finish 5, latest start 6, finish 8, slack 3. Delaying C by >3 days affects D, absent recovery.

## Review

Verify the output against the input; do not infer omitted information. Format a full deliverable using the schema in SKILL.md when executing an actual request.

## LUMEN multi-period replay

The [fictional proposals](lumen-proposals.json) cover a missing security handoff, conflicting ownership and late receiving-party acceptance. They were authored as deterministic test inputs, not returned by an AI model. The supported graph is relative and uses whole shared day units.

| Period | Known graph duration | Observations |
| --- | --- | --- |
| W1 | 10 | A→B→D critical, C slack 3; G1 suspected, not a scheduling edge; green needs review. |
| W2 | 12 (+2 same topology) | C slack 5, H1 owner Alex vs reported Blair, acceptance pending; G1 explicitly reported as no update; last substantive observation remains Feb 5, reporting activity Feb 12. |
| W3 | 12 (+2 descriptive, changed topology) | Authorized transfer to Blair, receiving acceptance Feb 17 against original Feb 12 promise; S→D confirmed, S slack 6; security ownership and acceptance still unknown. |

No actual calendar completion date or program-wide readiness is established. See [contract](dependency-record.md) for the schema.
