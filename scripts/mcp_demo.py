#!/usr/bin/env python3
"""No-account MCP protocol demonstration using only the repository's fictional fixture."""
import argparse
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def demo(audit_dir):
    root = Path(__file__).resolve().parents[1]
    bundle = root / "tests/source-adapters/bundle.json"
    params = StdioServerParameters(command=sys.executable, args=[str(root / "scripts/tpm_mcp.py"),
        "--bundle", str(bundle), "--audit-dir", str(audit_dir.resolve()), "--confirm-personal-sandbox"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            names = sorted(t.name for t in (await session.list_tools()).tools)
            replies = {}
            for name, args in [("list_sources", {}), ("get_program_assessment", {}),
                               ("list_source_records", {"source_id":"ado-ridge"}),
                               ("get_dependency_evidence", {"dependency_id":"D5"}),
                               ("list_reconciliation_proposals", {})]:
                r = await session.call_tool(name, args)
                if r.isError or not r.structuredContent or r.structuredContent["status"] != "ok":
                    raise RuntimeError("MCP demo tool refused")
                replies[name] = r.structuredContent
            assessment = replies["get_program_assessment"]
            print(json.dumps({"tools": names, "combined_gate": assessment["combined_gate"],
                              "metrics": assessment["data"]["metrics"],
                              "dependencies": assessment["data"]["dependencies"],
                              "receipt_ids": {n: r["receipt_id"] for n,r in replies.items()},
                              "external_actions_authorized": False}, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audit-dir", type=Path, required=True)
    args = p.parse_args()
    try:
        asyncio.run(asyncio.wait_for(demo(args.audit_dir), timeout=30))
    except Exception:
        p.exit(2, "MCP demo failed; verify optional SDK and existing private receipt directory.\n")


if __name__ == "__main__":
    raise SystemExit(main())
