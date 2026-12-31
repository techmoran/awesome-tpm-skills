# Risk record v1.0 contract (experimental)

The portable record represents a single program and strictly increasing reporting dates. It is an event ledger, not a system of authority. Only authorized sources may be used. The assembler is standard-library Python 3.9+ and performs no network calls or external writes except a new output file.

## Proposal and policy

A proposal is a JSON object with exactly `schema_version: "1.0"`, `program_id`, `policy` and `period`. An accepted record has `schema_version`, `program_id`, `policy`, ordered `periods` and derived `items`. Keep the previous accepted record; the next proposal contains only one new period. Reject duplicate keys, unknown fields and unsupported policies. IDs must be 1–80 characters, ASCII letters/digits and . _ : - (start alphanumeric). Dates are ISO calendar dates (YYYY-MM-DD), not datetimes.

Policy must have exactly:
- `id`: stable ID.
- `medium_min`: integer 2–24, inclusive score threshold.
- `high_min`: integer 3–25, greater than medium_min.
- `critical_impact`: integer 1–5, independent threshold.
- `acceptors`: unique array of authority IDs supplied by caller, empty by default.

Default: `{"id":"default-v1","medium_min":6,"high_min":15,"critical_impact":5,"acceptors":[]}`. Score uses 1–5 ordinal ratings and is null without both ratings or for non-risks. Bands are low below medium_min, medium below high_min, high otherwise. Custom scales, quantitative monetary risk, arbitrary decision rights, policy migration, trusted identity authentication and working calendars are outside this validator. Follow those policies in a clearly unvalidated narrative; do not silently substitute the default.

## Period and events

Each period has exactly `as_of`, `evidence` and `events` (arrays, possibly empty). As-of date must strictly advance. Evidence objects contain `id`, `observed_on`, `source`, `summary`; IDs never repeat and observations cannot be future-dated. An event has exactly `id`, `item_id`, `on`, `op`, `evidence` (nonempty unique list of known IDs dated no later than event) and `data`. Events are chronological within each period, strictly after the prior as-of and no later than the new as-of. Event IDs never repeat. Reference previously recorded evidence by ID without resubmitting it. No corrections or backdating by mutation; start a reviewed migration if needed.

`observe` data is a full current observation, not a patch. All fields required:
- `kind`: risk, issue, assumption, dependency.
- `title`, `cause`, `event`, `consequence`: nonempty strings. Label unknown meaning in text rather than inventing.
- `commitments`, `depends_on`: arrays of unique IDs. The latter references other RAID item IDs, which must exist by the end of the period. Empty means no documented links, not proof none exist.
- `owner`, `mitigation`, `contingency`, `trigger`, `route`: text or null. Owner and route must be documented; proposed action text must identify its proposed status.
- `due`, `checkpoint`: date or null. These refer to action and escalation deadlines rather than the original program commitment.
- `probability`, `impact`: integer 1–5 or null; probability null for non-risks.
- `rating_basis`: supported, provisional, unknown. Unknown requires both null; partial/rated observations require supported or provisional. Supported is a claim based on cited evidence, not validator certification.
- `material`: true, false, null (unknown).
- `mitigation_status`: none, proposed, in_progress, verified. Non-none requires mitigation text; verified must be supported by evidence. Ratings represent current assessed exposure, not automatic reductions. Use a new observation with evidence when assessing residual exposure after mitigation.

Other operations:
- `realize`: data `{"consequence":"observed actual consequence"}`; changes live risk into issue, clears probability and prior acceptance, same ID.
- `accept`: data `{"decision_id":"D1","approver":"sponsor-id","expires_on":"2027-02-01","scope":"documented scope"}`; only nonclosed risks; authority must appear in the supplied policy; decision IDs unique, expiry not before decision. Changes in scope, materiality, likelihood, impact or rating basis revoke current acceptance; expiration does too. Prior acceptance remains in history. No permission grant or automatic dismissal of escalation.
- `close`: data `{"criterion":"documented closure criterion","result":"observed result"}`; require evidence of closure. Closing clears active acceptance; history remains.
- `reopen`: data `{"reason":"new observed exposure"}`; only closed items. Clears old ratings and mitigation verification; reassess with a new observation.

A changed kind requires realize; the other kinds remain immutable. Use separate stable IDs for distinct downstream risks, corrections requiring human judgment, or newly identified issues. A new observation of a closed item requires explicit reopen. Omitted items are carried forward, not closed.

## Derived output and checks

Assembler returns sorted items with observed state, acceptance, closure, first/last dates, reporting (reported/not_reported), rating freshness, score/band, escalation reasons, governance gaps and upstream escalation IDs. Checkpoint due (including today), overdue action, missing current update for material/unknown exposures, high score, critical impact, material/unknown issues and unscored material/unknown risks trigger review. An unresolved upstream item's direct escalation is propagated as potential exposure to downstream open items via documented edges; traversal handles cycles and excludes self. It does not compute schedule impacts, probabilities or business loss. Closed items retain history but have no direct active escalation. An accepted risk can still require escalation. Missing routing/checkpoint/trigger/owner appears in governance gaps.

Replay validates derived state exactly. Compare against the trusted prior record to check that its history is an exact prefix; replay alone cannot establish whether a whole ledger was replaced. Do not treat timestamps, evidence text or named authority as authenticated. The agent/reviewer must check source truth, source scope, real approval, mitigation effectiveness, event semantics, and unsupported policy. A missing validator or rejected proposal blocks automatic validated handoff.

## CLI

From the skill directory, save one proposal to a JSON file. Run:

```sh
python3 scripts/risk_state.py merge proposal.json --out accepted.json
python3 scripts/risk_state.py merge next.json --previous accepted.json --out next-accepted.json
python3 scripts/risk_state.py validate next-accepted.json --previous accepted.json
```

Existing output paths are never overwritten. Keep original proposals and trusted records separately. The [NOVA synthetic proposals](nova-proposals.json) comprise an array of five individual proposals; save each element separately to use the CLI. The [worked example](example.md) describes the expected progression.
