#!/usr/bin/env python3
"""Offline verification of a successful MCP tool receipt against the original bundle."""
import argparse
import json
import re
from pathlib import Path

from configure_sources import read_json
from program_data_integrity import need, obj
from source_adapters import digest, utc_timestamp
from tpm_mcp import Snapshot, TOOL_NAMES, Refusal


def verify(bundle, receipt):
    snapshot = Snapshot(bundle)
    obj(receipt, {"schema_version", "receipt_id", "session_id", "sequence", "observed_at", "tool",
                  "selectors", "status", "error_code", "input_sha256", "result_sha256", "combined_gate",
                  "external_actions_authorized", "launch_approval_authorized"}, "receipt")
    need(receipt["schema_version"] == "1.0" and receipt["status"] == "ok" and receipt["error_code"] is None,
         "only successful v1 receipts can be replayed")
    need(all(isinstance(receipt[k], str) and re.fullmatch(r"[a-f0-9]{32}", receipt[k])
             for k in ("receipt_id", "session_id")), "invalid receipt identity")
    need(type(receipt["sequence"]) is int and receipt["sequence"] > 0, "invalid sequence")
    utc_timestamp(receipt["observed_at"], "receipt timestamp")
    need(receipt["tool"] in TOOL_NAMES and isinstance(receipt["selectors"], dict), "invalid tool selectors")
    need(receipt["input_sha256"] == snapshot.input_sha256 and receipt["combined_gate"] == snapshot.gate,
         "input or gate mismatch")
    need(receipt["external_actions_authorized"] is False and receipt["launch_approval_authorized"] is False,
         "receipt boundary mismatch")
    result = {**snapshot.context(), "status": "ok", "data": snapshot.dispatch(receipt["tool"], receipt["selectors"])}
    need(digest(result) == receipt["result_sha256"], "result hash mismatch")
    return {"receipt_id": receipt["receipt_id"], "verified_replay": True,
            "input_sha256": snapshot.input_sha256, "result_sha256": digest(result),
            "authenticity_verified": False, "external_actions_authorized": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--receipt", type=Path, required=True)
    args = p.parse_args()
    try:
        print(json.dumps(verify(read_json(args.bundle), read_json(args.receipt)), indent=2))
    except (ValueError, TypeError, KeyError, OSError, Refusal):
        p.exit(2, "Receipt replay refused: check original bundle, receipt status and hashes.\n")


if __name__ == "__main__":
    main()
