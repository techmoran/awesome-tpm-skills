# Local agent connectivity (v0.8 review candidate, slice 1)

This is a local Model Context Protocol (MCP) stdio server. It exposes derived evidence from one reviewed, operator-selected fictional adapter bundle, not a tracker account, arbitrary filesystem, live connector or remote service. The [v0.7 connector workflow](connector-configuration.md) still handles authorized personal sandbox discovery, collection and human mapping review outside the agent session. A new bundle requires an explicit operator selection and server restart.

## Try it without an account

Use a trusted Python 3.10+ environment. The optional dependency uses the tested Python MCP SDK 1.29.0 pin (transitive dependencies are not locked). Keep the old v0.7 environment separate. On macOS or Linux:

```sh
mkdir -p .local/mcp-audit
python3 -m venv .local/mcp-venv
.local/mcp-venv/bin/python -m pip install -r requirements-mcp.txt
.local/mcp-venv/bin/python scripts/test_tpm_mcp.py
.local/mcp-venv/bin/python scripts/mcp_demo.py --audit-dir .local/mcp-audit
```

On Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force .local/mcp-audit
python -m venv .local/mcp-venv
.\.local\mcp-venv\Scripts\python.exe -m pip install -r requirements-mcp.txt
.\.local\mcp-venv\Scripts\python.exe scripts/test_tpm_mcp.py
.\.local\mcp-venv\Scripts\python.exe scripts/mcp_demo.py --audit-dir .local/mcp-audit
```

The demo starts the real SDK stdio server and calls all five tools over MCP with the repository's fictional fixture. No AI model, external tracker or account is called. Expect a blocked gate; D1 recorded/validated, D2 missing, D3 unverified (partial Jira export), D4 suspected, D5 recorded/unvalidated. The demo has 16 proposals (14 block, 2 review) because its deliberately partial fixture includes intake findings and ordinary unmapped observations. This is not the 9-proposal live RIDGE result. Inspect the returned receipt IDs; repeating the demo creates separate local receipts.

## Tool contract

| Tool | Input | Output |
| --- | --- | --- |
| `list_sources` | None | Declared source IDs, vendor, captured count, coverage, attestation, observation timestamp, capture digest and collection findings; not current connection health |
| `get_program_assessment` | None | Combined gate, metrics, dependency classifications and needed-by dates |
| `list_source_records` | `source_id`, optional `page` | Minimized records with opaque record/evidence aliases, canonical mapping, due date, revision and link count |
| `get_dependency_evidence` | `dependency_id` | Eligible and outside-expected-source comparisons, observed dates, owner-evidence presence, acknowledgment, revision and opaque evidence aliases |
| `list_reconciliation_proposals` | Optional `page` | Evidence-linked proposed human reviews, not decisions, approvals or mutations |

A page holds up to 25 items; pagination is explicit. Logical program, source and dependency IDs must be short identifier strings, not narratives or secret values. Each result includes the same immutable input hash, reporting date, gate, boundaries and receipt identifier. `status: refused` and an MCP error indicate invalid selectors or request limits; clients must not treat that as successful evidence. Unknown tool names have no handler. The server never updates the immutable snapshot or infers an unknown dependency from an assignee. Source coverage and historical freshness are assessed only relative to the supplied reporting date, not the current date.

The interface deliberately omits tenant and project identifiers, raw payloads, original evidence strings, native record IDs, assignee names and accountable owner names. Instead it exposes snapshot-local deterministic aliases (E and R identifiers). These aliases are not stable across changed snapshots and do not prove provenance. Owners are represented by evidence presence; conflicting claims are identified by the existing reconciliation codes, not silently merged. The local operator may refer to the full underlying bundle and run the existing offline adapter/reconciliation CLI to examine actual references and identities. Logical IDs, dates, findings and hashes can still be sensitive if the supplied input is not fictional; only use reviewed synthetic personal sandbox data.

## Register a local MCP client

The implementation is stdio-only, with no listening port or remote client access. The operator sets the executable, bundle and audit directory in trusted client configuration. Do not paste actual tokens or use an arbitrary model-provided path. Choose a reviewed fictional bundle (start with the public fixture), create a private ignored audit directory, and verify all paths locally. No credential store is accessed by the MCP server.

### Claude Desktop example

Follow the [official local MCP client setup](https://modelcontextprotocol.io/docs/develop/connect-local-servers). Merge only this `mcpServers` entry into your existing configuration, replacing placeholder absolute paths with your local paths. On Windows use escaped backslashes or valid absolute forward-slash paths, and the virtual environment's `Scripts/python.exe`. Do not replace unrelated configured servers.

```json
{
  "mcpServers": {
    "awesome-tpm-skills": {
      "command": "/ABSOLUTE/REPO/.local/mcp-venv/bin/python",
      "args": [
        "/ABSOLUTE/REPO/scripts/tpm_mcp.py",
        "--bundle", "/ABSOLUTE/REPO/tests/source-adapters/bundle.json",
        "--audit-dir", "/ABSOLUTE/REPO/.local/mcp-audit",
        "--confirm-personal-sandbox"
      ]
    }
  }
}
```

### Codex example

For a local Codex client with stdio MCP support, add the following entry to its MCP configuration (see [official Codex MCP documentation](https://developers.openai.com/codex/mcp)). Adjust the absolute paths and keep existing approval controls enabled. Restart/reconnect the client.

```toml
[mcp_servers.awesome-tpm-skills]
command = "/ABSOLUTE/REPO/.local/mcp-venv/bin/python"
args = ["/ABSOLUTE/REPO/scripts/tpm_mcp.py", "--bundle", "/ABSOLUTE/REPO/tests/source-adapters/bundle.json", "--audit-dir", "/ABSOLUTE/REPO/.local/mcp-audit", "--confirm-personal-sandbox"]
```

These are configuration examples based on the documented local stdio transport. One [Claude Desktop macOS pilot](../benchmarks/ridge-mcp-pilot-v1/README.md) completed a synthetic assessment with seven reported verified receipt content replays; Codex, Gemini, Windows MCP client and hosted ChatGPT compatibility remain unvalidated. The initial chat did not expose the connector even though it was reported running; after enabling it in the chat connectors menu, the maintainer completed the assessment. A hosted client may not be able to start a process on your computer. Start with the SDK demo and then verify your actual client on your machine.

Suggested first client task: “Use only the awesome-tpm-skills MCP tools. List the declared sources, read the program assessment, compare D5 evidence, and list all reconciliation proposals. Cite the receipt IDs, distinguish missing from unverified, and do not claim launch approval or perform other operations.” The tool boundaries do not control the model's prose or other installed tools; human review remains necessary.

## Local receipts and verification

Every admitted supported call writes an exclusive JSON file in the operator-selected directory before supplying evidence. A receipt records the session, sequence, UTC invocation timestamp, operation, successful validated selectors, input and result hashes, status and decision boundaries. Invalid selectors are not echoed into receipts. Unsupported protocol calls, unknown tools, schema/protocol failures before admission, exhausted budget, and failed receipt writes may have no durable receipt. The server fails closed if its receipt cannot be written. Up to 200 admitted calls per process; no automatic retry, eviction or deletion. Files use exclusive creation and mode 0600 on POSIX; use a private directory with appropriate Windows ACLs. No raw result body, secret or account identity is intentionally logged in the receipt.

The tool annotations disclose local side effects: `readOnlyHint=false` because a receipt is written, `destructiveHint=false`, `idempotentHint=false` because each call creates a receipt, `openWorldHint=false` because no external system is contacted. This does **not** authorize tracker writes. MCP annotations are informational, not security controls.

To verify a successful receipt, substitute the exact filename from the demo output:

```sh
python scripts/verify_mcp_receipt.py --bundle tests/source-adapters/bundle.json --receipt .local/mcp-audit/RECEIPT_ID.json
```

The verifier recomputes the deterministic projection against the supplied original bundle and checks the input and result hashes. The hash covers the result envelope before its receipt ID and result hash are added. Refused calls deliberately omit untrusted selectors and cannot be replayed. This is content consistency, not authentication, a signed audit trail, proof of actual agent use, or tamper-evident storage. The OS account can modify receipts and inputs; no OS sandbox or cryptographic identity is provided.

## Scope and next steps

One process reads one startup-selected bundle (8 MiB limit); at most 20 sources, 200 expectations, 1,000 observations, 3,000 proposals and 256 KiB of serialized result payload per successful call. Restart with a new independently reviewed snapshot to refresh. No agent tool accepts filesystem locations, network destinations, credentials, arbitrary JQL/WIQL, new mappings or approval commands. No live refresh, scheduled retrieval, remote auth, shared per-user tenancy, native identity or write-back capability in this slice. Retain the [v0.7 workflow](connector-configuration.md) for explicit personal sandbox collection. Use trusted clients and settings; do not grant broad shell/file access just to run this MCP server. Treat the as-of date as a simulated reporting date where applicable; the tested v1 envelope uses the phrase historical snapshot even for future-dated fictional fixtures. A versioned clarification must preserve replay of prior results.
