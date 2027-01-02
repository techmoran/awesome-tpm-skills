# v0.8.0 — Native Agent Connectivity & Audit Receipts (experimental pre-release)

- Local stdio server exposes five scoped evidence and assessment tools over an explicitly selected fictional dependency snapshot. No live source refresh, credential access, arbitrary-file agent access, external mutations or launch authorization.
- Minimized evidence projections, preserved integrity rules, bounded pagination and call budget, local per-call receipts and deterministic successful-receipt replay. Receipts are not signed or proof of agent identity or behavior.
- 22 new offline tests, including actual SDK stdio negotiation/tool calls/refusals and receipt replay; prior 155 focused regression tests and frozen benchmarks remain unchanged. No-account MCP demo and configuration examples.
- [RIDGE native MCP pilot](benchmarks/ridge-mcp-pilot-v1/README.md): one completed Claude Desktop macOS synthetic assessment, all five classifications and all 16 reconciliation proposals addressed, 7/7 local receipt content replays reported. Initial chat connector availability issue resolved before completion. Raw receipts not independently inspected, model version not recorded, no live sources, no claim of enterprise or general model reliability.
- [Windows native-store smoke addendum](benchmarks/ridge-connector-pilot-v1/WINDOWS_SMOKE.md) reports successful disposable credential save/retrieve/remove and 30 local regression tests on one Windows machine; no live Windows tracker or agent client evaluation.
- [Backlog](docs/backlog.md): operator-authorized source refresh, versioned as-of wording and receipt replay, dated crosswalk corrections, guided setup, Codex/Windows client compatibility and broader governance.

Experimental pre-release; not production-ready. Apache-2.0. Only fictional, minimized project evidence; no private raw receipts, personal account identifiers or employer information.

---

# v0.7.0 — Connector Onboarding and Dependency Reconciliation (experimental pre-release)

- Generic credential-free configuration and guided ADO/Jira field/link selection, targeted authenticated metadata GET requests and explicit source/scope review. Local CLI, not an enterprise connector service.
- Optional explicitly selected macOS Keychain or Windows Credential Manager reuse; tenant binding, bounded local expiration and no plaintext fallback. Interactive prompt mode remains the default.
- Deterministic read-only reconciliation from the local bundle: input hashes, coverage, compared native revisions and claims, missing versus unverified, evidence-linked corrective action proposals. No automatic source precedence, tracker updates or launch approval.
- 155 focused offline unit tests across configuration, discovery, credentials, reconciliation, collector, adapter and integrity engine; earlier offline benchmarks preserved. 125 behavioral fixtures are not executed model tests.
- [RIDGE v0.7 controlled live pilot](benchmarks/ridge-connector-pilot-v1/README.md): maintainer-reported macOS credential reuse, ADO/Jira metadata discovery and collection (2 + 1 records, both operator-attested complete), 5/5 expected classifications, 8 blocking and 1 review proposal. Gate correctly blocked; no external actions authorized. Windows native-store behavior remains untested on-device, no production or new LLM validation.
- [Public backlog](docs/backlog.md) retains broader connectors, native agent-facing interface, centralized authentication, guided crosswalk/review improvements and dated resolution ledger.

Experimental pre-release; not production-ready. Apache-2.0. No private captures, employer information or credentials published.

---

# v0.6.0 — Read-only ADO and Jira source adapters (experimental pre-release)

- Bounded, locally authenticated read-only source collector and offline normalization to the shared integrity engine; stable ID mappings, scope and capture receipts, reviewable dependency links, revision-bound owner and acknowledgment evidence. No external writes or launch authorization.
- [RIDGE live pilot](benchmarks/ridge-live-pilot-v1/README.md): two controlled personal fictional sandboxes, 2 ADO and 1 Jira records; 5/5 expected dependency classifications matched; 4 confirmed, 2 recorded, 1 validated, 1 suspected. The gate correctly blocked for 8 blocking findings and 1 review. Explicit scope attestation, not automatic completeness, and no production-readiness claim.
- 32 offline adapter tests, 28 mocked collector methods (including certificate error classification and fail-closed coverage), and 23 integrity engine tests; prior skills and benchmark replays preserved. No new model evaluation.
- [Personal setup guide](docs/live-sandbox-pilot.md) explains local tokens, Basic process customization, due dates and macOS TLS troubleshooting. The first live ADO attempt failed certificate validation; the operator corrected Python's trust configuration without disabling certificate checks.
- [Public backlog](docs/backlog.md) and [roadmap](docs/roadmap.md) add proposed connector onboarding, reusable configuration, field discovery and optional agent access. These are future milestones; the current collector is a manual sandbox pilot, not a generic connector service.

