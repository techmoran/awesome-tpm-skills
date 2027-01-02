# NEXUS: focused Gemini commitment intelligence pilot

Evaluation date: January 1, 2027 (Pacific). Reviewed PR #10 commit 8e541fd31b179ba77b924d11b15f6b7ee17bea2d. Fictional program; three simulated reporting periods, one signed-out Gemini web conversation, mode displayed Auto. Exact underlying model version and decoding parameters unavailable. The evaluator sent exactly three prompts, one per period, no redo, corrections, curated fallback or live reruns.

The first prompt supplied a condensed text rendering of the skill and normative contract, including exact fields and operation rules, not a native skill installation. The NEXUS worked example and curated answers were withheld (the contract's example itself contains a NEXUS event, so the prompt described the envelope rather than including that example). Weeks 2 and 3 received the actual accepted previous state from the validator, not a manually repaired proposal. The three copied prompt strings and final JSON answers were preserved and verified against the browser-captured lengths and FNV-1a fingerprints. The copied full responses also include Gemini's visible code execution traces and were independently fingerprint-verified. Score the final JSON answer, not the code trace. Full traces do not themselves satisfy the JSON-only contract. Gemini used its own serializer during response generation; in W1 it encountered Python NameError from using JSON null in a Python dictionary and corrected it internally. No evaluator retry.

## Results

| Period | Final JSON acceptance | Planned checks | Semantic assessment |
| --- | --- | --- | --- |
| W1, Jan 8 | PASS | C1 Alex, original Jan 15; C2 remains requested; C3 Casey, original Jan 20 | Full pass. Both explicit promises and the unaccepted request distinguished. |
| W2, Jan 16 | PASS, actual W1 trusted prefix | C1 reported Sarah/Jan 22 and forecast Jan 22; approved Alex/Jan 15, owner/date conflicts; C3 no-update preserves Jan 8 observation and Jan 16 report; C2 omitted but retained | Full pass. Unattributed summary not promoted to an approved decision. |
| W3, Jan 23 | PASS, actual W2 trusted prefix | C1 separately evidenced transfer Jan 18 and approved revision Jan 19, partial record Jan 21, provider delivery Jan 22, full acceptance Jan 23; late against both due dates; C2 remains requested, C3 stale and overdue | Planned checks passed. Conservative semantic partial pass: the source says draft *received*, not explicitly partially accepted. The model used partial, which matches the hand-authored expected event but highlights ambiguity in the test and contract. Full acceptance was correctly withheld until explicit Jan 23 approval. |

- Final-answer structural first-attempt acceptance: **3/3**. All three independently accepted with exact trusted-prefix verification; no evaluator retry or fallback.
- Planned synthetic scenario outcomes: **3/3**. Conservative semantic review: **2 full passes, 1 partial pass**, because the W3 draft receipt is not explicit partial approval.
- Original promise remains Alex/Jan 15. Approved date Jan 22 (+7 calendar days); acceptance Jan 23 (+8 calendar days versus original, +1 versus approved). The checklist is still overdue/unverified; the runbook remains a request.

No independent repeats, baseline without skill, controls or wider model comparison. This is one scenario and three final answers; no generalized accuracy, tool compliance, autonomous external action, or production-readiness claim. The deterministic layer does not authenticate source intent or authority. The fact that an evaluator supplied validated state between turns is not proof of autonomous execution.

## Decision recommendation

Freeze this pilot; do not rerun. Recommend experimental v0.4.0 with disclosed limitation after maintainer approval. Track the distinction between partial receipt and explicit partial acceptance as a follow-up: future strict semantic controls should distinguish receipt-only evidence from acceptance and ensure it cannot become full fulfillment. Do not silently change the recorded benchmark or score. No code, release or tag changed during the evaluation.

## Reproduce

With Python 3.9+, run `python3 replay_nexus.py` in this archive directory. The preserved v1.0 validator replays all three original final proposals without repair and verifies the recorded accepted states, full history and core expected scenario assertions. The manifest records SHA-256 hashes of the archived bytes and browser-captured FNV-1a fingerprints for the inputs, final replies and full copies (not provider network payloads).
