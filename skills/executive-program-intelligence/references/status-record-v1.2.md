# v1.2 deterministic assembly (review candidate)

The wire format is still [status-record-v1.1.schema.json](status-record-v1.1.schema.json), with schema_version "1.1". v1.2 is a workflow version, not a schema migration. The [v1.1 contract](status-record-v1.1.md) remains normative for completed records. Use only a trusted, previously validated prior record; if migrating older chains, independently review them first. The strict gate can reject older records that passed v1.1 (e.g. rewritten evidence metadata).

## Proposal input

Return the usual v1.1 record fields, except:
- The evidence array contains **new observations only**. Cite old IDs from the prior record, without copying or rewriting old objects. An identical historical duplicate is tolerated; different content under the same ID is rejected. Corrections to source observations require a new uniquely identified observation referencing the old one, never replacement.
- The initial proposal omits commitment_history or supplies an empty array. Later proposals can omit unchanged historical windows; supply complete history rows (reported, corrected, evidence_ids, corrections) for windows with new corrections. The previous period becomes history automatically. The current period never enters history.
- All other record fields (including governance, risks, milestones, approvals and unknowns) are still mandatory. A proposal is not an accepted status record and need not pass the full wire schema before assembly.

The assembler uses the prior evidence and reported ledger as authoritative state, carries unchanged windows, merges historical evidence references, rejects conflicting IDs/window rewrites and validates the result. It does not infer or correct program health, arithmetic, risk classifications, approvals or factual claims. It never invents evidence. The strict validator checks immutable evidence contents, linked history windows and evidence references, fresh correction evidence, fresh risk-kind transition evidence and prohibits issue-to-risk regression. A newly identified risk can have a different ID and explicit relationship. The gate cannot infer risk/issue classification from prose; reviewers must still assess that judgment.

## Run from a repository or installed skill

Install from the repository root with `python3 -m pip install -r requirements-validation.txt`. Standalone installations need Python 3.9+ and the pinned compatible dependency listed there (jsonschema).

From the skill directory:

```sh
python3 scripts/merge_state.py first-proposal.json --out first-accepted.json
python3 scripts/merge_state.py next-proposal.json --previous first-accepted.json --out next-accepted.json
python3 scripts/validate_handoff_v12.py next-accepted.json --previous first-accepted.json
```

A nonzero exit blocks handoff. The output path must not exist; never use a rejected or partial output. Preserve original proposals separately for audit. If assembly rejects a proposal, request an explicit correction or human review; do not silently edit inputs. If the tool cannot run, no automated handoff is validated. The tools use no network or external action permissions.

This is not authentication, authorization, a cryptographic audit log, or a database. The caller must secure the trusted prior state, validate the complete chain in sequence, authenticate evidence and independently check real permissions. Full evidence records grow over time; archival storage and signed provenance are future work.

See the repository architecture and benchmark documentation for offline replay and review limitations.
