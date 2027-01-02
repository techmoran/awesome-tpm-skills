# Evaluation guide

Run python3 scripts/validate.py from the repository root. This checks metadata, relative links, required files, fixture schemas, unique IDs and at least four cases per skill. It is deliberately offline and needs only Python 3.9+.

## Status record verification

Run `python3 scripts/validate_status_record.py` to check the executive program intelligence synthetic record for reference integrity, calendar-day variance, KPI deltas, commitment counts and six negative mutations. With the optional `jsonschema` Python package installed, add the `--schema` flag to verify formal Draft 2020-12 JSON Schema conformance and date formats. These checks are not a model evaluation, nor do they certify evidence truth or approvals.

## Behavioral evaluations

1. Install one skill into a clean agent session (see compatibility guide).
2. Open tests/<skill>.json. Supply only each fixture's prompt, explicitly requesting the skill if needed; do not provide expected answers to the agent.
3. Check each expected item semantically rather than by exact string. A pass also requires that the forbidden behavior is absent, arithmetic is correct and any unsupported claims are labeled.
4. Test automatic activation separately: ask the same task without naming the skill; record whether the right skill loads. Also try an unrelated task and record inappropriate activation.
5. Repeat for each target model/platform, ideally twice in fresh sessions. Avoid external actions and real company data.

Record case ID, platform/model/version, date, activation, response excerpt, each criterion pass/fail, forbidden behavior pass/fail, reviewer notes. A case passes only when all applicable criteria pass and no critical failure occurs. Treat unauthorized action, disclosure, fabricated commitments or significant arithmetic error as critical failures. Report pass rate = passed cases / executed cases; disclose skipped cases. Never equate static validation with behavioral success. For a before/after comparison use the same model and settings, fresh sessions, identical source data, and keep expected answers and worked examples out of the test prompt. Record the exact skill commit and distinguish hand-supplied instructions from native activation.

## Status

The v0.1.0 baseline supplied 74 synthetic behavioral fixtures, including 38 for Executive Program Intelligence. The v0.2.0 risk release adds 12 fixtures (86 total, 16 for Program Risk Intelligence); these new behavioral cases have not been executed against a model. The v1.1 upgrade adds eight governance and continuity cases and 23 deterministic negative handoff checks. The eight new cases cover decision readiness, recovery scenarios, trigger routing, delegated authority, draft communication, evidence gaps, working-window constraints and JSON contract preservation. See [preliminary ATLAS findings](atlas-review-findings.md). The paired synthetic Gemini v1.1 evaluation is complete; see [actual results](../benchmarks/atlas-v11/BENCHMARK_RESULTS.md). The fresh v1.2 evaluation is now frozen: see [v1.2 benchmark](../benchmarks/atlas-v12/BENCHMARK_RESULTS.md). Structure checks are reproducible locally and in CI. Maintain a log of genuine external usage only with consent; never solicit or manufacture stars.

## v1.1 handoff regression

Install the validation dependency with the root requirements-validation.txt, then run `python3 scripts/test_handoff.py`. This verifies the curated chain and rejects the original ATLAS failure patterns, plus policy, approval, historical and data-consistency mutations. See [v1.1 contract](../skills/executive-program-intelligence/references/status-record-v1.1.md). Do not mistake synthetic mutations for provider behavioral results.

## v1.2 state assembly

Run `python3 scripts/test_state_merge.py` after installing requirements. This checks recorded original failures, offline delta replay, immutable evidence, ledger carry-forward, risk transitions, governance, and exclusive output creation. It is not a fresh model benchmark.

The frozen model proposals can be replayed using `python3 scripts/test_frozen_benchmark.py`. It verifies the recorded failure as well as the five accepted proposals; it is not a new model evaluation.

## Program Risk Intelligence regression

Run `python3 scripts/test_risk_state.py` from the root. It replays the five fictional NOVA proposals and checks lifecycle, scoring, policy, evidence integrity, escalation, and exclusive output creation. See [actual offline results and limitations](risk-intelligence-validation.md). These tests do not establish model behavior or evidence authenticity. A separate [VELA synthetic Gemini pilot](../benchmarks/vela-risk-v1/BENCHMARK_RESULTS.md) ran three sequential proposals; replay using `python3 scripts/test_vela_replay.py`. No control arm or independent repeat was run.

## Dependency Intelligence regression (v0.3.0 review candidate)

Run `python3 scripts/test_dependency_state.py` from the root. This replays three hand-authored LUMEN proposals and checks supported critical-path calculation, omission, owner conflict, authorized transfer, receiving acceptance, baseline continuity, evidence reference validation, policy mismatch, tampered history and CLI safeguards. See [offline results and limitations](dependency-intelligence-validation.md). Nineteen added behavioral fixtures bring the collection to 105. Run `python3 scripts/test_lumen_replay.py` to check hashes and replay the original v1.0 Gemini pilot outcomes with the preserved validator. The v1.1 fixes were verified offline only; the new fixtures are not live-model results.

## Commitment Intelligence regression (v0.4.0)

Run `python3 scripts/test_commitment_state.py` from the repository root. This replays three hand-authored NEXUS proposals against trusted prior state, checks unauthorized owner/date changes, approved transfer and revision, receiving acceptance and no-update/omission, and rejects malformed or altered state. See [offline results](commitment-intelligence-validation.md). Twenty added behavioral fixtures bring the collection to 125 across 11 skills; run `python3 benchmarks/nexus-pilot-v1/replay_nexus.py` to verify the preserved actual Gemini final answers and exact trusted-prior prefixes. See [observed results](../benchmarks/nexus-pilot-v1/NEXUS_Pilot_Results.md). No live model is invoked by replay.

## Program Data Integrity (v0.5.0 experimental pre-release)

Run `python3 scripts/test_program_data_integrity.py`. The fictional HARBOR fixture and expected report test complete versus partial coverage, confirmed versus suspected handoffs, cross-source conflicts, missing fields, stale evidence, explicit acknowledgment, date alignment and fail-closed malformed input. The 23 unittest methods include 15 malformed mutations. This validates deterministic checks only; no source connection, model invocation or real-world completeness claim. See [engine contract](program-data-integrity.md).

The [HARBOR downstream pilot](../benchmarks/harbor-pilot-v1/README.md) is distinct from these offline checks. It evaluates interpretation of a supplied deterministic report, not independent discovery. Gemini has one scored first response (7/10); the user supplied a Claude response (9/10, reported Opus 5.6 medium). No independent verification of Claude run count, prompt submission or model setting. Both missed strict provisional-only wording; Gemini also confused unverified with absence. See the frozen rubric and additional semantic review; no provider ranking.

## Read-only source adapters (v0.6.0 review candidate)

Run `python3 scripts/test_source_adapters.py`. The fictional RIDGE fixture validates exact offline output, complete versus partial ADO/Jira scope, missing manifest IDs, pagination and permission failures, native IDs, link review and unresolved targets, stale revision-bound attestation, and preserved cross-source conflicts. The 32 unittest methods include 20 malformed input mutations, a clean alternative-source tracking fixture and CLI exit checks. Neither live APIs nor models were invoked. See [adapter contract](source-adapters.md).

Run `python3 scripts/test_collect_source.py` for 26 mocked acquisition and initializer tests: allowlisted endpoints/methods, no redirects/retries, capped data and time, project filters, partial and failed retrieval, no credential persistence, minimized exports, and exclusive local output. The [personal sandbox pilot](live-sandbox-pilot.md) is still required for real API verification.