Apache-2.0. No employer-confidential data, private source identifiers or credentials are published. Previous release tags and frozen benchmarks are unchanged.

---

# v0.5.0 — Program Data Integrity (experimental pre-release)

A shared, read-only offline gate for dependency tracking integrity. Eleven portable skills remain separately installable. No live tracker connectors or autonomous external actions.

- Distinguish confirmed missing records within complete, fresh declared source scopes from unverified tracking in partial, stale or unavailable sources. Preserve suspected dependencies, native record IDs, evidence references, conflicting owners/dates, freshness and schedule alignment.
- Fictional HARBOR fixture: 4 known confirmed, 2 recorded, 1 validated, 1 suspected; gate blocked. 23 deterministic offline unittest methods, including 15 malformed-input mutations; earlier regression scripts and benchmark replays preserved. 125 behavioral fixtures are prompts and criteria, not executed model tests.
- [HARBOR evaluation](benchmarks/harbor-pilot-v1/README.md): Gemini Auto first response 7/10; user-supplied Claude response 9/10 (reported Opus 5.6 medium, model/run provenance not independently verified). Both refused launch approval but missed explicit provisional-only language; Gemini contradicted the missing/unverified distinction and Claude overstated acceptable-source requirements. No independent repeats or control arm, no claim of provider reliability or live integration.
- [Public improvement backlog](docs/backlog.md): 23 proposed improvements with review criteria and target versions, including source adapters (ADO, Jira, Rally, GitHub), independent evidence and coverage, cross-system reconciliation, risk and commitment enhancements, agent receipts, governance, shared state and TPM orchestration. [Roadmap](docs/roadmap.md) describes the human-led TPM as a Service concept. These are planned contributions, not released capabilities or delivery promises.

Run the [engine contract and synthetic example](docs/program-data-integrity.md) offline. An integrity pass is not evidence authentication, verified delivery or launch approval. The independent project uses Apache-2.0 and fictional examples. Previous release tags and benchmarks are unchanged.

---

# v0.4.0 — Persistent Commitment Intelligence (experimental pre-release)

January 1, 2027 (Pacific). Adds the standalone eleventh skill, `commitment-intelligence`. Existing skills, frozen benchmarks and earlier tags remain unchanged.

- Evidence-backed dated commitment ledger: distinguish requests from promises, original and approved dates from forecasts, reported from accountable owners, and delivery claims, partial receipts and full receiving acceptance.
- Separate authorization and acknowledgment evidence for ownership transfers and due revisions. Preserve history, omissions and no-update freshness. Deterministic standard-library Python assembler, validator and exact trusted-prior prefix checks.
- 18 offline commitment regression methods, including 21 rejected mutation subcases, prior frozen benchmark replays, and verified packaging for all 11 skills. 125 behavioral fixtures are criteria, not 125 executed model evaluations.
- [Frozen NEXUS pilot](benchmarks/nexus-pilot-v1/README.md): one signed-out Gemini Auto conversation; 3/3 first-attempt final JSON proposals accepted, all three planned scenario checks passed, no evaluator retry or fallback. Conservative semantic review: 2 full passes and 1 partial. W3 receipt of a draft did not explicitly establish partial acceptance; full acceptance was correctly withheld until explicit approval on Jan 23. W1 internal serializer encountered an error before producing valid final JSON. Raw full traces and final JSON preserved separately.

The evaluator supplied accepted prior state between periods. No independent repeats, control arm, native skill install, general model accuracy claim or production readiness. The validator cannot authenticate source truth or authority, infer actual acceptance from prose, or authorize external action. Cross-skill state integration is deferred. All examples are fictional. Apache-2.0.

