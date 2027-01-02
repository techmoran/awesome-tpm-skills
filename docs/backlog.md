# Public improvement backlog

This is a proposed, contributor-facing list for awesome-tpm-skills. Each item describes a problem to solve and a review criterion. Version targets are sequencing guidance, not deadlines or commitments. Released capabilities are listed in the [changelog](../CHANGELOG.md); see the [roadmap](roadmap.md) for the broader TPM as a Service direction.

## Next: source intake and integrity

**v0.6 experimental:** [ADO/Jira adapter contract and RIDGE tests](source-adapters.md) address IN-02 and parts of IN-01, IN-03, IN-04, IN-06 and IN-09. The [controlled live pilot](../benchmarks/ridge-live-pilot-v1/README.md) verified narrow personal sandbox retrieval and integrity outcomes; broader connector compatibility, full reconciliation and downstream model evaluation remain open. The following items are proposed exit criteria, not completion claims. The [v0.7 experimental connector onboarding](connector-configuration.md) addresses part of IN-10 with a generic wizard, targeted authenticated read-only metadata discovery, reviewed candidate selection, local catalog checks, independent inventory composition and coverage status. Optional macOS/Windows native credential reuse has fake-store tests, and read-only reconciliation proposals address part of IN-07. The [v0.7 RIDGE connector pilot](../benchmarks/ridge-connector-pilot-v1/README.md) reports live macOS credential reuse, discovery, collection and nine reconciliation proposals. The [post-release Windows smoke](../benchmarks/ridge-connector-pilot-v1/WINDOWS_SMOKE.md) reports a successful synthetic native credential lifecycle; Windows live tracker access, broader project selection, centralized credentials and dated resolution workflow remain open. The [v0.8 experimental MCP interface](mcp-connector.md) addresses part of IN-11 and GOV audit needs with a startup-selected snapshot, scoped tools and local receipt replay. The [one Claude Desktop macOS pilot](../benchmarks/ridge-mcp-pilot-v1/README.md) reports seven successful local receipt content replays and correct interpretation. Codex, Windows client and live agent source refresh remain open.

