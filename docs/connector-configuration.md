# Connector configuration and onboarding (v0.7 experimental pre-release)

v0.6 verified a narrow two-source personal sandbox pilot. This v0.7 experimental release removes the hard-coded RIDGE inventory from onboarding and adds targeted read-only metadata discovery: configure an arbitrary personal fictional project and combine it with separately maintained expectations. It is a local CLI, not an enterprise connector, hosted wizard, OAuth service or MCP server.

## What is implemented

- Versioned credential-free JSON configuration; one or more ADO or Jira sources, each with a unique stable source ID and project target. Reuse a source ID only for the same target and scope. This slice supports the existing flat project query, not custom JQL/WIQL or arbitrary network locations.
- Interactive configuration wizard: manual mode or one successful local discovery receipt per source; validate configuration and reject duplicate targets, unknown fields, unsupported vendors and modes, malformed identifiers and missing Jira link types.
- Targeted metadata discovery with locally prompted read-only tokens, strictly fixed vendor GET paths, a local minimized receipt, explicit operator field/link selection and no inferred data coverage.
- Inspect locally saved vendor field catalogs for date-typed candidate fields and Jira link type IDs, then check configured selections for membership. Do not automatically choose a field because of its name, assume its applicability to all item types, or interpret a link as a canonical dependency. Catalog contents and provenance remain operator-reviewed.
- Compose an uncollected adapter bundle using a separately provided independent program inventory; no crosswalk or link review is invented. No network requests or credentials are used by the configuration CLI; the separate discovery helper makes bounded read-only requests only after explicit personal-sandbox confirmation.
- Minimized local coverage status (source ID, counts, coverage and findings). Reuse the bounded v0.6 read-only collector for the actual personal sandbox connection; scope checks are unchanged. Prompt mode remains the default; opt into native OS credential reuse separately.
- Read-only reconciliation report recomputes the existing adapter gate from the original bundle, compares explicit mappings and offers evidence-linked review proposals; no source precedence, mutation, automatic mapping or approval.

## Quick start (offline, no accounts or tokens)

From the repository root (this branch requires Python 3.10+):

```sh
mkdir -p .local
python3 scripts/configure_sources.py validate --config tests/connector-config/config.json
python3 scripts/configure_sources.py build --config tests/connector-config/config.json --program tests/connector-config/program.json --out .local/orbit-offline.json
python3 scripts/configure_sources.py status --bundle .local/orbit-offline.json
```

The ORBIT data is fictional and its date is fixed for reproducibility. Expected status: both sources unavailable (`CAPTURE_MISSING`); combined gate blocked. No API call occurred. Do not try to connect using the fixture identifiers. Use a new output filename if repeating.

### 1. Discover fields from your own personal sandbox (optional)

