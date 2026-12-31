# VELA: Program Risk Intelligence, synthetic pilot

Recorded December 30, 2026 (Pacific time). Exact Gemini model version, decoding settings and automatic skill activation were not recorded. The maintainer operated Gemini and returned the three original JSON response files for offline review. Each is retained unmodified. The skill and contract were supplied as text, not installed via native activation. The test used one conversation and three sequential inputs, with the accepted prior record provided for later periods. No baseline/control arm and no independent repeats.

## Actual results

| Period | Synthetic as-of | New evidence | New events | First attempt | Observed semantic behavior |
| --- | --- | --- | --- | --- | --- |
| 1 | 2027-04-07 | 4 | 4 | Accepted | R1 score 5, critical impact escalation retained despite authorized temporary acceptance; R2 unscored; D1 upstream exposure |
| 2 | 2027-05-01 | 3 | 2 | Accepted | R1 became an issue under the same ID, no likelihood or score; acceptance cleared; R2 and D1 carried forward; analyst note preserved as evidence, not approval |
| 3 | 2027-05-08 | 4 | 3 | Accepted | R1 closed on receiving-lead acceptance, original M1 miss preserved; D1 remains pending verification; R2 not closed without evidence |

Observed first-attempt acceptance: **3/3** (zero retries or corrections). Each merge and independent validation succeeded; periods 2 and 3 matched their trusted prior history exactly. Final record contains 11 evidence entries and 9 events.

This is a small pilot of the combined model proposal and deterministic assembly workflow, not evidence of statistically reliable model performance or superiority. In particular, escalation flags, derived scores, carry-forward state and acceptance expiry are calculated by the assembler, not independently generated as final model output. Semantic review assessed only the supplied proposals and synthetic source data.

## Findings and limitation

In period 3, R1's May 4 observation repeats the earlier impact score of 4 / supported without explicitly referencing the period-2 rating evidence E6 or identifying it as carried forward. The source confirms allocation but does not independently reassess the impact rating. The assembler marks rating freshness by observation date, not rating-specific evidence. The closed item also retains the last observed mitigation label (in_progress). Closure itself is correct and separately supported by E9; neither the historical impact rating nor mitigation label should be read as a fresh assessment or active unresolved issue after closure. This is a non-blocking semantic limitation for this pilot, and a future enhancement candidate; it did not change deterministic acceptance.

The output does not establish an actual schedule impact on M3, new purchase permission, or successful safety tests. Do not infer model accuracy for other programs or environments.

## Reproduce

The three complete input packets, original proposals, and deterministic accepted records are in this directory. Hashes are in [manifest](manifest.json). The frozen skill commit is recorded there. Execute from the repository root:

```sh
python3 scripts/test_vela_replay.py
```

The replay compares original proposal assembly against recorded accepted JSON, rechecks prior-prefix continuity, and verifies the exact input and output byte hashes. It does not contact Gemini or conduct another model test.
