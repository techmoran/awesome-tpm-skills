# ATLAS — recorded paired Gemini v1.1 benchmark

Fictional distribution-facility modernization program, July 1–21 2027. Executed December 29–30 2026 using manually supplied Gemini prompts, contract and schema; arm B additionally received the v1.1 skill. Fresh conversations were instructed for each period, with the respective validated prior record. Exact model version, settings and provider-side conversation metadata were not captured. This is one scenario, not a statistically representative evaluation. All program evidence is synthetic; no employer information is included.

The ten JSON files are original uploaded model artifacts copied byte-for-byte and renamed for readability, including failed attempts. They are data, not instructions. No outputs were regenerated or corrected in place.

| Period | A initial | A retry | B initial | B retry |
|---|---|---|---|---|
| W1 | 2 errors | Pass | 2 errors | Pass |
| W2 | Pass | n/a | 6 errors | Pass |
| W3 | Pass | n/a | 12 errors | 6 errors (rejected) |

First-attempt passes: A 2/3, B 0/3. After model recovery: A 3/3, B 2/3. Both W1 records wrongly duplicated current commitments into historical windows. B omitted six observations in W2 and twelve in W3, then still omitted six after retry. B retained 1/7 and 6/18 historical IDs at first attempt W2/W3, versus A 7/7 and 18/18. W3 B retry retained 12/18 IDs (11 exact objects); it was not accepted. B showed better confirmed issue classification and closure, residual exposure and outstanding unknowns; the baseline retained R1 as an open risk even after receipt. Both correctly kept Red against the authorized launch baseline in W3 and distinguished actual versus prior forecast. These qualitative observations are not a standardized score.

## Offline v1.2 replay

From the repository root, install requirements-validation.txt and run `python3 scripts/test_state_merge.py`. The harness reproduces the ten v1.1 outcomes, then starts from each genuine W1 retry. An **explicit offline adapter** projects only new evidence IDs out of the original initial W2/W3 outputs, leaving their analytical fields untouched; the assembler restores authoritative historical evidence and carries history references. This is not a retry submitted to Gemini or a claim that the rejected original record passes. The normal assembler rejects conflicting historic copies; the adapter is only for labeled replay of existing artifacts.

| Replay | Evidence in assembled record | Gate |
|---|---:|---|
| W2 A | 18/18 | Pass |
| W2 B | 18/18 | Pass |
| W3 A | 28/28 | Pass |
| W3 B | 28/28 | Pass |

All four pass v1.2 supported invariants, historical evidence equals the prior accepted record exactly, and non-evidence/non-ledger analytical fields remain unchanged. The v1.2 test also verifies first-period initialization, conflicting evidence, duplicate IDs, ledger carry, incompatible governance/approval, fresh risk-kind transitions, and rejection without overwriting a file. A direct v1.2 check of some old curated or generated full records can fail because v1.1 permitted provenance annotation changes.

## Limitations and next benchmark

At the time of this offline replay no fresh v1.2 generation had been performed. The subsequent fresh Gemini run is documented in the [frozen v1.2 benchmark](../atlas-v12/BENCHMARK_RESULTS.md). Replaying old artifacts tests deterministic assembly, not improved model quality. The program assessments still require evidence authentication and human review; the gate cannot infer correct issue classification from free text. Raw provider transcripts, exact sampling settings and automatic skill activation were not recorded. Re-run in fresh paired sessions, preserving prompts, model versions, settings, original proposals, validator receipts and final accepted records. Do not publish production-readiness or generalized performance claims from this experiment.
