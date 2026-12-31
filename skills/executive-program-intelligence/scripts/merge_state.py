#!/usr/bin/env python3
"""Assemble an agent proposal with trusted prior evidence and commitment windows.

The proposal is a v1.1 status record except evidence may be a delta and
commitment_history may omit unchanged windows. No model judgment is rewritten.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from validate_handoff import read_json
from validate_handoff_v12 import validate

class Rejected(ValueError):
    pass

def keyed(rows, key, name):
    if not isinstance(rows, list):
        raise Rejected(f"{name}: expected array")
    result = {}
    for row in rows:
        k = key(row)
        if k in result:
            raise Rejected(f"{name}: duplicate identifier {k}")
        result[k] = row
    return result

def window(row):
    return row["window_start"], row["window_end"]

def counts(row):
    return {k: row[k] for k in ("due", "met", "missed", "unknown")}

def merge(proposal, previous=None):
    # Inputs are never mutated; prior must be from an independently validated chain.
    result = deepcopy(proposal)
    new = keyed(result["evidence"], lambda e: e["id"], "proposal evidence")
    history = keyed(result.get("commitment_history", []), window, "proposal history")
    if previous is None:
        if history:
            raise Rejected("initial record cannot claim unlinked commitment history")
        result["commitment_history"] = []
    else:
        prior = deepcopy(previous)
        old = keyed(prior["evidence"], lambda e: e["id"], "prior evidence")
        for eid, e in new.items():
            if eid in old and e != old[eid]:
                raise Rejected(f"{eid}: immutable historical evidence conflict")
        result["evidence"] = list(old.values()) + [e for eid,e in new.items() if eid not in old]
        ledger = keyed(prior["commitment_history"], window, "prior history")
        c = prior["commitments"]
        if window(c) in ledger:
            raise Rejected("prior current commitment window already in history")
        ledger[window(c)] = dict(window_start=c["window_start"], window_end=c["window_end"],
                                 reported=counts(c), corrected=counts(c), evidence_ids=c["evidence_ids"],
                                 corrections=[])
        for w,h in history.items():
            if w not in ledger:
                raise Rejected(f"{w}: unlinked historical commitment window")
            base = ledger[w]
            if h["reported"] != base["reported"] or h["corrections"][:len(base["corrections"])] != base["corrections"]:
                raise Rejected(f"{w}: immutable reported counts or correction history conflict")
            # The agent supplies any correction with evidence; final gate checks math and dates.
            # Prior ledger references are retained, without changing declared correction events.
            h["evidence_ids"] = list(dict.fromkeys(base["evidence_ids"] + h["evidence_ids"]))
            ledger[w] = h
        result["commitment_history"] = list(ledger.values())
    errors = validate(result, previous)
    if errors:
        raise Rejected("; ".join(errors))
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("proposal")
    p.add_argument("--previous")
    p.add_argument("--out", required=True, help="new output file; existing files are never overwritten")
    args = p.parse_args()
    try:
        previous = read_json(args.previous) if args.previous else None
        result = merge(read_json(args.proposal), previous)
        # Exclusive creation: don't overwrite inputs or a previous accepted record.
        with Path(args.out).open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"REJECTED — do not hand off: {exc}", file=sys.stderr)
        return 1
    print("PASS — assembled and validated; no authority to act granted")
    return 0

if __name__ == "__main__":
    sys.exit(main())
