# Portable status record — v1.0

Use [status-record.schema.json](status-record.schema.json) for the JSON contract. It is an interchange format for observations and decisions, not an authoritative ledger or permission token. Schema conformance does not prove truth, authorization or causal impact.

- All dates are ISO 8601 dates (YYYY-MM-DD); v1 uses calendar-day variance; report non-calendar comparisons separately and do not mix conventions. Period end is inclusive, and as_of must not precede period end. Record unknown values as null, not zero or empty strings. Keep arrays empty if no supported entries; distinguish absent/unknown coverage in unknowns.
- Record IDs and item IDs must be stable within a program; evidence IDs are unique within a record. References in an item must resolve to evidence in the same record, including imported prior observations (with source, observation date and provenance). Never copy prior data as current evidence.
- A milestone's current signed variance is accepted actual minus effective approved baseline, or forecast minus that baseline if not accepted. Program health is not calculated from a mean of KPIs. Rebaselines retain original due date and each explicit approval.
- KPI values use their declared units (percent values are 0–100 if appropriate to the metric); signed deltas are actual minus comparison. When target/actual is unknown or incompatible, target_delta is null. When prior period is absent or not comparable, prior_delta is null. For percentage KPIs, delta is expressed in percentage points. The supplied target direction controls interpretation.
- Evidence references may be empty only for unknown/provisional findings; explain absence in unknowns. Evidence summaries should be concise, privacy-preserving and sufficient to find the original source.
- A risk/issue records observed vs potential effects, not invented impact. Decision records distinguish requested, approved, rejected and deferred; never set approved without explicit authority and supporting evidence.
- Use structured records only for authorized scopes and readers. Recheck freshness and approvals before reuse. When policy or scope changes, label comparisons as incomparable.

See the [worked example](example.md) and [sample record](sample-status-record.json) for a fictional instance. Consumers should validate against JSON Schema and check semantic consistency separately.
