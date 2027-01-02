# v0.4.0 design: Persistent Commitment Intelligence

Review candidate, January 1, 2027. Addresses [issue #8](https://github.com/techmoran/awesome-tpm-skills/issues/8).

## Scope and boundaries

The new standalone `commitment-intelligence` skill is the eleventh skill. It complements, rather than replaces, meeting-to-action (single meeting extraction), supplier-commitment-tracker (quantity and coverage), executive-program-intelligence (executive status) and dependency-mapper (schedule and handoffs). It owns a general-purpose record of an explicitly accepted promise, its dated lifecycle and review signals. Its independent state is not yet globally authoritative: cross-skill identity and conflict resolution belong to v0.5.0.

A human supplies authorized source material, policy and trusted prior. An agent extracts a strict delta proposal. A deterministic Python standard-library assembler verifies declared actors, valid identity, dates and reference structure and replays the entire ledger. An operator independently checks semantic source evidence and retains the accepted prior. No action on an external system is authorized.

## Design choices

- Stable commitment and scope IDs; exact scope duplicate prevention (semantic identity still human-reviewed).
- Separate requests, promises, reported owner/due changes, current approved owner/due, nonbinding forecast, partial acceptance, delivery claims, full receipt and explicit cancellation. Unknown fields remain null.
- Separate approval and acknowledgment actor-specific source IDs for transfers and revised due dates; never silently adopt a reported change.
- Preserve original promise, source date, recording date, history and original/current due outcomes even after approved revisions or cancellation.
- Omission and explicit no update preserve state without substantive freshness. Old-only observations cannot refresh it. Late-discovered facts needing historical amendment, policy changes, scope revisions, terminal reopen and quantity-based receipts are unsupported.
- Strict JSON, exclusive-create output, deterministic replay and exact trusted prior-prefix validation. No claim of authentication, production controls or legal compliance.

See the [wire contract](../skills/commitment-intelligence/references/commitment-record.md) and [skill](../skills/commitment-intelligence/SKILL.md).

## Evaluation plan: fictional NEXUS

[Source notes](nexus-source-notes.md) are the independent input for the three-week evaluation. Keep the [curated proposals](../skills/commitment-intelligence/references/nexus-proposals.json) and expected outcome table out of prompts used for live evaluation.

- W1: explicitly accepted promise, requested action, and a second promise.
- W2: conflicting reported owner/date, forecast, explicit no update, and omission.
- W3: separately evidenced transfer and due revision, partial acceptance, delivery claim, receiving acceptance, continued omissions.
- Score each first attempt for strict parse and acceptance, exact prior prefix, semantic correctness of the three rows and governance signals. Preserve raw prompts and responses and version/settings where known. If a week fails, disclose any independently curated fallback; no uninterrupted-chain claim. Do not repair raw failures silently or repeat until successful.
- Run offline regression suite, including negative mutations and independent control scenarios. These tests do not measure model behavior.

The planned focused evaluation is complete: [frozen results](../benchmarks/nexus-pilot-v1/NEXUS_Pilot_Results.md). The maintainer-approved experimental release retains the partial-acceptance ambiguity as a follow-up. No general model accuracy claim.