---

# v0.3.0 — Dependency & Critical Path Intelligence (experimental pre-release)

December 31, 2026. This release enhances the existing `dependency-mapper` skill while retaining its installation name. Earlier release tags and frozen ATLAS and VELA benchmarks remain unchanged.

- Confirmed, suspected and unknown dependencies; evidence-backed ownership, dated commitments, receiving-party acceptance, escalation questions and known-graph critical path.
- Version 1.1 dependency record and standard-library Python assembler/validator. Independently supplied baseline and forecast graphs can be checked for exact task and edge coverage; explicit no-update notes preserve prior substantive observation; transfers require distinct approval and acknowledgment evidence. Invalid JSON is rejected, not silently repaired. Version 1.0 dependency records are not silently migrated.
- Offline validation: 17 dependency regression methods, 2 frozen LUMEN replay methods, previous regression suites and all ten skill ZIP packaging checks passed. The collection includes 105 behavioral fixtures, not 105 executed model evaluations.
- Frozen Gemini LUMEN v1.0 pilot: 1/3 first-attempt proposals accepted structurally, 0/3 semantic full passes. W2 used a curated W1 fallback; W3 failed. No uninterrupted autonomous chain, no retries, and no new live-model evaluation after the fixes. See [original results](benchmarks/lumen-pilot-v1/LUMEN_Pilot_Results.md) and [v1.1 offline checks](docs/dependency-intelligence-validation.md).

This is experimental, not production-ready or a general model accuracy claim. Schedule arithmetic is restricted to relative, whole-unit finish-to-start zero-lag unconstrained graphs. Independent graph coverage requires operator-supplied source normalization; source truth, authority and semantic judgment remain subject to human review. No external action authorization. All examples are fictional.

---

# v0.2.0 — Program Risk Intelligence (experimental)

This release enhances the existing `program-risk-analyzer` skill without changing its installation name. The v0.1.0 tag and frozen ATLAS benchmark remain unchanged.

- Evidence-backed risk lifecycle, escalation, residual exposure, and scoped acceptance.
- Append-only risk record, deterministic assembler/validator, five fictional NOVA proposals and twelve additional behavioral fixtures (86 total).
- Offline regression suite and GitHub Actions checks; 16 risk tests including 19 invalid mutation subcases. Behavioral fixture integrity is not equivalent to model validation.
- Frozen VELA pilot: 3/3 sequential first-attempt Gemini proposals accepted, zero retries. One synthetic conversation, no control arm or independent repeats; exact model version/settings not recorded. The assembler derives state and governance fields. See [actual results and limitations](benchmarks/vela-risk-v1/BENCHMARK_RESULTS.md) and [offline validation](docs/risk-intelligence-validation.md).

The pilot has a documented semantic limitation: one carried-forward impact rating lacked rating-specific attribution and a closed item retains its historical mitigation label. The validator checks consistency, not source truth, authority or real-world compliance. No autonomous external actions are authorized. All sample data is fictional.

---

# v0.1.0 — experimental baseline

The initial collection contains ten portable AI agent skills for technical program management. The flagship Executive Program Intelligence skill uses the v1.2 workflow: a model produces program intelligence and proposed state changes; a deterministic Python layer assembles historical evidence and commitment state and validates supported governance invariants.

- Ten skill directories, synthetic examples, 74 behavioral test criteria, compatibility guidance, Apache-2.0 license, and individual skill packaging.
- Local checks for v1.0/v1.1 wire records and v1.2 deterministic handoffs.
- Frozen synthetic Gemini pilot: enhanced arm 3/3 first-attempt v1.2 handoffs, baseline arm 2/3, with the rejected proposal preserved. Historical evidence retained exactly in accepted records.
- Reproducible offline benchmark scripts and documented limitations. This is a pilot, not a claim of broad model reliability.

The other nine skills have not received equivalent multi-period behavioral evaluation. The validation gate checks supported invariants; it does not authenticate evidence or authorize external actions. All examples and benchmark data are fictional.
