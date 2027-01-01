# Dependency Intelligence: offline validation for v0.3.0 review

Executed locally on December 31, 2026 (Pacific time). The three [synthetic LUMEN proposals](../skills/dependency-mapper/references/lumen-proposals.json) were hand-authored test inputs; they are not model responses. They exercise the deterministic state layer and not the agent's ability to extract missing information from raw notes. All evidence and actors are fictional.

| Test | Actual result |
| --- | --- |
| Week 1 | Known graph 10 days, A→B→D critical, C slack 3; G1 suspected, not part of graph; green requires review. |
| Week 2 | Known graph 12 days, +2 same topology; C slack 5; Alex retained, Blair reported conflict; H1 unaccepted at original due date; G1 explicitly no update; not reported substantively and retained, last observed Feb 5 and last reported Feb 12. |
| Week 3 | Known graph 12 days, +2 descriptive after adding S→D; S slack 6, original H1 promise retained, accepted late Feb 17; security acceptance and owner remain unknown. |
| Deterministic suite | 17/17 unittest methods passed, including 19 invalid proposal mutations rejected in one subtest group, derived/history tamper controls, CLI exclusive creation, retirement and reopening, and unsupported schedule cases, independent baseline/forecast graph omission and mismatch, no-update freshness and distinct transfer evidence. |
| Repository checks | 10 skill directories, 105 behavioral fixtures (23 dependency fixtures), metadata and relative links passed. All ten skill ZIPs packaged and verified. |
| Existing regressions | Status sample and handoff checks, v1.2 transitions, frozen ATLAS (five accepted and one expected rejection), risk suite (16/16) and frozen VELA replay passed. No additional model calls after the original pilot. |

Reproduce from repository root using the commands in [README](../README.md). The enhanced runtime is Python standard library only. The full collection's handoff validation uses the existing requirements file.

## Frozen model pilot

The [original LUMEN Gemini evaluation](../benchmarks/lumen-pilot-v1/README.md) had 1/3 structurally accepted first attempts and 0/3 semantic full passes. Two frozen replay tests reproduced all outcomes and verified the archived hashes. The subsequent v1.1 offline fixes do not change those results or demonstrate live-model improvement.

## Limitations

- Scope is a relative finish-to-start directed graph with zero lag, whole units, no calendar/resource constraints. Unsupported cases are withheld. A confirmed graph may still be incomplete. Optional independent graph checks compare declared tasks, durations and edges exactly, but cannot establish the completeness or authenticity of the independent source. Known-graph results do not predict calendar delivery dates.
- Source actor tokens, evidence references, and explicit transfer/acceptance decisions are checked structurally. The assembler cannot authenticate their meaning, completeness, or authority. Human semantic review is necessary. Unseen dependencies cannot be discovered with no signal.
- The baseline is frozen after its first recorded snapshot. Task deletion, approved rebaseline, changes to the policy/schedule method, and historical migration are deliberately unsupported in this version. Handle them through review, never silent changes.
- Historical state is protected against changes only with the independently retained trusted prior; standalone deterministic replay does not prove provenance. Current views are derived and may not show every prior event, which remains in the period ledger.
- The extra behavioral fixtures are evaluation prompts and criteria, not executed model tests. No new model success rate or platform compatibility is claimed. This remains an implementation review candidate, not a production release.