Obtain short-lived personal-sandbox read-only credentials using the [v0.6 credential guide](live-sandbox-pilot.md). ADO uses an organization-scoped Work Items (Read) PAT. Jira metadata requests require read permissions for project details, field catalogs and issue link types. Atlassian documents the classic read scope `read:jira-work` for all three; use it only on the isolated personal site if available. For granular scoped tokens review the exact [project lookup](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-projects/#api-rest-api-3-project-projectidorkey-get), [field catalog](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-fields/#api-rest-api-3-field-get), and [link type catalog](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-link-types/#api-rest-api-3-issuelinktype-get) read scopes. They can differ from issue-search scopes; if the required read scopes cannot be granted in your isolated sandbox, use the existing manual catalog import instead. Do not grant write or admin permissions. Do not pass tokens in arguments or configuration.

Substitute your actual personal sandbox identifiers; create `.local` first. ADO optionally restricts the candidate date fields to those returned for a specified work item type (intersection with the project field catalog). This is a metadata filter only; collection still covers visible work items across the declared project. Jira accepts a project key or numeric ID and resolves it to an immutable numeric project ID.

```sh
python3 scripts/discover_source.py --vendor ado --tenant PERSONAL_ORG --project PERSONAL_PROJECT --work-item-type Task --out .local/ado-discovery.json --confirm-personal-sandbox
python3 scripts/discover_source.py --vendor jira --tenant PERSONAL_CLOUD_UUID --project PERSONAL_PROJECT_KEY --out .local/jira-discovery.json --confirm-personal-sandbox
```

These commands prompt locally by default; append `--credential-store` only after optional native enrollment below. No automatic project-list enumeration or arbitrary site URLs are supported. The Jira Cloud ID remains an input (see the cloud ID steps in the pilot guide). Jira field/link catalogs are site-visible, not proof a specific project or issue type supports the field. ADO project field catalog and optional item-type membership are explicitly distinguished. Neither proves deadline semantics or access to all relevant records. The output contains a target, resolved project ID/name, UTC observation time, candidate IDs/labels and explicit errors; no tokens, account details, raw project metadata or raw API response bodies. Private receipts stay inside ignored `.local`.

Discovery makes at most 2 ADO GET requests or 3 Jira GET requests using fixed vendor hosts, 15-second per-request timeout and 8 MiB per-response cap; no redirects, proxies from the environment, pagination, automatic retries or writes. If HTTP, TLS, permission, project mismatch, response-shape or truncation errors occur, a failed receipt has no selectable candidates. Inspect status, resolve the cause, and use a new filename. Never disable TLS verification. A successful receipt is not an authenticated scope attestation and cannot prove permissions or source truth after being saved.

Now select reviewed mappings interactively:

```sh
python3 scripts/configure_sources.py init --discovery .local/ado-discovery.json --discovery .local/jira-discovery.json --out .local/connectors.json
```

The wizard displays candidate IDs/labels and requires an explicit target and semantic mapping review. It does not guess a commitment date or dependency type. Only IDs present in each supplied successful receipt can be selected. Receipt provenance still requires operator review (local JSON is not signed). Configuration has the same exact credential-free shape as manual mode.

### 2. Manual configuration fallback

```sh
python3 scripts/configure_sources.py init --out .local/connectors.json
```

The wizard asks you to confirm that each source is a personal fictional sandbox. The prompts collect vendor, logical source ID, organization/cloud ID, project name or numeric ID, reviewed date field, and Jira dependency link type IDs. Some values can be obtained from the vendor UI or saved metadata as below. It never requests a token or password.

Alternatively, copy and edit the [ORBIT example](../tests/connector-config/config.json) to a new ignored local file. The configuration contains exactly these keys:
 
```json
{
  "schema_version": "1.0",
  "mode": "personal-sandbox-read-only",
  "sources": [
    {
      "source_id": "engineering",
      "vendor": "ado",
      "tenant": "fictional-orbit-lab",
      "project": "ORBIT-DELIVERY",
      "due_field": "Custom.CommitmentDue",
      "jira_dependency_type_ids": []
    }
  ]
}
```

ADO accepts the organization slug and project name, not a URL. Jira requires the site Cloud ID (UUID) and the immutable numeric project ID, not its mutable key. Jira uses site-configured dependency link IDs; ADO uses supported Predecessor/Successor relations rather than Parent/Child. The config file must not contain credentials, raw evidence or confidential information. User-provided identifiers still require access controls: store private config and captures in ignored `.local`. New outputs are exclusive and never overwrite earlier records. The CLI rejects unknown keys, but cannot prevent someone from manually typing a secret into a legitimate text field.

### 3. Review date and link mappings from local catalogs (manual fallback)

If you have authorized browser access to personal sandbox metadata, save the applicable JSON response locally rather than sharing or committing it. Reference docs: [ADO work item fields](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/fields/list?view=azure-devops-rest-7.1), [ADO work item type fields](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/work-item-types-field/list?view=azure-devops-rest-7.1), [Jira fields](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-fields/), [Jira link types](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-link-types/). The catalog importer accepts the ADO field-list wrapper `value` with `referenceName`, `type`, `name`, Jira field array with `id`, `name`, `schema.type`, and Jira link-list wrapper `issueLinkTypes`. The manual mode imports these exports without contacting the source; use the discovery helper above to retrieve candidates directly.

Inspect the included examples without any account:

```sh
python3 scripts/configure_sources.py inspect-metadata --vendor ado --fields tests/connector-config/ado-fields.json
python3 scripts/configure_sources.py inspect-metadata --vendor jira --fields tests/connector-config/jira-fields.json --links tests/connector-config/jira-links.json
python3 scripts/configure_sources.py check-mapping --config tests/connector-config/config.json --source engineering --fields tests/connector-config/ado-fields.json
python3 scripts/configure_sources.py check-mapping --config tests/connector-config/config.json --source vendor-delivery --fields tests/connector-config/jira-fields.json --links tests/connector-config/jira-links.json
```

The output includes candidate IDs and labels, not raw metadata. A successful membership check says only that the selected ID occurs in the local catalog. Confirm the relevant work item type exposes the date field, the field means an actual promised date (not a modified date), and the link type has the intended semantics. Verify site, project, work item type, permissions and scope separately. Catalogs may be stale, incomplete or from another project. In manual mode the browser export step is still manual.

### 4. Maintain independent expectations and build a new reporting snapshot

Use the [program example](../tests/connector-config/program.json) as a template for your own fictional inventory. Set `as_of` to the UTC reporting date before running collection. Include at least one independently known/suspected dependency, a needed-by date where known, source IDs from your config, and an evidence reference. The collector cannot discover a dependency nobody recorded without an independent authorized evidence source.

```sh
python3 scripts/configure_sources.py validate --config .local/connectors.json
python3 scripts/configure_sources.py build --config .local/connectors.json --program .local/program.json --out .local/plan.json
```

### 5. Connect using the existing read-only collector

Only for isolated personal fictional projects, follow the [v0.6 sandbox credential and setup guidance](live-sandbox-pilot.md). In a private terminal (substitute your configured source IDs):

```sh
python3 scripts/collect_source.py .local/plan.json --source engineering --out .local/captured-ado.json --confirm-personal-sandbox
python3 scripts/collect_source.py .local/captured-ado.json --source vendor-delivery --out .local/captured-both.json --confirm-personal-sandbox
python3 scripts/configure_sources.py status --bundle .local/captured-both.json
```

Use Python's actual command on your OS (`python3` on macOS or `python` on Windows). The collector separately prompts for locally supplied tokens by default. Use short-lived read-only credentials, never a company tenant or a full-access token; no secret values in config, argument lists, or source control. In prompt mode it does not retain tokens. Optional native credential reuse is documented below. Exit 1 can mean a valid captured result with unattested scope. Status reports the gate and coverage; its own exit 0 simply means a summary was generated, not gate pass. This slice does not attest source completeness after successful HTTP calls. Review the actual inventory and permissions, collect with `--attest-scope` only when justified, record reviewed mappings and link evidence following the [adapter contract](source-adapters.md), and retain previous captures locally. Revoke temporary credentials after testing.

## Optional credential reuse (macOS and Windows)

Prompt mode remains fully supported and requires no additional packages. To reduce repeated token entry, install the optional dependency in a trusted local Python environment (prefer a virtual environment). It uses the [Python keyring library](https://github.com/jaraco/keyring) with only the explicitly instantiated macOS Keychain or Windows Credential Manager backend. Linux and headless environments continue to use interactive prompt mode; no file-based or plaintext fallback. The [controlled RIDGE v0.7 pilot](../benchmarks/ridge-connector-pilot-v1/README.md) reports live macOS Keychain reuse for both vendors; Windows native-store behavior remains unverified on-device.

```sh
python3 -m venv .local/venv
source .local/venv/bin/activate
python3 -m pip install -r requirements-credentials.txt
```

On Windows activate the virtual environment using the usual shell-specific command, or run its Python executable directly. Obtain short-lived read-only tokens for isolated personal fictional sandboxes. Choose a UTC expiry date between tomorrow and 30 days from today, no later than actual provider token expiry. Replace the placeholders before running these commands.

```sh
python3 scripts/credential_store.py save --vendor ado --tenant PERSONAL_ORG --expires-on YYYY-MM-DD --confirm-personal-sandbox
python3 scripts/credential_store.py save --vendor jira --tenant PERSONAL_CLOUD_UUID --expires-on YYYY-MM-DD --confirm-personal-sandbox
```

The utility prompts for the credential with echo suppression and the Jira account email when needed; it stores the credential only in the selected native store. ADO uses a single entry per organization slug; Jira uses one per Cloud ID. Entries are deliberately tenant-bound, not project-bound, so Jira key discovery and subsequent collection by resolved project ID can reuse the same entry. One credential per vendor/tenant is supported; replacing it requires `--replace`. Every network command must still explicitly confirm the personal sandbox and name a project. The credential's actual vendor permissions and expiry are not inferred or verified by enrollment. Local expiry is an additional guard, not a revocation mechanism.

Append `--credential-store` to the discovery or collection commands in steps 1 and 5. No token is requested again while the entry is valid and accessible, although the OS may prompt for keychain access. A missing, expired, invalid or inaccessible entry refuses the run before contacting a vendor; no automatic prompt or weaker storage fallback. Omit the flag to use the original prompt mode. Tokens and Jira account identity are not included in connector config, discovery receipts, captures or reconciliation reports. Do not log or share either credential type. The OS store does not isolate credentials from all processes under your account; review OS keychain access and sync/backup settings, use a trusted Python environment, and do not use company systems. Windows uses local-machine persistence. This is not OAuth, a central secrets manager, unattended authentication, or a guarantee of project-level token permissions.

Remove temporary entries at the end of the pilot; revoke the tokens separately at the vendors, even if the local entries were already deleted.

```sh
python3 scripts/credential_store.py remove --vendor ado --tenant PERSONAL_ORG --confirm-personal-sandbox
python3 scripts/credential_store.py remove --vendor jira --tenant PERSONAL_CLOUD_UUID --confirm-personal-sandbox
```

## 6. Generate reconciliation proposals

```sh
python3 scripts/reconcile_sources.py .local/captured-both.json --out .local/reconciliation.json
```

For a no-account demonstration use the fictional fixture:

```sh
python3 scripts/reconcile_sources.py tests/source-adapters/bundle.json --out .local/reconciliation-demo.json
```

The script recomputes the adapter and integrity gate from the original local bundle; it does not trust an agent-written summary or edit the bundle. Exit 0 means the underlying combined gate passes; exit 1 means the report was saved but the underlying gate is review/blocked; exit 2 means invalid input/output. Input is limited to 8 MiB. Reports remain private local JSON, written exclusively to a new file. They include the input hashes, capture digests, coverage, canonical dependency IDs and native record IDs/revisions, evidence references, compared owners/dates/acknowledgments, and deterministic review proposals. Treat these as private even though raw vendor payloads and reported assignees are omitted.

The fictional RIDGE fixture produces a blocked gate, missing D2, unverified D3, suspected D4, and conflicting dates on D5. D1 remains recorded/validated. An unverified source cannot establish missing tracking. A complete fresh source with no mapping means **no mapped record in that scope**, not necessarily no work item. One acceptable source suffices under the existing gate policy; this feature does not invent a requirement to duplicate records in every tracker. Unexpected mappings, unresolved links, stale attestations and unmapped items remain visible. Unmapped ordinary items are review candidates only, not automatic dependency findings or new blockers. Conflicting records are not merged or ranked by system.

Each proposal is marked proposed, not approved or applied. Review the cited evidence with the responsible person, record a dated mapping or owner/acknowledgment attestation bound to the observed revision (see [adapter contract](source-adapters.md)), preserve the prior bundle, and rerun against a new local snapshot. For any actual tracker correction, a separately authorized tracker operator must act outside this workflow. No approved action ledger, tracker update mechanism, automated matching, or launch authorization is implemented. The report's hashes identify input content; they do not prove authenticity.

## Next development scope

- Targeted discovery now has mocked HTTP and receipt-to-wizard checks. Optional native credential reuse has fake-store tests and one reported macOS pilot; Windows live validation remains open. Broader project selection, OAuth or centralized credential-provider integration, vendor-specific permission compatibility and connection diagnostics beyond current metadata/coverage summaries remain open. Review and test within isolated sandbox before considering any broader use.
- Improve the onboarding confirmation prompts and diagnostic messages, and guide the local review-and-save crosswalk step so that a missing snapshot is clearly identified. Preserve explicit human review.
- Cross-system reconciliation now generates evidence-linked proposals. A dated resolution/approval ledger, reviewed correction workflow and UI remain planned; keep the independent inventory and acceptable-source semantics.
- Optional agent-facing interface (MCP or equivalent), scheduled assessments and policy checks. Keep the standalone local workflow and file imports. No external writes or implicit launch approval.

This release has offline tests, mocked custom-field collection and metadata retrieval, fake credential-store tests and deterministic reconciliation tests (including refusal paths), and one reported controlled macOS/live ADO and Jira sandbox pilot. No Windows native-store, enterprise or new model validation. Previous RIDGE pilot evidence is unchanged.
