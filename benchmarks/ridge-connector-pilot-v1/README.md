# RIDGE v0.7 controlled connector pilot (v1)

**Run:** January 1, 2027 Pacific. Maintainer-reported terminal evidence from the v0.7 review branch, implementation commit `86a2e5a2f50b743c3a262a83446c4a141a1a97d4`. One macOS integration run in the same isolated personal fictional ADO and Jira sandboxes as the [v0.6 RIDGE pilot](../ridge-live-pilot-v1/README.md). No new model evaluation, control arm, independent repetition or production validation.

This pilot checks the path from connector setup to a local reconciliation proposal report. It intentionally retains the independent fictional scope, deadlines and reviewed mappings from the earlier pilot, updates only the reporting date, and does not change external work items. Previous owner and acknowledgment attestations remain bound to the observed revision; assignees are not substituted for accountable owners.

## Observed stages

| Stage | Observed result |
| --- | --- |
| Local regression | 16/16 credential tests and 14/14 reconciliation tests passed on the maintainer's Mac; these tests use fake credentials/backends and offline fixtures. |
| Native backend | macOS Keychain backend reported ready; operator reported credential enrollment success. |
| Authenticated discovery | ADO and Jira commands both returned candidate receipts using the explicit credential-store flag, with no repeated token entry visible in the supplied output. Scope remained unverified by discovery. |
| Guided configuration | ADO due-date field appeared in the catalog; maintainer reported completion of the wizard. Lowercase confirmation was rejected; retry used uppercase YES. |
| Live collection | ADO 2 records, Jira 1 record; both complete, explicitly operator-attested, no collection findings. |
| Review and reconciliation | Initially the reviewed local snapshot was absent, so the CLI refused to create a report. The maintainer reran the local mapping review and then produced a blocked reconciliation report with 9 proposals. No further collection or model run was necessary. |

## Expected versus observed

| Dependency | Expected | Observed | Match |
| --- | --- | --- | --- |
| D1 Security review | Recorded, validated | Recorded, validated | Yes |
| D2 Capacity commitment | Missing in complete ADO scope | Missing, not validated | Yes |
| D3 Vendor integration | Missing in complete Jira scope | Missing, not validated | Yes |
| D4 Possible legal review | Suspected | Suspected, not validated | Yes |
| D5 Network handoff | Recorded, not validated; date conflict | Recorded, not validated; date conflict | Yes |

5/5 predefined classifications matched. Of four confirmed dependencies, two were recorded and one validated; one additional dependency remained suspected. The combined gate correctly stayed **blocked**. These states describe tracking, not delivery or launch readiness.

All nine proposals matched the previous pilot's final finding-code multiset (8 blocking, 1 review). Duplicate codes are retained: two ownership gaps and two unaccepted acknowledgment findings for the two D5 records. The operator shared a minimized summary without record identities or source IDs on individual proposals; the current transcribed summary does not attribute those individual findings to a specific source.

| Level | Dependency | Code | Count |
| --- | --- | --- | ---: |
| block | D2 | TRACKING_MISSING | 1 |
| block | D3 | TRACKING_MISSING | 1 |
| block | D5 | DATE_CONFLICT | 1 |
| block | D5 | ACK_NOT_ACCEPTED | 2 |
| block | D5 | OWNER_MISSING | 2 |
| block | D5 | DUE_AFTER_NEEDED_BY | 1 |
| review | D4 | SUSPECTED_DEPENDENCY_VERIFY | 1 |

The report flags external actions and launch approval as false. Proposals are requests for human review, not approved resolutions or actual updates. The script does not authorize tracker writes.

## Evidence boundary and follow-up

[Observed summary](observed-summary.json) is a machine-readable transcription of the maintainer-provided terminal results, not an authenticated raw API receipt or independently executed replay. Private captures, project/tenant identifiers, credentials, contact details, native IDs and raw model transcripts are intentionally not included. No original input hashes were supplied in the conversation; do not treat this summary as a source-authentication proof. Earlier benchmark files remain unchanged.

The live native credential claim is limited to macOS; Windows implementation remains offline/fake-store tested, and Linux uses interactive prompt mode. No general permission-coverage, pagination, enterprise, automated matching or LLM reliability claim. Source scope is operator-attested rather than inferred from HTTP. Credential removal and vendor revocation are operator cleanup steps, not independently confirmed in this evidence.

The pilot also identifies onboarding improvements: more specific error messages, friendlier explicit confirmations, and a guided local crosswalk/review-and-save workflow that prevents missing intermediate snapshots. These remain [backlog items](../../docs/backlog.md). No issue was solved by relaxing TLS, scope, identity or approval checks.
