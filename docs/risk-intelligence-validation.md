# Program Risk Intelligence: offline evaluation

Development candidate for v0.2.0. All examples are synthetic. The offline regression run below is separate from the later VELA pilot. No production deployment or real-world effectiveness claim is made.

## Actual recorded run

- Environment: Python 3.12.16, standard-library runtime for risk state code.
- Command: `python3 scripts/test_risk_state.py`.
- Result: 16/16 unittest methods passed, including 19 separately asserted invalid proposal mutations within one test and additional CLI/replay negative assertions.
- Five NOVA periods replayed: medium risk (12), high accepted risk (20), realized issue (unscored), verified mitigation with open issue (unscored), closed issue.
- Twelve new behavioral fixtures were added (16 in the risk skill). They are prompts and expected criteria, not executed model responses.
- Full offline collection validation passed: 10 skill directories, 86 fixtures, metadata and Markdown links; all ten skill packages verified. Existing EPI status, handoff, state assembly and frozen ATLAS replay tests also passed.

The regression suite covers custom scoring thresholds, critical-impact override, unknown ratings, risk realization, omitted items, accepted-risk expiry and scope changes, invalid authority, closure, reopen, dependency reachability including cycles, tampered derived output, exact prior-prefix checking and exclusive output creation.

## Limitations

The contract supports a bounded 1–5 ordinal scoring policy, one program per ledger, strictly advancing calendar dates, and supplied authority IDs. It does not support retroactive corrections, complex enterprise policy migration, identity verification, calibrated risk forecasts, real-time monitoring, or direct scheduler integration. The validator cannot authenticate evidence, prove a decision was really approved, determine semantic correctness of closure evidence, or certify real-world compliance. It computes potential cascading exposure, not causal probability, business loss, or schedule impact. A human or separately authorized workflow must check actual sources and approve actions.

A separate [VELA synthetic Gemini pilot](../benchmarks/vela-risk-v1/BENCHMARK_RESULTS.md) accepted 3/3 sequential proposals on the first attempt. Run `python3 scripts/test_vela_replay.py` to replay the raw results. The model/version/settings were not recorded, and no control arm or independent repeat was run. The 12 new behavioral fixtures were not executed individually. Model portability and broader quality require separate evaluation. The frozen v0.1.0 ATLAS benchmark is unchanged.
