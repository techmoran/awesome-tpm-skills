# Personal RIDGE sandbox pilot (v0.6 experimental)

This guide is for a controlled, **fictional personal** ADO/Jira Cloud sandbox. Never use an employer account, tenant, project, confidential record, production credential, or company network. Do not send passwords or tokens to chat, put them in JSON, pass them in shell arguments or commit them. Do not pay for subscriptions or create extra users for this pilot. The [maintainer-run live pilot](../benchmarks/ridge-live-pilot-v1/README.md) completed with a correctly blocked integrity gate in two controlled personal fictional sandboxes. This is a manual pilot guide, not a generic connector setup wizard.

## Phase 1: Prepare two small personal sandboxes

- Azure DevOps: use an independently owned personal account and organization. Open the [organization management portal](https://aex.dev.azure.com/me?mkt=en-US) and create a private project named RIDGE. [Azure DevOps sign-up guidance](https://learn.microsoft.com/en-us/azure/devops/user-guide/sign-up-invite-teammates?view=azure-devops). Use Basic/Agile as appropriate. In Basic, To Do/Doing/Done are valid states. If Due Date is not exposed on Task, a personal Basic-derived inherited process can add the existing Due Date field without making it mandatory. Use Linked Items > Add link > Existing item > Predecessor/Successor for real directional links; Parent/Child is hierarchy. Confirm which actual date field is supported by your work item type; the offline fixture uses Microsoft.VSTS.Scheduling.DueDate, but it is not guaranteed to exist. Do not force a completeness claim if the chosen field is unsupported.
- Jira Cloud: create a dedicated personal Free site, then create a RIDGE project/space (Kanban is sufficient). [Jira space creation](https://support.atlassian.com/jira-software-cloud/docs/create-a-new-project/), [Free plan](https://www.atlassian.com/software/jira/pricing). Keep the site isolated with only your own account. The Free plan has permission limitations, so do not reuse an existing shared site.

Use this independent fictional inventory. Pick a UTC reporting date and use offsets from it:

| Dependency | Record to create | Needed by | Record due date |
| --- | --- | --- | --- |
| D1 security review | ADO: RIDGE-D1 Security Review, only one acceptable source is needed | +12 days | +10 days |
| D2 capacity commitment | Intentionally no record in ADO | +7 days | None |
| D3 vendor integration | Intentionally no record in Jira | +9 days | None |
| D4 possible legal review | Suspected only; no record | +15 days | None |
| D5 network handoff | ADO and Jira: RIDGE-D5 Network Handoff (same handoff, deliberately conflicting dates) | +12 days | ADO +11; Jira +14 |

Use fictional labels in tracker content. If the only available assignee is your personal sandbox account, leave assignee blank or use your own account, not a fabricated third-party user. The adapter will record the assignee as reported identity, not an approved commitment. Create one dependency link in the ADO sandbox between the two work items if supported; review the link direction and whether the mapping really matches the fictional dependency. No write API is included; seed or intentionally change synthetic records manually in the vendor UI.

### Non-secret metadata needed

ADO: personal organization slug from dev.azure.com URL, exact project name, actual supported date field reference name. Jira: site cloud ID (UUID, not organization ID), numeric project ID, dependency link type ID(s). See [find Jira cloud ID](https://support.atlassian.com/jira/kb/retrieve-my-atlassian-sites-cloud-id/) and [Jira link type configuration](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-link-types/). A signed-in personal Jira site may show project metadata and link types using the read-only browser endpoints under /rest/api/3/project/RIDGE (use the site's actual project key) and /rest/api/3/issueLinkType. Use its configured dependency type rather than assuming the fictional fixture's ID. No need to share any credential to verify metadata.

## Phase 2: Local collector setup

On macOS use Terminal and `python3`, and `mkdir -p .local` instead of the PowerShell directory command. The remaining Python arguments are unchanged. If Python from python.org reports `CERTIFICATE_VERIFY_FAILED`, run its matching version's `Install Certificates.command` in Applications (for Python 3.12, `open "/Applications/Python 3.12/Install Certificates.command"`). See [official Python macOS guidance](https://docs.python.org/3/using/mac.html). If not present, inspect the active Python installation and use its documented trust-store setup. Verify HTTPS before retrying; never disable certificate verification or supply a token to an unverified endpoint. The collector now emits `tls_certificate` without exposing certificate details; use a fresh output path for a retry. Other unclassified failures remain `other`.

Review the branch and download/clone it on your own Windows/Mac machine with Python 3.10+. The sandbox initializer and collector use only the standard library. For Windows PowerShell:

```powershell
git clone --branch feature/read-only-source-adapters-v06 https://github.com/techmoran/awesome-tpm-skills.git
cd awesome-tpm-skills
python scripts/test_collect_source.py
New-Item -ItemType Directory -Force .local
python scripts/init_sandbox.py --ado-org YOUR_PERSONAL_ORG --ado-project RIDGE --ado-due-field YOUR_ACTUAL_FIELD --jira-cloud-id YOUR_CLOUD_UUID --jira-project-id YOUR_PROJECT_ID --jira-link-type-id YOUR_LINK_TYPE_ID --out .local/ridge-plan.json
```

The initializer sets as_of to the current UTC date unless explicitly set; the fixture's dates are relative to that date. Use a fresh as-of for a later reporting period; do not move dates or edit receipts just to clear a finding. The initializer produces independent fictional expectations and no crosswalk or captures. Put only actual non-secret sandbox metadata into these flags; no credentials. The .local directory is ignored by Git; captures should remain local (on Windows, inherit your private local directory ACL). Do not commit or share capture files. No existing file is overwritten.

### Credentials (only when ready to run, once sandbox is verified)

- ADO: prefer short-lived Microsoft Entra credentials in deployed applications; this narrow sandbox pilot supports a short-lived, organization-specific **Work Items (Read)** PAT, never a global or full-access PAT. [Official PAT guidance](https://learn.microsoft.com/en-us/azure/devops/organizations/accounts/use-personal-access-tokens-to-authenticate?view=azure-devops).
- Jira: short-lived, scoped API token for read-only issue search and required read fields, from your personal Atlassian account. Review the [scoped token guidance](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/) and [enhanced search required read permissions](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/). Do not grant write/delete/manage scopes. Token with scopes uses api.atlassian.com/ex/jira/cloudId and is not sent to arbitrary site URLs.

Run in an interactive private terminal. Tokens are prompted without echo and used in memory only. Do not use account passwords instead of API tokens. ADO collects a generated flat project WIQL query and bounded GET work item batches with REST 7.1 and query as-of. Jira uses a fixed cloud gateway and enhanced JQL POST search endpoint with generated numeric project filter. Those two POST methods are read operations, not mutations. No redirects, arbitrary network destinations, ambient proxies, automatic retries, external model, or relationship URL fetching. HTTP requests use a 15-second timeout and 8 MiB per-response cap, at most 500 items / 20 pages or batches by default. ADO queries at most one manifest plus bounded batches; Jira at most bounded pages. No rate-limit retries; failed collections remain explicit and incomplete. ADO relation expansion may return additional work item fields from the vendor; only the minimal projection is retained. No API is called by the initializer or offline adapter.

```powershell
python scripts/collect_source.py .local/ridge-plan.json --source ado-ridge --out .local/ridge-ado.json --confirm-personal-sandbox
python scripts/collect_source.py .local/ridge-ado.json --source jira-ridge --out .local/ridge-both.json --confirm-personal-sandbox
python scripts/source_adapters.py .local/ridge-both.json > .local/ridge-initial-report.json
```

Default captures are not scope-attested even if successful. Inspect the receipts, verify sandbox item inventory and permissions with the vendor UI. An initial gate is expected to be blocked because coverage is unverified, crosswalk not entered and owner/acknowledgment not established. Collector exit 0 means successful transport with explicit scope attestation, **not** a passing integrity gate. Exit 1 means captured but incomplete/unattested, exit 2 means no successful capture. The offline integrity engine exit 1 means a valid blocked/review report.

## Phase 3: Controlled integrity comparison

1. Use the reports and sandbox UI to map D1 and D5 to the actual immutable native IDs and revisions; copy .local/ridge-both.json to a separate ignored local file for reviewed crosswalks/link reviews. Follow the [adapter contract](source-adapters.md); do not create crosswalks for D2 or D3 (missing records), and do not promote D4. Attest owner and acknowledgment only with separate fictional evidence at the observed revision. If the assignee isn't an accountable owner, leave owner and acknowledgment unset. Explicitly review any observed links. The user/operator, not the connector, makes the mapping and scope attestations.
2. When (and only when) project inventory, query scope and permissions are verified against the controlled sandbox, re-collect to **new** local output files with --attest-scope. Retain prior reports. Update mapping attestation if vendor revision changed; don't silently copy prior owner/ack forward. ADO may omit a null date or empty relations field: if not returned, report partial rather than fabricating a null field or a clean export. Any terminal pagination/permission issue remains incomplete independently of the flag.
3. Run the offline adapter again. For fully covered sources, the known untracked D2/D3 should be missing *within that scope*. For an incomplete/unattested Jira query D3 must remain unverified, not proven missing. D1 need not be duplicated in Jira; D5 should expose differing dates and any other actual conflicts. The link observations are candidates pending review, not confirmed independent expectations.
4. Run a bounded incomplete Jira variant (e.g. --max-pages 1 with more than one result page, or intentionally omit scope attestation). The gate cannot infer that an unreturned record is absent. Do not revoke account permissions just to simulate 401/403; those paths are covered by mocks.
5. Compare the returned counts and findings against the independently maintained fictional expectations. Do not paste raw responses, private names/emails, tenant identifiers or tokens into public GitHub. Share only reviewed, sanitized findings and synthetic evidence; document date, vendor versions, methods, permission limitations, and any mismatches from the mock contract.
6. Revoke or expire temporary sandbox API tokens once the test is complete. No persistent authorization or remote action is needed.

## Release decision criteria

Successful authorized retrieval in each personal sandbox, explicit coverage and missing/unverified behavior, native IDs and evidence references intact, conflict correctly reported, no external writes, no confidential data. Any API behavior mismatch is documented and fixed with offline regression, not hidden or retried indefinitely. A failed/blocked pilot is a reported limitation, never a claim of verified live compatibility. Maintainer reviews the evidence and separately approves the release.
