# Roadmap: toward TPM as a Service

This is a proposed direction for an independent open-source project, not a delivery commitment or a claim that an integrated service exists today.

## Problem

Small product teams and startups often have a TPM lead but limited capacity for recurring coordination work. Information is scattered across schedules, meeting notes, issue trackers and status reports. A promising use of AI is to help a human TPM reconcile that material, identify missing information, maintain records across periods and prepare decisions. An agent must have permission to access the evidence; a human retains accountable decisions, stakeholder relationships and authorization of consequential actions.

## Milestones

| Version | Proposed focus | Exit criterion |
| --- | --- | --- |
| v0.1.0 | Executive Program Intelligence | Frozen ATLAS benchmark and tagged baseline |
| v0.2.0 | Program Risk Intelligence | Frozen VELA pilot, offline replay, maintainer-approved release |
| v0.3.0 | Dependency & Critical Path Intelligence | Distinguish confirmed and suspected handoffs; replay dependency state and supported schedule calculations |
| v0.4.0 | [Commitment Intelligence](commitment-intelligence-design.md) | Dated promise and owner ledger, explicit transfers/revisions, distinct delivery and receiving acceptance, unresolved conflicts |
| v0.5.0 | [Program Data Integrity Engine](program-data-integrity.md) | Normalized dependency intake, explicit source coverage, scoped missing/unverified checks, deterministic offline tests |
| v0.6.0 | [Source adapters and shared data model](source-adapters.md) (experimental) | Offline ADO/Jira adapters and bounded sandbox collector; [controlled RIDGE live pilot](../benchmarks/ridge-live-pilot-v1/README.md) results, reviewed mappings and downstream boundary |
| v0.7.0 | Connector management and cross-system reconciliation | Generic project/source configuration and guided onboarding, scope and field discovery, credential separation, explicit mappings and conflict review; no silent overrides |
| v0.8.0 | Agent access and TPM Orchestrator | Optional MCP interface with scoped evidence, combine skill proposals and integrity results in a synthetic multi-period workflow without overriding trusted state |
| v0.9.0 | Scheduled program assessment (proposed) | Human-authorized polling, freshness, read-only monitoring and escalation proposals |
| v1.0.0 | TPM as a Service prototype | Human-reviewed integrated prototype; scope and pilot criteria to be agreed based on evidence |

These are milestones rather than deadlines. Model acceptance is not proof of actual correctness or productivity gains. No claim of production readiness, employers' endorsement or adoption.

## Proposed operating model

```mermaid
flowchart TD
  S[Authorized sources] --> I[Data integrity gate]
  I --> A[Human TPM / workflow orchestrator]
  A --> E[Executive intelligence]
  A --> R[Risk intelligence]
  A --> D[Dependency intelligence]
  A --> C[Commitment intelligence]
  E --> P[Proposed state changes]
  R --> P
  D --> P
  C --> P
  P --> V[Deterministic validation and conflict checks]
  V -->|Pass| L[Trusted program state]
  V -->|Reject| H[Human review / correction]
  L --> A
  A --> H
```

Future shared state should use stable program, milestone, commitment, dependency and evidence identifiers; append-only dated decisions and explicit correction events; versioned policies; and controlled access to source data. Existing skills remain separately installable. The design does not require a specific agent vendor or a hosted service.

## Public improvement backlog

See the [prioritized contribution backlog](backlog.md) for adapter, skill, governance, orchestration and testing proposals, with proposed versions and review criteria.

## Community feedback backlog

- [#6: Missing or unconfirmed handoffs](https://github.com/techmoran/awesome-tpm-skills/issues/6)
- [#7: Unsupported on-track claims](https://github.com/techmoran/awesome-tpm-skills/issues/7)
- [#8: Dated commitment ownership](https://github.com/techmoran/awesome-tpm-skills/issues/8)

Contributions should use fictional examples or public, authorized material. Do not include employer-confidential data or personal information. New model evaluations should preserve original outputs and report sample size, failure cases, controls if any, and limitations.