| ID | Improvement | Proposed target | Review criterion |
| --- | --- | --- | --- |
| IN-01 | Preserve missing vs unverified in downstream prose | v0.6 | A consuming agent never asserts absence or creates a replacement based on partial/unavailable/stale coverage. Blocked gate is explicitly provisional only; verify with HARBOR and negative fixtures. |
| IN-09 | Preserve acceptable-source semantics in downstream guidance | v0.6 | A dependency need not be duplicated in every acceptable tracking system; check all observed eligible records for conflicts and required source coverage independently. Add an alternative-source fixture and downstream interpretation test. |
| IN-02 | Versioned adapter and normalized data contract | v0.6 | One source-independent snapshot; explicit project scope, stable native IDs, pagination and retrieval timestamps, freshness and completeness; failures cannot become empty complete results. |
| IN-03 | Azure DevOps read-only adapter | v0.6 candidate | Map authorized work item and dependency links to the contract; fictional fixtures first, scoped permission review and documented controlled live pilot before claiming compatibility. |
| IN-04 | Jira read-only adapter | v0.6 candidate | Same contract; capture cross-project issue links, pagination and inaccessible items without inferring coverage. |
| IN-10 | Generic connector onboarding and management | v0.7 | Source-independent configuration, guided connection and project selection, field/link type discovery, read-only scope tests, explicit coverage review, external credential storage. No RIDGE-specific assumptions, credentials in configuration, or implied write access. |
| IN-14 | Versioned simulated-as-of wording and receipt replay | Later | Explicitly distinguish simulated snapshot dates from current/fresh status; version result envelopes and retain offline replay of prior receipts. |
| IN-13 | Operator-authorized agent source refresh | Later | Explicit per-source scope and refresh authorization, no agent-selected arbitrary URLs/paths or secrets, preserve reviewed prior and candidate receipts, invalidate mismatched revision attestations, no automatic coverage or tracker writes. |
| IN-12 | Guided local crosswalk review and onboarding diagnostics | v0.8 candidate | Clear case-insensitive explicit confirmation, actionable validation messages without secrets, guided review-and-save of a new snapshot, explicit revision-bound attestations and no silent mapping or replacement. |
| IN-11 | Agent-facing connector access | v0.8 candidate | Optional MCP or equivalent interface exposing scoped minimized evidence and integrity receipts; no raw secrets, unrestricted access, unapproved external mutations or claimed model compliance. Keep local CLI and file import modes. |
| IN-05 | Rally and GitHub adapter candidates | Later | Contributor-led fixture implementations that pass the common adapter tests; verify current vendor API and read-only permission scope before live use. |
| IN-06 | Data freshness, scope and provenance | v0.6–v0.7 | Retain query scope, source record IDs and dates; surface missing evidence, incomplete retrieval, failed authorization and stale results as distinct findings. |
| IN-07 | Cross-system canonical IDs and reconciliation | v0.7 | Explicit reviewed crosswalk; no fuzzy automatic merges, source precedence or dropped records; preserve conflicting claims and dated resolution. |
| IN-08 | Discover untracked or suspected dependencies | v0.7 | Use authorized meeting notes, schedules, vendor commitments and steering evidence to propose suspected handoffs; require confirmation before promoting them to facts ([#6](https://github.com/techmoran/awesome-tpm-skills/issues/6)). |

## Improve existing intelligence

| ID | Improvement | Proposed target | Review criterion |
| --- | --- | --- | --- |
| SK-01 | Evidence-backed status, uncertainty and stale claims | v0.6–v0.8 | Unsupported on-track claims and missing updates cannot become green; distinguish last observed from last reported ([#7](https://github.com/techmoran/awesome-tpm-skills/issues/7)). |
| SK-02 | Commitment owner and date history | v0.7–v0.8 | Preserve dated promises, original/current dates and previous owners; separately validate explicit transfer and acceptance; add historical correction and partial-delivery edge cases ([#8](https://github.com/techmoran/awesome-tpm-skills/issues/8)). Current v0.4 baseline supports explicit transfers/revisions, not all historical corrections. |
| SK-03 | Schedule and critical-path coverage | Later | Expand beyond the current relative finish-to-start graph only with documented tests for lag, schedule calendars, resource constraints and approved rebaselines; withhold unsupported calculations. |
| SK-04 | Risk policy and evidence | Later | Test policy changes, historical correction and closure evidence meaning; distinguish exposure from causal probability and business loss, no fabricated calibrated forecasts. |
| SK-05 | Launch-readiness and executive reporting integration | v0.8 | Pass integrity findings with evidence to readiness and reporting skills; block unconditional readiness claims while allowing provisional analysis. |
| SK-06 | Extend coverage of the remaining portable skills | Ongoing | Add fictional edge cases and documented model evaluations where appropriate; do not infer reliability from the fixture count. |

## Governed orchestration and usability

| ID | Improvement | Proposed target | Review criterion |
| --- | --- | --- | --- |
| GOV-01 | Shared program state | v0.7–v0.8 | Versioned program, milestone, dependency, risk, commitment and evidence IDs; preserve trusted prior, approved corrections and policy version. |
| GOV-02 | Agent receipts and audit trail | v0.8 | Record source references, the gate result, accepted/rejected state proposals and approvals; distinguish actual actions from claimed actions. No claim of source authenticity without independent verification. |
| GOV-03 | Authorization and post-action validation | Later | Read-only by default; any future mutation requires explicit approval, least privilege, idempotency, receipt and post-action policy check; no autonomous launch approvals or irreversible actions. |
| GOV-04 | TPM Orchestrator | v0.8 | One synthetic multi-period workflow connects specialized skills and rejects unsupported state changes. |
| GOV-05 | Human-led TPM as a Service prototype | v1.0 concept | Human TPM retains accountability; review integrated synthetic workflow, limitations and pilot criteria before external use. |
| GOV-06 | Long-lived evidence retention | Later | Design archival references and independent attestations to control ledger growth without discarding history. |
| QA-01 | Portable evaluation and regression harness | Ongoing | Frozen inputs, raw first responses, rubric, exact model settings when available, failures, offline tests; no pooled scores across unlike pilots. Add controlled comparison only when it answers a specific question. |
| QA-02 | Contributor starter tasks and installation guidance | Ongoing | Document run commands, synthetic adapter fixtures and platform-specific setup. Label unsupported integrations clearly; contributions require no real employer data. |

## How to contribute

Pick an item and discuss the scope in [GitHub Issues](https://github.com/techmoran/awesome-tpm-skills/issues) before substantial implementation. Include reproducible fictional examples, expected results and limitations. The highest-priority contribution areas are read-only connector fixture design, coverage/error handling, and adversarial examples for incomplete evidence. See [CONTRIBUTING.md](../CONTRIBUTING.md).

The backlog is not a promise to build every adapter or feature. No production-readiness, integration or model reliability claim is made until it is separately validated.
