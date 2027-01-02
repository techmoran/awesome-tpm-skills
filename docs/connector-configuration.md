# Connector configuration and onboarding (v0.7 review candidate)

v0.6 verified a narrow two-source personal sandbox pilot. This first v0.7 slice removes the hard-coded RIDGE inventory from onboarding: configure an arbitrary personal fictional project and combine it with separately maintained expectations. It is a local CLI, not an enterprise connector, hosted wizard, OAuth service or MCP server.

## What is implemented

- Versioned credential-free JSON configuration; one or more ADO or Jira sources, each with a unique stable source ID and project target. Reuse a source ID only for the same target and scope. This slice supports the existing flat project query, not custom JQL/WIQL or arbitrary network locations.
- Interactive configuration wizard; validate configuration and reject duplicate targets, unknown fields, unsupported vendors and modes, malformed identifiers and missing Jira link types.
- Inspect locally saved vendor field catalogs for date-typed candidate fields and Jira link type IDs, then check configured selections for membership. Do not automatically choose a field because of its name, assume its applicability to all item types, or interpret a link as a canonical dependency. Catalog contents and provenance remain operator-reviewed.
- Compose an uncollected adapter bundle using a separately provided independent program inventory; no crosswalk or link review is invented. No network requests or credentials are used by the setup CLI.
- Minimized local coverage status (source ID, counts, coverage and findings). Reuse the bounded v0.6 read-only collector for the actual personal sandbox connection; its interactive credential handling and scope checks are unchanged.

## Quick start (offline, no accounts or tokens)

From the repository root (this branch requires Python 3.10+):

```sh
mkdir -p .local
python3 scripts/configure_sources.py validate --config tests/connector-config/config.json
python3 scripts/configure_sources.py build --config tests/connector-config/config.json --program tests/connector-config/program.json --out .local/orbit-offline.json
python3 scripts/configure_sources.py status --bundle .local/orbit-offline.json
```

The ORBIT data is fictional and its date is fixed for reproducibility. Expected status: both sources unavailable (`CAPTURE_MISSING`); combined gate blocked. No API call occurred. Do not try to connect using the fixture identifiers. Use a new output filename if repeating.

### 1. Configure your own independent personal sandbox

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

### 2. Review date and link mappings

If you have authorized browser access to personal sandbox metadata, save the applicable JSON response locally rather than sharing or committing it. Reference docs: [ADO work item fields](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/fields/list?view=azure-devops-rest-7.1), [ADO work item type fields](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/work-item-types-field/list?view=azure-devops-rest-7.1), [Jira fields](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-fields/), [Jira link types](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-link-types/). The catalog importer accepts the ADO field-list wrapper `value` with `referenceName`, `type`, `name`, Jira field array with `id`, `name`, `schema.type`, and Jira link-list wrapper `issueLinkTypes`. These exports are not fetched by the wizard.

Inspect the included examples without any account:

```sh
python3 scripts/configure_sources.py inspect-metadata --vendor ado --fields tests/connector-config/ado-fields.json
python3 scripts/configure_sources.py inspect-metadata --vendor jira --fields tests/connector-config/jira-fields.json --links tests/connector-config/jira-links.json
python3 scripts/configure_sources.py check-mapping --config tests/connector-config/config.json --source engineering --fields tests/connector-config/ado-fields.json
python3 scripts/configure_sources.py check-mapping --config tests/connector-config/config.json --source vendor-delivery --fields tests/connector-config/jira-fields.json --links tests/connector-config/jira-links.json
```

The output includes candidate IDs and labels, not raw metadata. A successful membership check says only that the selected ID occurs in the local catalog. Confirm the relevant work item type exposes the date field, the field means an actual promised date (not a modified date), and the link type has the intended semantics. Verify site, project, work item type, permissions and scope separately. Catalogs may be stale, incomplete or from another project. The UI or browser export step is still manual.

### 3. Maintain independent expectations and build a new reporting snapshot

Use the [program example](../tests/connector-config/program.json) as a template for your own fictional inventory. Set `as_of` to the UTC reporting date before running collection. Include at least one independently known/suspected dependency, a needed-by date where known, source IDs from your config, and an evidence reference. The collector cannot discover a dependency nobody recorded without an independent authorized evidence source.

```sh
python3 scripts/configure_sources.py validate --config .local/connectors.json
python3 scripts/configure_sources.py build --config .local/connectors.json --program .local/program.json --out .local/plan.json
```

### 4. Connect using the existing read-only collector

Only for isolated personal fictional projects, follow the [v0.6 sandbox credential and setup guidance](live-sandbox-pilot.md). In a private terminal (substitute your configured source IDs):

```sh
python3 scripts/collect_source.py .local/plan.json --source engineering --out .local/captured-ado.json --confirm-personal-sandbox
python3 scripts/collect_source.py .local/captured-ado.json --source vendor-delivery --out .local/captured-both.json --confirm-personal-sandbox
python3 scripts/configure_sources.py status --bundle .local/captured-both.json
```

Use Python's actual command on your OS (`python3` on macOS or `python` on Windows). The collector separately prompts for locally supplied tokens. Use short-lived read-only credentials, never a company tenant or a full-access token; no secret values in config, argument lists, or source control. It does not retain tokens. Exit 1 can mean a valid captured result with unattested scope. Status reports the gate and coverage; its own exit 0 simply means a summary was generated, not gate pass. This slice does not attest source completeness after successful HTTP calls. Review the actual inventory and permissions, collect with `--attest-scope` only when justified, record reviewed mappings and link evidence following the [adapter contract](source-adapters.md), and retain previous captures locally. Revoke temporary credentials after testing.

## Next development scope

- Guided authenticated metadata discovery (live), connection diagnostics beyond the current coverage status, secure credential-provider integration and project picker; design/review before use beyond isolated sandbox.
- Cross-system reconciliation workflow with explicit reviewed mapping, revision and conflict management. Keep the independent inventory and acceptable-source semantics.
- Optional agent-facing interface (MCP or equivalent), scheduled assessments and policy checks. Keep the standalone local workflow and file imports. No external writes or implicit launch approval.

This slice has offline tests and mocked custom-field retrieval, not renewed live or enterprise validation. Previous RIDGE pilot evidence is unchanged.
