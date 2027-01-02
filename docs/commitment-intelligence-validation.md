# v0.4.0 Commitment Intelligence offline validation

January 1, 2027 (Pacific time). These results use manually authored fictional NEXUS inputs and mutations, not model responses.

| Period | Expected and observed deterministic result |
| --- | --- |
| W1 | C1 Alex/Jan 15; C2 remains a request; C3 Casey/Jan 20. |
| W2 | C1 reported Sarah/Jan 22, authorized state Alex/Jan 15; both conflicts visible, original past due unverified, forecast exceeds approved date. C3 explicit no update leaves last observed Jan 8, last reported Jan 16. C2 not reported. |
| W3 | C1 authorized transfer and separate revision preserve original promise; +7 days approved revision; partial acceptance and delivery claim remain distinct from Jan 23 receiving acceptance. Late against both dates. C3 overdue and stale, C2 still requested. |
| Offline control | Approved Jan 23 extension yields on-time against revised due, late against original. Removing transfer/revision retains conflicts. Removing full acceptance leaves active commitment. |
| Regression | 18 unittest methods passed, including 21 rejected mutations, plus duplicate scope, receipt/authorization, old evidence, cancellation, tamper and CLI checks. |

Reproduce using `python3 scripts/test_commitment_state.py`. The [source notes](nexus-source-notes.md), [proposal fixture](../skills/commitment-intelligence/references/nexus-proposals.json) and [contract](../skills/commitment-intelligence/references/commitment-record.md) are separate. The [separate frozen NEXUS model pilot](../benchmarks/nexus-pilot-v1/README.md) recorded 3/3 structurally accepted first-attempt final answers and planned checks, with 2 full semantic passes and 1 partial. No evaluator retries or fallback; W3 draft receipt was not explicit partial approval. The 20 new behavioral fixtures are test prompts, not executed model evaluations.

Limitations: operator-provided stable IDs and policy, source truth and semantic meaning require human review. No evidence authentication, automatic external actions, historical correction, terminal reopen, cross-skill merge or quantity-based partial receipt. Prior-prefix verification requires the independently retained trusted prior; standalone replay is not proof of authenticity.
