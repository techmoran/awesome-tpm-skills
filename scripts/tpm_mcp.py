#!/usr/bin/env python3
"""Local stdio MCP interface over one explicitly selected fictional dependency snapshot."""
import argparse
import asyncio
import copy
import json
import re
import sys
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from collect_source import write_new
from configure_sources import read_json, validate_output
from program_data_integrity import need
from reconcile_sources import reconcile
from source_adapters import digest, normalize

PAGE_SIZE = 25
MAX_CALLS = 200
MAX_SOURCES = 20
MAX_DEPENDENCIES = 200
MAX_OBSERVATIONS = 1000
MAX_PROPOSALS = 3000
MAX_RESPONSE_BYTES = 256 * 1024
ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
BOUNDARY = {
    "mode": "personal-fictional-snapshot-only",
    "source_refresh_authorized": False,
    "external_actions_authorized": False,
    "launch_approval_authorized": False,
    "evidence_authentication_verified": False,
    "tracking_is_not_delivery": True,
}
TOOL_NAMES = ("list_sources", "get_program_assessment", "list_source_records",
              "get_dependency_evidence", "list_reconciliation_proposals")


class Refusal(Exception):
    """Fixed error code only; never include arbitrary caller input or source text."""


def _safe_id(value):
    need(isinstance(value, str) and ID_PATTERN.fullmatch(value),
         "use short logical IDs without spaces or narrative text")
    return value


def _json_bytes(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def _utc_now():
    return datetime.now(timezone.utc).isoformat()


def _page(rows, page):
    if type(page) is not int or page < 1 or page > max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE):
        raise Refusal("INVALID_PAGE")
    start = (page - 1) * PAGE_SIZE
    return {"page": page, "page_size": PAGE_SIZE, "total": len(rows),
            "next_page": page + 1 if start + PAGE_SIZE < len(rows) else None,
            "items": rows[start:start + PAGE_SIZE]}


