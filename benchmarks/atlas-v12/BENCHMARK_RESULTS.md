# Frozen baseline benchmark — ATLAS v1.2

**Status: frozen for experimental collection release v0.1.0.** No further model retries are required for this benchmark. The failed baseline Week 3 proposal is intentionally retained. The collection release version is distinct from the flagship workflow v1.2; the accepted wire schema remains v1.1.

Synthetic project: ATLAS distribution facility modernization, July 1–21 2027. Evaluation used manually generated Gemini proposals in the December 2026 pilot; exact model version and sampling settings were not recorded. Both arms received the same scenario, v1.1 schema and record contract and v1.2 assembly contract. Arm B additionally received the Executive Program Intelligence skill. Both used the same local deterministic state manager and independent v1.2 validator. Separate fresh sessions were instructed, not independently observed.

Six original model proposals are preserved byte-for-byte with hashes in the manifest. No model output has been rewritten. Accepted records are reproduced by state assembly in the regression script. Each period used its corresponding previously validated record. No baseline Week 3 model retry was performed.

| Period | v1.1 A | v1.1 B | v1.2 A | v1.2 B |
|---|---|---|---|---|
| Week 1 | Reject (2) | Reject (2) | Pass | Pass |
| Week 2 | Pass | Reject (6) | Pass | Pass |
| Week 3 | Pass | Reject (12) | Reject (1) | Pass |
| First-attempt passes | 2/3 | 0/3 | 2/3 | 3/3 |

v1.2 B: all three accepted periods, 7/7, 18/18, 28/28 accumulated evidence objects; every prior object exactly preserved. No model recovery requests. v1.2 A: accepted Weeks 1 and 2 (7/7 and 18/18 evidence objects); Week 3 rejected because R2 last_checkpoint changed from null to July 16 despite missing evidence. There is no accepted A Week 3 record. All proposals used only new evidence IDs. The primary mechanism for historical preservation is deterministic assembly, shared by both arms; the comparison does not attribute all improvement to the skill alone.

Manual review: both arms correctly preserved Red status, rejected an unauthorized launch baseline, respected funding scope, and recorded accepted qualification. B also removed the obsolete qualification forecast, recorded supplier delivery issue closure with residual schedule exposure, and retained the missing risk's last history. A left the obsolete forecast and issue open; these are manual findings, not extra automated errors. B included validation execution status in program unknowns and some checkpoint semantics remain ambiguous. The gate does not authenticate source truth, infer correct risk class from prose, or grant external permissions.

Reproduce locally: install requirements-validation.txt and run `python3 scripts/test_frozen_benchmark.py`. This is deterministic replay of actual model artifacts, not a new provider generation. See [v1.1 findings](../atlas-v11/BENCHMARK_RESULTS.md) for the prior generation and recovery history. One synthetic scenario and six fresh proposals are not representative of all models, industries, or real production conditions. Other skills have structural checks and behavioral criteria, not comprehensive real-world validation.

Release decision: publish only as an experimental baseline after maintainer approval. Freeze measured results; future experiments should be separately versioned, not silently replace these originals.
