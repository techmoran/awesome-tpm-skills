# RIDGE controlled live source pilot (v1)

**Run:** January 1, 2027 Pacific (January 2 UTC), maintainer-reported local terminal results. This is one controlled integration pilot, not a model benchmark or a reliability estimate. The independent fictional RIDGE inventory was prepared before collecting data. One independently owned personal Azure DevOps project (Basic-derived process) and one personal Jira Cloud project were seeded manually with fictional work items. MacBook Pro, Python 3.12.1, Git 2.56.0; ADO REST 7.1 (flat WIQL and work item list), Jira Cloud REST v3 enhanced JQL search. No employer data, raw captures, credentials, email addresses, actual site identifiers or native IDs are included in this public summary.

The maintainer ran the v0.6 candidate at commit `66fa93b02526c52e2c413ff0c977ac0cc9431736`. Local tests before live collection: 26/26 mocked collector methods passed. The supplied terminal counts and final report findings are transcribed below; raw artifacts remain on the maintainer's machine and have not been independently inspected.

## Observed stages

| Stage | Observation |
| --- | --- |
| Initial ADO collection | No payload, generic `other`. A separate HTTPS check reported certificate verification failure. Python's trusted certificate setup was corrected; HTTPS verification remained enabled. Retry returned no transport errors. |
| Initial ADO and Jira captures | 2 ADO and 1 Jira records; all three populated due dates extracted. Both partial, not scope-attested. ADO also omitted relations on unlinked records. All four confirmed dependencies were unverified before mapping; D4 suspected. |
| Controlled link variant | Maintainer added a fictional predecessor link (security review before network handoff) and confirmed the controlled project inventory. ADO and Jira re-collected with operator scope attestation; both complete with no collection findings. The local review script checked the two reciprocal directional link observations and exact three-record inventory before creating mappings. |
| Final local review | D1 mapped to ADO; D5 to ADO and Jira. The fictional D1 owner's acceptance was independently supplied by the operator and bound to the observed revision. D5 owner and acceptance left unverified, rather than inferred from assignee. |

## Expected versus actual

| Dependency | Expected | Actual | Matched |
| --- | --- | --- | --- |
| D1 Security review | Recorded, validated | Recorded, validated | Yes |
| D2 Capacity commitment | Missing within complete ADO scope | Missing | Yes |
| D3 Vendor integration | Missing within complete Jira scope | Missing | Yes |
| D4 Possible legal review | Suspected | Suspected | Yes |
| D5 Network handoff | Recorded, not validated; conflicting dates | Recorded, not validated; date conflict | Yes |

4 confirmed, 2 recorded, 1 validated, 1 suspected; 5/5 predefined classification checks matched. ADO D1 due Jan 11, ADO D5 Jan 12, Jira D5 Jan 15 (fictional dates). The gate correctly remained **blocked**, not launch-ready.

Observed final findings (8 blocking, 1 review):

| Finding | Dependency | Source |
| --- | --- | --- |
| TRACKING_MISSING | D2 | Scope |
| TRACKING_MISSING | D3 | Scope |
| SUSPECTED_DEPENDENCY_VERIFY | D4 | Scope |
| DATE_CONFLICT | D5 | Cross-source |
| OWNER_MISSING | D5 | ADO |
| ACK_NOT_ACCEPTED | D5 | ADO |
| OWNER_MISSING | D5 | Jira |
| DUE_AFTER_NEEDED_BY | D5 | Jira |
| ACK_NOT_ACCEPTED | D5 | Jira |

## Limitations and follow-up

Only two controlled sandboxes, three retrieved records, one ADO directional relationship and a single Jira result page. Live pagination, real organizational permissions, inaccessible work items, production workflows, source authenticity, automatic discovery and downstream language-model behavior are not independently established. Source completeness is scoped and operator-attested, not inferred from HTTP success. No external writes by the collector; the operator manually seeded and linked fictional items. There was no new LLM evaluation. No claim of general reliability, production readiness or launch approval.

The original SSL failure motivated a narrowly scoped offline-tested `tls_certificate` diagnostic in the release candidate; no additional live rerun was conducted after that change. Other unclassified errors remain generic. The [setup guide](../../docs/live-sandbox-pilot.md) documents certificate remediation and the [public backlog](../../docs/backlog.md) retains connector onboarding, reconciliation and orchestration work. Revoke temporary tokens after testing; retain private captures locally. Reproduce with your own fictional sandbox rather than the maintainer's identifiers.
