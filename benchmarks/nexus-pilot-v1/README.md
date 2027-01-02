# Frozen NEXUS Gemini commitment intelligence pilot

[Original report](NEXUS_Pilot_Results.md) and [manifest](manifest.json) preserve a single three-period synthetic evaluation with three actual first-attempt final JSON answers, submitted prompts, full Gemini copied responses including its code traces, accepted states and the exact v1.0 validator. The archived report is dated January 1, 2027, before the release decision; the original PR commit was 8e541fd31b179ba77b924d11b15f6b7ee17bea2d.

Reproduce offline from repository root:

```sh
python3 benchmarks/nexus-pilot-v1/replay_nexus.py
```

Final-answer structural acceptance and planned scenario checks: 3/3, no evaluator retries or fallback. Conservative semantic review: 2 full passes and 1 partial (draft receipt versus explicit partial acceptance). Gemini's internal W1 serializer recovered from a Python error; scoring uses final answers, not the full trace. The evaluator validated and supplied prior state between periods. No native skill installation, independent repeats, control arm, broad accuracy claim or autonomous external actions. All data are fictional.

The release is experimental; see [offline validation](../../docs/commitment-intelligence-validation.md).
