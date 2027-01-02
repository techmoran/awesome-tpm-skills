# Read-only source adapters (v0.6.0 experimental)

## What this version implements

A versioned, local export-to-gate adapter for Azure DevOps (ADO) work item tracking and Jira Cloud issue search. It normalizes a deliberately narrow subset of vendor response shapes, emits coverage receipts and candidate link observations, builds the existing [v1.0 integrity snapshot](program-data-integrity.md), runs the deterministic gate and adds explicit downstream boundaries. This normalization CLI does not use the network, authentication, tracker mutations, MCP or models. A separate [sandbox collector](live-sandbox-pilot.md) implements bounded read-only HTTP retrieval and interactive local credentials; it is tested with mocks and was exercised in the [controlled RIDGE live pilot](../benchmarks/ridge-live-pilot-v1/README.md). Live evidence is limited to two personal fictional sandboxes.

```mermaid
flowchart TD
  A[Authorized ADO export] --> N[Offline adapter]
  J[Authorized Jira export] --> N
  O[Independent inventory and reviewed crosswalk] --> N
  N --> R[Coverage receipts and link observations]
  N --> S[Normalized v1.0 snapshot]
  S --> G[Integrity gate]
  R --> B[Combined gate and downstream boundary]
  G --> B
  B -->|Blocked or review| H[Provisional analysis and human verification]
  B -->|Pass| P[Scoped analysis only; no launch approval]
```

## Version 1.0 bundle contract

Supply one JSON document. See [fictional RIDGE bundle](../tests/source-adapters/bundle.json) for the full shape. The adapter rejects malformed top-level or wrapper fields, duplicate JSON keys, duplicate native IDs, ambiguous link directions, unsupported versions, future timestamps and items outside the declared project. Vendor payloads may contain additional fields: the adapter projects only the supported fields. Do not provide credentials, authorization headers, production secrets, confidential text or unnecessary personal data. Display names used in fixtures are fictional; use authorized minimal identity references for your own exports.

| Field | Meaning |
| --- | --- |
| schema_version | Adapter contract version 1.0 |
| program | Existing integrity program_id, as_of, max_age_days, independent inventory and expectations (the adapter does not discover confirmed expectations) |
| sources | All required source definitions, including unavailable sources: stable source_id, vendor, tenant, project, query_scope, evidence_ref, configured due_field, Jira dependency type IDs (empty for ADO), capture |
| capture | observed_at with explicit timezone, scope_attested boolean, error_codes array, vendor payload; null means unavailable |
| crosswalk | Reviewed native record ID to canonical dependency ID, mapping evidence, optional accountable owner with evidence, acknowledgment with evidence and attested_revision |
| link_reviews | Reviewed native link observations keyed by source, origin ID + revision, direction, target ID and link type; mapped to a known dependency or explicitly marked not_dependency, with review evidence. No automatic canonical mapping or promotion of links to confirmed dependencies. |

The tenant and project are operator declarations. ADO project uses the exact TeamProject string; Jira project uses its immutable numeric ID string. Jira work item IDs use immutable issue IDs rather than mutable keys. Native identifiers are unique within a declared source. A source_id must identify only one tenant/project/query scope; changing scope requires a separately reviewed definition. The adapter does not authenticate the tenant of an export, attest the truth of the scope, or claim that a query found every relevant dependency.

Coverage means the operator attested that the declared query and permissions cover the intended scope, plus the adapter's supported retrieval/shape checks. Collection evidence, query/capture hash and timestamp are retained without passing raw search tokens or work descriptions downstream. The input hash proves only what was evaluated. Keep original exports and reviews in an independently authorized store; hashes do not authenticate the origin.

Use explicit timezone timestamps; the adapter converts to UTC before deriving date-only v0.5 fields. As-of and freshness are UTC dates; timestamps in the future relative to capture are rejected. ADO revision is a positive integer converted to a string for binding. Jira uses the exact source updated timestamp as a conservative observation revision token (not an immutable version number). Attestation must apply to the current observed revision; any revision change removes asserted owner/ack until independently reconfirmed. Assignment in a tracker is emitted as **reported assignee**, never assumed to be accountable ownership or acceptance. A due date is the configured field, not a guess from priority or state. An omitted due or relation field is treated conservatively as incomplete; a null due is a known blank in the supplied payload. Raw vendor descriptions, comments, arbitrary custom values and contact details are not copied into the result. Every received field remains untrusted data.

## Supported input shapes

### Azure DevOps (offline)

- A flat WIQL query result containing queryType=flat and workItems with numeric IDs, plus an explicit query_limited flag. This is a wrapper around exporter evidence, not a native API response.
- Work item list response batches with count and value; the adapter checks ID-manifest membership, duplicates, batch size (200), count and completeness. Missing IDs produce partial coverage; additional IDs or other projects are rejected.
- Each work item has id, rev, fields.System.TeamProject, System.ChangedDate, configured due field, optional System.AssignedTo.displayName, and relations array. Only dependency Forward/Reverse links are recognized. For links under dev.azure.com within the declared organization, retain target numeric ID; other or unparseable targets remain unresolved. Never fetch the relation URL.
- The fixture uses Microsoft.VSTS.Scheduling.DueDate as an **operator-selected** field. Map your actual process-specific due field instead; no promise that this field is present or populated on every work item type.