class Snapshot:
    """Validate and freeze one bundle. Return explicitly allowlisted projections only."""
    def __init__(self, bundle):
        need(len(bundle["sources"]) <= MAX_SOURCES, "too many sources")
        need(len(bundle["program"]["expectations"]) <= MAX_DEPENDENCIES, "too many expectations")
        owned = copy.deepcopy(bundle)
        raw = normalize(owned)
        result = reconcile(owned)
        need(len(raw["observations"]) <= MAX_OBSERVATIONS, "too many observations")
        need(len(result["proposals"]) <= MAX_PROPOSALS, "too many proposals")
        self.input_sha256 = result["input_sha256"]
        self.integrity_input_sha256 = result["integrity_input_sha256"]
        self.program_id = _safe_id(result["program_id"])
        self.as_of = result["as_of"]
        self.gate = result["combined_gate"]
        self.sources = {}
        for r in raw["source_receipts"]:
            sid = _safe_id(r["source_id"])
            self.sources[sid] = {
                "source_id": sid, "vendor": r["vendor"], "coverage": r["coverage"],
                "scope_attested": r["scope_attested"], "observed_at": r["observed_at"],
                "retrieved_count": r["retrieved_count"],
                "collection_findings": r["collection_findings"],
                "capture_sha256": r["capture_sha256"],
            }
        # References are opaque within the snapshot; raw evidence strings and native IDs
        # never enter MCP responses. Operators resolve them by rerunning locally.
        self._refs = {}
        self._record_refs = {}
        # Sequential aliases are deterministic for sorted evidence/record identities,
        # scoped to this immutable snapshot, and not hashes of low-entropy names.
        all_refs = set()
        for o in raw["observations"]:
            all_refs.update(x for x in (o["evidence_ref"], o["mapping_evidence_ref"],
                                        o["owner_evidence_ref"], o["ack_evidence_ref"]) if x)
        for p in result["proposals"]:
            all_refs.update(p["evidence_refs"])
        for d in result["dependencies"]:
            all_refs.add(d["expectation_evidence_ref"])
            for s in d["source_comparison"]:
                for c in s["claims"]:
                    all_refs.update(x for x in (c["evidence_ref"], c["mapping_evidence_ref"],
                                                c["owner_evidence_ref"], c["ack_evidence_ref"]) if x)
        self._refs = {v: f"E{i:05d}" for i, v in enumerate(sorted(all_refs), 1)}
        keys = sorted((o["source_id"], o["native_id"]) for o in raw["observations"])
        self._record_refs = {k: f"R{i:05d}" for i, k in enumerate(keys, 1)}
        self.records = {sid: [] for sid in self.sources}
        for o in raw["observations"]:
            sid, rid = o["source_id"], o["native_id"]
            eid = o["mapped_dependency_id"]
            self.records[sid].append({
                "record_ref": self._record_refs[(sid, rid)], "source_id": sid,
                "dependency_id": None if eid is None else _safe_id(eid),
                "due_on": o["due_on"], "updated_at": o["updated_at"],
                "revision": o["revision"],
                "mapping_reviewed": o["mapping_evidence_ref"] is not None,
                "evidence_ref": self._alias(o["evidence_ref"]),
                "link_count": len(o["links"]),
            })
        self.dependencies = {}
        for d in result["dependencies"]:
            eid = _safe_id(d["dependency_id"])
            comparisons = []
            for s in d["source_comparison"]:
                sid = s["source_id"]
                claims = []
                for c in s["claims"]:
                    claims.append({
                        "record_ref": self._record_refs[(sid, c["native_id"])],
                        "revision": c["revision"], "due_on": c["due_on"],
                        "owner_evidenced": c["owner"] is not None,
                        "acknowledgment": c["acknowledgment"],
                        "updated_on": c["updated_on"],
                        "evidence_ref": self._alias(c["evidence_ref"]),
                        "mapping_evidence_ref": self._alias(c["mapping_evidence_ref"]),
                        "owner_evidence_ref": self._alias(c["owner_evidence_ref"]),
                        "ack_evidence_ref": self._alias(c["ack_evidence_ref"]),
                        "attestation_matches_revision": c["attestation_revision"] == c["revision"],
                    })
                comparisons.append({
                    "source_id": sid, "expected_source": s["expected_source"],
                    "coverage": s["coverage"], "fresh_complete": s["fresh_complete"],
                    "status": s["status"], "claims": claims,
                })
            self.dependencies[eid] = {
                "dependency_id": eid, "certainty": d["certainty"], "critical": d["critical"],
                "needed_by": d["needed_by"], "tracking_status": d["tracking_status"],
                "validated": d["validated"],
                "expectation_evidence_ref": self._alias(d["expectation_evidence_ref"]),
                "source_comparison": comparisons,
            }
        self.proposals = []
        for p in result["proposals"]:
            sid, rid, eid = p["source_id"], p["native_id"], p["dependency_id"]
            self.proposals.append({
                "proposal_id": p["proposal_id"], "code": p["code"], "level": p["level"],
                "dependency_id": None if eid is None else _safe_id(eid),
                "source_id": sid, "record_ref": self._record_refs.get((sid, rid)),
                "evidence_refs": [self._alias(x) for x in p["evidence_refs"]],
                "recommended_review": p["recommended_review"], "status": "proposed",
                "external_action_authorized": False,
            })
        self.summary = {
            "known_confirmed": raw["integrity_report"]["known_confirmed"],
            "known_recorded": raw["integrity_report"]["known_recorded"],
            "known_validated": raw["integrity_report"]["known_validated"],
            "suspected": raw["integrity_report"]["suspected"],
            "blocking_proposals": sum(p["level"] == "block" for p in self.proposals),
            "review_proposals": sum(p["level"] == "review" for p in self.proposals),
        }

    def _alias(self, value):
        return None if value is None else self._refs[value]

    def context(self):
        return {"schema_version": "1.0", "program_id": self.program_id, "as_of": self.as_of,
                "input_sha256": self.input_sha256, "integrity_input_sha256": self.integrity_input_sha256,
                "combined_gate": self.gate, **BOUNDARY,
                "scope_note": "Historical snapshot at declared as_of; not live status. Aliases are local to this input. "
                              "Missing means no eligible mapped record within declared complete fresh scopes. "
                              "One acceptable source suffices; validated tracking is not verified delivery."}

    def dispatch(self, name, args):
        if name == "list_sources" and not args:
            return {"sources": list(self.sources.values())}
        if name == "get_program_assessment" and not args:
            return {"metrics": self.summary,
                    "dependencies": [{k: d[k] for k in ("dependency_id", "certainty", "critical",
                                       "needed_by", "tracking_status", "validated")}
                                     for d in self.dependencies.values()]}
        if name == "list_source_records" and set(args) == {"source_id", "page"}:
            sid = args["source_id"]
            if not isinstance(sid, str) or sid not in self.records:
                raise Refusal("UNKNOWN_SOURCE")
            return {"source_id": sid, "records": _page(self.records[sid], args["page"])}
        if name == "get_dependency_evidence" and set(args) == {"dependency_id"}:
            eid = args["dependency_id"]
            if not isinstance(eid, str) or eid not in self.dependencies:
                raise Refusal("UNKNOWN_DEPENDENCY")
            return {"dependency": self.dependencies[eid]}
        if name == "list_reconciliation_proposals" and set(args) == {"page"}:
            return {"proposals": _page(self.proposals, args["page"])}
        raise Refusal("UNKNOWN_TOOL_OR_ARGUMENTS")


