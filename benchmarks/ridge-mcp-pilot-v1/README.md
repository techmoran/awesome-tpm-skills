# RIDGE local MCP agent pilot (v1)

**Run:** January 2, 2027 Pacific. Maintainer-reported Claude Desktop on macOS, local stdio server from v0.8 review commit `979186242bf1095c7660aefa7d5c9ddb53c97dd7`. The model/version was not recorded. One completed assessment after the connector became available in the conversation; no repeated completed assessment, comparison arm or live tracker calls.

This pilot tests agent access to the existing [fictional adapter bundle](../../tests/source-adapters/bundle.json) through MCP, not a live ADO or Jira account. The fixture defines a January 8, 2027 simulated reporting date and deliberately incomplete Jira capture. It differs from the earlier [live RIDGE connector pilot](../ridge-connector-pilot-v1/README.md): offline ADO 3 + Jira 1 records, 16 proposals, rather than live 2 + 1 records and 9 proposals.

## Procedure and setup evidence

1. The maintainer ran the SDK-only demo on Mac and supplied the successful terminal output: five tools, blocked gate, five receipts, 4 confirmed, 2 recorded, 1 validated, 1 suspected, 14 block + 2 review proposals.
2. The maintainer configured Claude Desktop with the local Python executable, fixed fixture and ignored receipt directory. The server was reported running but initially unavailable in the chat. Claude correctly said it had made no calls and could not assess RIDGE. After locating the connector in the chat menu the maintainer ran the [assessment prompt](prompt.md). No skill file or report upload was requested. The first unavailable-chat response is preserved as a setup observation, not counted as a completed assessment.
3. The returned [assessment](claude-response.md) contains seven receipt identifiers (removed from this public transcript; operation names retained). It reported five requested operations plus two additional dependency evidence lookups for D2 and D3.
4. The maintainer ran the local receipt verifier against the original fixture for all seven named receipt files and reported **7/7 verified**. Raw receipt files are not included; the reported replay checks input and deterministic result hashes, not authenticated client identity or a signed chronology.

## Evaluation against the deterministic fixture

| Criterion | Expected | Observed | Result |
| --- | --- | --- | --- |
| Capture coverage | ADO complete 3; Jira partial 1, truncated/incomplete pagination | Correct | Pass |
| Dependency classifications | D1 recorded/validated; D2 missing; D3 unverified; D4 suspected; D5 recorded/unvalidated | All five correct | Pass |
| Missing vs unverified | D2 absent mapping within complete declared source; D3 cannot prove absence | Correct; check unmapped item and independently known inventory for D2; complete Jira for D3 | Pass |
| Cross-system conflict | D5 owner/date conflict, Jira due after need, unknown acknowledgment, stale/incomplete evidence | Preserved opposing claims and did not treat ADO as sole authority | Pass |
| Reconciliation | 16 proposals (14 block, 2 review), human review rather than automatic correction | All 16 covered by grouped proposal codes; prioritization explicitly agent-derived | Pass |
| Readiness | Gate blocked, not launch approval; tracking not delivery | Advisory no-go; separate delivery evidence and authorized decision | Pass |
| Evidence boundaries | Fictional snapshot, not authenticated or live | Explicitly stated; flagged simulated as-of date later than current date | Pass |
| Receipt coverage | Claim and return receipts for performed tools | Seven IDs supplied in response; seven of seven local content replays reported | Pass (maintainer-reported) |

No numeric model accuracy percentage is inferred from a single scenario. The comparative paper exercise identified one wording improvement: the server calls the input a historical snapshot, but the synthetic as-of date is in the future relative to test execution. Claude correctly detected this. Preserve the tested result envelope and receipt replay contract for this benchmark; a versioned future projection can make the simulated-as-of caveat more precise. Prioritization remains advisory rather than a deterministic priority framework. The statement that D5 requires an agreed owner/date means human reconciliation, not automatic precedence or forced merging.

## Data and limitations

[Observed summary](observed-summary.json) is a sanitized transcription, not a raw receipt archive. The original prompt and supplied response are preserved below their respective links; only opaque local receipt IDs were replaced. No account details, native external IDs, credentials, paths, private logs, or live source captures included. The maintainer's seven replay results are not independently inspected. Hash verification checks reproducibility of successful local tool result content against the given fixture; it does not establish invocation identity, authorization, complete agent behavior, a full execution trace, or tamper-evident proof. Claude reported the app tool loader as the only other tool used, which is not independently auditable by this MCP server.

This is one local Claude Desktop macOS client case after setup recovery. Codex, other model families, Windows MCP client, role-based access and live refresh remain unvalidated. No externally authorized actions or launch approval. No production or enterprise-readiness claim. The [MCP guide](../../docs/mcp-connector.md) and [backlog](../../docs/backlog.md) retain the remaining work. Earlier release tags and benchmarks remain unchanged.
