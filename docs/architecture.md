# Executive Program Intelligence — v1.2 architecture

Agent instructions generate analytical judgments and a proposed state transition. A deterministic layer owns historical evidence and commitment window continuity. The final gate checks supported invariants.

```mermaid
flowchart TD
  S[Current synthetic or authorized source observations] --> A[Agent: analysis and proposal]
  P[Trusted validated prior status record] --> A
  A --> M[State assembler: new evidence and ledger updates]
  P --> M
  M --> V[Strict v1.2 handoff validator]
  V -->|Pass| N[New accepted v1.1-format status record]
  V -->|Reject| R[Keep original proposal; request correction or review]
  N -->|Next period| P
```

- Model: evaluate health and evidence, calculate metrics, propose actions, distinguish confirmed risk/issue and maintain other domain fields.
- Assembler: immutable prior evidence, stable IDs, unique new observations, linked commitment ledger; no autonomous correction of model judgment.
- Validator: v1.1 schema and supported invariants plus strict evidence equality, history reference retention, no injected windows, fresh evidence for risk-kind changes and historical corrections.
- Operator: authenticate evidence and approvals, review unsupported policies, maintain trusted storage and permission checks, decide publication.

The [workflow contract](../skills/executive-program-intelligence/references/status-record-v1.2.md) defines the interface. The [benchmark](../benchmarks/atlas-v11/BENCHMARK_RESULTS.md) distinguishes actual recorded v1.1 outputs from offline v1.2 replay. This is a local review candidate, not an autonomous execution agent, database, or universal policy engine. Evidence arrays still grow linearly; archival references and attestations require future design and testing.