class ReceiptStore:
    """One exclusive local receipt per admitted invocation; no result content or raw arguments."""
    def __init__(self, directory):
        self.directory = Path(directory).resolve(strict=True)
        need(self.directory.is_dir(), "receipt directory required")
        # Reuse checkout-output protection before accepting any calls.
        validate_output(self.directory / (uuid.uuid4().hex + ".json"))

    def write(self, receipt):
        directory = self.directory.resolve(strict=True)
        need(directory == self.directory, "receipt directory changed")
        path = validate_output(directory / (receipt["receipt_id"] + ".json"))
        write_new(path, receipt)


class Interface:
    def __init__(self, snapshot, receipts):
        self.snapshot = snapshot
        self.receipts = receipts
        self.lock = threading.Lock()
        self.session_id = uuid.uuid4().hex
        self.calls = 0

    def invoke(self, name, /, **args):
        with self.lock:
            if self.calls >= MAX_CALLS:
                # This hard limit is outside the admitted receipt budget.
                raise Refusal("SESSION_CALL_LIMIT")
            self.calls += 1
            sequence = self.calls
            try:
                data = copy.deepcopy(self.snapshot.dispatch(name, args))
                result = {**self.snapshot.context(), "status": "ok", "data": data}
                if len(_json_bytes(result)) > MAX_RESPONSE_BYTES:
                    raise Refusal("RESPONSE_LIMIT")
            except Refusal as exc:
                result = {**self.snapshot.context(), "status": "refused", "error_code": str(exc)}
            except (ValueError, TypeError, KeyError, OverflowError):
                result = {**self.snapshot.context(), "status": "refused", "error_code": "INTERNAL_ERROR"}
            # Do not log arbitrary invalid arguments. Only approved selector values
            # or integer pages from successful calls appear in local receipts.
            selectors = dict(args) if result["status"] == "ok" else {}
            receipt = {"schema_version": "1.0", "receipt_id": uuid.uuid4().hex,
                       "session_id": self.session_id, "sequence": sequence,
                       "observed_at": _utc_now(), "tool": name if name in TOOL_NAMES else "unknown",
                       "selectors": selectors, "status": result["status"],
                       "error_code": result.get("error_code"), "input_sha256": self.snapshot.input_sha256,
                       "result_sha256": digest(result),
                       "combined_gate": self.snapshot.gate,
                       "external_actions_authorized": False, "launch_approval_authorized": False}
            try:
                self.receipts.write(receipt)
            except (OSError, ValueError, TypeError):
                raise Refusal("AUDIT_WRITE_FAILED") from None
            # Do not return evidence if a receipt could not be written locally.
            return {**result, "receipt_id": receipt["receipt_id"], "result_sha256": receipt["result_sha256"]}


