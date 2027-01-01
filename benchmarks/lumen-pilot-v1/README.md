# Frozen LUMEN Gemini pilot (v1.0)

[Original results](LUMEN_Pilot_Results.md) and [manifest](manifest.json) preserve the observed first-attempt responses and the independently curated W1 fallback. The original report describes the validator path as it existed at commit 83df4a75559d7bf31094cce0f22f8056ebe2df32. The exact v1.0 implementation is archived here so the original results can still be reproduced after v1.1 changes.

From the repository root:

```sh
python3 scripts/test_lumen_replay.py
```

W1: rejected (invalid JSON). W2: accepted against the curated W1, with a known freshness defect. W3: rejected (transfer approval/acknowledgment evidence). No live model calls or output correction in replay. All inputs are fictional. This is not an uninterrupted autonomous chain or a broader model comparison. See [v1.1 offline evaluation](../../docs/dependency-intelligence-validation.md) separately.
