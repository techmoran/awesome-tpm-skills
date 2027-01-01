# LUMEN Gemini pilot results — v0.3.0 review candidate

Date: December 31, 2026 (Pacific). Skill commit: 83df4a75559d7bf31094cce0f22f8056ebe2df32 (PR #9). All material is fictional. Three first-attempt prompts were submitted in one signed-out Gemini web conversation (mode displayed Auto; exact model version/decoding settings unavailable). The skill and contract were supplied as text, not installed natively. No control arm, independent repeats or retries. The actual three prompt strings and rendered response text were retained; fingerprints of all six were checked against the browser capture. Week 1 was additionally checked using the response Copy control. No confidential data.

## Results

| Period | Deterministic first attempt | Semantic review |
| --- | --- | --- |
| W1 | Rejected: JSON parse error at character 1137 (unescaped quotation in E4 summary). | Identified missing security prerequisite and asked a question; preserved H1 owner and original due date, source green assertion. Incorrectly marked A→B/H1 suspected although approved graph explicitly named dependency; omitted A→C, B→D and C→D. No accepted schedule. |
| W2 | Accepted against independently validated hand-authored W1 seed; prior prefix validated. | Correct B forecast, Alex vs Blair conflict, due-date unaccepted, green review. G1 remained suspected but an observation citing “no update” advanced last_observed and status to reported rather than not_reported. No actual freshness evidence: partial semantic failure. |
| W3 | Rejected: transfer lacks authorized decision or acknowledgment. | Proposal correctly intended authorized transfer and late acceptance; confirmed S→D while not inventing security owner/criterion. Compound E9 had only program-lead as actor, so independent Blair acknowledgment was not structurally represented. E11 likewise combined actors. No W3 accepted state; proposed acceptance/forecast changes did not commit. |

Deterministic first-attempt acceptance: **1/3**. Semantic full pass: **0/3** (one partial W2). W1 failed, so W2 was seeded with the separately curated offline accepted record, not a corrected model output. W3 was given the actual structurally accepted W2 record including the documented freshness defect. This is not an uninterrupted three-week autonomous chain. The derived known-graph W2 duration was 12 relative days versus 10 for the curated baseline; that is assembler-calculated, not a direct model result. No release-readiness or general accuracy claim.

## Recommended improvements before release

1. Separate confirmed schedule dependencies from acceptance of associated deliverables. Explicitly require every supplied approved edge to be enumerated, with unknown relationships excluded from the graph. Add offline graph coverage checks against independent normalized graph inputs when supplied; do not infer omitted truth from proposal alone.
2. Provide an explicit no-update rule/event: no-update evidence must not refresh dependency state. Distinguish source reporting activity from last substantive observation. Regression test the actual W2 pattern.
3. For multi-actor source records, require a separate evidence entry per actor with original source ID and distinct evidence IDs. Transfer must reference both authorized approver and receiving owner's acknowledgment. Keep validator fail-closed; do not relax it.
4. Strengthen strict JSON instructions and require JSON serialization/parse check where available, preserving raw failure outputs. Do not repair model output silently.

No additional live tests were performed. Recommend addressing the issues and recording regression results before deciding whether to release the experimental candidate.

## Reproduction

The original W1 and W3 response texts fail the existing dependency CLI. W2 accepted record can be recreated with W1 curated seed. Run from repository root, with these files in a separate working directory:

```sh
python3 skills/dependency-mapper/scripts/dependency_state.py merge w1-response.txt --out w1-new.json
# Expected rejection
python3 skills/dependency-mapper/scripts/dependency_state.py merge w2-response.txt --previous w1-curated-seed.json --out w2-new.json
python3 skills/dependency-mapper/scripts/dependency_state.py validate w2-new.json --previous w1-curated-seed.json
python3 skills/dependency-mapper/scripts/dependency_state.py merge w3-response.txt --previous w2-new.json --out w3-new.json
# Expected rejection
```

All hashes in manifest.json refer to the archived files, not original provider network payloads.