def server(interface):
    from mcp.server import Server
    from mcp.types import CallToolResult, TextContent, Tool, ToolAnnotations
    mcp = Server("awesome-tpm-skills", version="0.8.0-dev", instructions=(
        "Only a startup-selected personal fictional dependency snapshot is available. "
        "No live refresh, credentials or external mutations. Results are as-of the snapshot, "
        "not verified delivery. Every admitted tool call writes a local audit receipt."))
    # Local receipts are persistent side effects; external trackers remain read-only.
    hints = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)
    id_schema = {"type": "string", "pattern": ID_PATTERN.pattern}
    page_schema = {"type": "integer", "minimum": 1, "default": 1}
    def schema(props, required=()):
        return {"type": "object", "properties": props, "required": list(required),
                "additionalProperties": False}

    tools = [
        Tool(name="list_sources", description="List declared logical sources and captured coverage, not connection health.",
             inputSchema=schema({}), annotations=hints),
        Tool(name="get_program_assessment", description="Read the frozen integrity gate and dependency classifications.",
             inputSchema=schema({}), annotations=hints),
        Tool(name="list_source_records", description="Read a page of minimized captured records for a declared logical source.",
             inputSchema=schema({"source_id": id_schema, "page": page_schema}, ("source_id",)), annotations=hints),
        Tool(name="get_dependency_evidence", description="Compare observed evidence for one known canonical dependency.",
             inputSchema=schema({"dependency_id": id_schema}, ("dependency_id",)), annotations=hints),
        Tool(name="list_reconciliation_proposals", description="Read a page of proposed human reviews; never apply or approve.",
             inputSchema=schema({"page": page_schema}), annotations=hints),
    ]

    @mcp.list_tools()
    async def list_tools():
        return tools

    # Our exact dispatch allowlist validates names, selectors and argument sets
    # instead of allowing SDK error messages to echo arbitrary agent input.
    @mcp.call_tool(validate_input=False)
    async def call_tool(name, arguments):
        if name not in TOOL_NAMES:
            return CallToolResult(content=[TextContent(type="text", text="UNKNOWN_TOOL")], isError=True)
        args = dict(arguments)
        if name in ("list_source_records", "list_reconciliation_proposals"):
            args.setdefault("page", 1)
        try:
            result = interface.invoke(name, **args)
        except Refusal as exc:
            return CallToolResult(content=[TextContent(type="text", text=str(exc))], isError=True)
        return CallToolResult(content=[TextContent(type="text", text=_json_bytes(result).decode("utf-8"))],
                              structuredContent=result, isError=result["status"] != "ok")
    return mcp


async def run_stdio(mcp):
    from mcp.server.stdio import stdio_server
    async with stdio_server() as (read, write):
        await mcp.run(read, write, mcp.create_initialization_options())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", type=Path, required=True, help="reviewed fictional adapter bundle, selected by operator")
    p.add_argument("--audit-dir", type=Path, required=True, help="existing private local receipt directory")
    p.add_argument("--confirm-personal-sandbox", action="store_true")
    args = p.parse_args()
    try:
        need(args.confirm_personal_sandbox, "explicit personal fictional sandbox confirmation required")
        snapshot = Snapshot(read_json(args.bundle))
        interface = Interface(snapshot, ReceiptStore(args.audit_dir))
        mcp = server(interface)
    except (ValueError, TypeError, KeyError, OSError, ImportError, OverflowError):
        p.exit(2, "MCP startup refused: check fictional bundle, optional SDK, limits and private audit directory.\n")
    # stdout belongs exclusively to the MCP protocol. No network listener.
    asyncio.run(run_stdio(mcp))


if __name__ == "__main__":
    main()