Public vendor references consulted: [Work item GET and read scope](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/work-items/get-work-item), [Work item list and batch limit](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/work-items/list?view=azure-devops-rest-7.1), [WIQL reference and relation types](https://learn.microsoft.com/en-us/azure/devops/boards/queries/wiql-syntax?view=azure-devops). The documented REST read scope is vso.work; use organization/project permissions and a reviewed least-privilege approach for future collection. No token is supplied, requested or used here.

### Jira Cloud (offline)

- Enhanced JQL search response pages, each wrapped with the request_token actually used (null for the initial page). Response issues array, isLast boolean, optional nextPageToken. The adapter verifies the token sequence and terminal page; mismatches/repeats, missing terminal metadata or contradictory flags cannot result in complete coverage. Page tokens are never echoed in receipts.
- Each issue uses id (not key), fields.project.id, updated, configured due field, optional assignee.displayName, and issuelinks array. Configure dependency link type IDs reviewed for that Jira site; display names and directions are configurable. Retain inwardIssue/outwardIssue and native target ID without interpreting custom labels as graph precedence. Missing target ID or unseen target remains unresolved. No cross-project lookup is performed.
- The fixture uses duedate as the configured date field and type ID 10000 as a fictional site's dependency type; it does not assume other sites use that ID. A Jira payload whose link type configuration is absent is partial.

Public vendor references consulted: [Enhanced issue search and permission filtering](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/), [Issue linking model](https://developer.atlassian.com/cloud/jira/platform/issue-linking-model/), [link type configuration](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-link-types/). Search results are limited by the collector's permissions and may not immediately reflect recent changes. A future read-only OAuth implementation should review the documented read:jira-work or appropriate granular scopes and project/issue permissions; the offline adapter itself does not use credentials; the separate sandbox collector uses locally prompted tokens.

## Coverage, findings and governance

- Missing capture or payload: unavailable. Access denied, timeout, rate-limited, truncated, TLS certificate verification failure or other collection errors are explicit. If valid records remain, coverage is partial rather than discarding them.
- A valid empty fully collected result can be complete only with scope attestation and no collection issues. An unavailable or incomplete source cannot become an empty complete result. A successful request alone does not prove scope or permissions.
- Source receipts include project, declared scope, date, coverage, retrieval counts, evidence reference and capture hash. No arbitrary error body, URLs with credentials, or pagination token propagation. Unretrieved ADO IDs are recorded.
- Link observations and their review receipts are separate from record mappings. Unknown/unseen target, unreviewed candidate link, stale/unmatched link review, unmapped linked item, or mapped native record not retrieved blocks the combined gate. A reviewed link does not prove source truth or delivery; canonical relationships remain operator-reviewed.
- The existing integrity gate distinguishes missing, unverified, suspected and recorded, calculates scoped counts and preserves conflicts. The combined gate cannot clear a blocked underlying gate or unresolved intake finding. It emits a deterministic downstream_boundary: provisional_only for blocked/review outcomes, explicit permitted dependency wording, no authorization for external actions or launch approval. This guards interpretation but does not force a language model to obey it; HARBOR prose failures remain open until a separate downstream evaluation.

A dependency needs **at least one acceptable tracking source**, not duplicate records in every listed source. Compare every observed eligible record, and assess required source completeness separately. This preserves the v0.5 contract without silently changing existing skill behavior.

## Run PROJECT-RIDGE (fictional)

```sh
python3 scripts/source_adapters.py tests/source-adapters/bundle.json
python3 scripts/test_source_adapters.py
```

Exit codes: 0 = combined gate pass; 1 = blocked/review with valid JSON report on stdout; 2 = malformed bundle, no report. [Expected result](../tests/source-adapters/expected-result.json) is exact deterministic regression evidence. RIDGE contains a complete scoped ADO export, a partial Jira export, 4 known confirmed dependencies, 2 recorded, 1 locally validated, 1 suspected. D2 is missing within complete ADO coverage; D3 is unverified because Jira retrieval is partial; D5 preserves both owners and dates; candidate links include unseen targets. Combined gate remains blocked. A second clean fixture constructed by the tests demonstrates one acceptable source is sufficient even if the other complete source has no record.

32 new offline unittest methods pass, including 20 malformed-input mutations; all prior gate and replay regressions are unchanged. These are synthetic conformance tests, not real connector or model validation. The separate sandbox collector has 28 mocked tests, including URL/method restrictions, no redirects/retries, bounded paging, failures, TLS certificate error classification and data minimization. The [controlled live pilot](../benchmarks/ridge-live-pilot-v1/README.md) exercised real scoped credentials, flat ADO retrieval, one Jira search page and dependency links. Large or multi-page live projects, broader permissions and automatic site-specific schema discovery remain unverified. See the [public backlog](backlog.md) and [roadmap](roadmap.md).
