#!/usr/bin/env python3
"""Strict v1.2 workflow gate for the unchanged v1.1 record format."""
import argparse
import sys
from validate_handoff import read_json, validate as validate_v11

def validate(record, previous=None):
    errors = validate_v11(record, previous)
    if errors:
        return errors
    if previous is None:
        return []
    evidence = {e["id"]: e for e in record["evidence"]}
    cutoff = previous["period"]["as_of"]
    def fresh(ids):
        return any(evidence[eid]["observed_on"] and
                   evidence[eid]["observed_on"] > cutoff for eid in ids if eid in evidence)
    for e in previous["evidence"]:
        if evidence[e["id"]] != e:
            errors.append(f"{e['id']}: immutable historical evidence changed")
    def window(c):
        return (c["window_start"], c["window_end"])
    expected = {window(h) for h in previous["commitment_history"]} | {window(previous["commitments"])}
    if {window(h) for h in record["commitment_history"]} != expected:
        errors.append("unlinked historical commitment window")
    old_history = {window(h): h for h in previous["commitment_history"]}
    old_history[window(previous["commitments"])] = {
        "evidence_ids": previous["commitments"]["evidence_ids"], "corrections": []}
    for h in record["commitment_history"]:
        base = old_history.get(window(h))
        if base is None:
            continue
        if not set(base["evidence_ids"]) <= set(h["evidence_ids"]):
            errors.append("historical commitment evidence references lost")
        for c in h["corrections"][len(base["corrections"]):]:
            if c["recorded_on"] <= cutoff or not fresh(c["evidence_ids"]):
                errors.append(f"{c['id']}: new historical correction lacks fresh dated evidence")
    old = {r["id"]: r for r in previous["risks"]}
    for r in record["risks"]:
        p = old.get(r["id"])
        if p is None:
            continue
        label = r["id"]
        if p["kind"] == "issue" and r["kind"] != "issue":
            errors.append(f"{label}: confirmed issue cannot revert to another kind; retain issue and create linked new risk if needed")
        if r["kind"] != p["kind"] and not fresh(r["evidence_ids"]):
            errors.append(f"{label}: risk kind transition lacks fresh evidence")
        if p["lifecycle"] == "resolved" and r["kind"] != p["kind"]:
            errors.append(f"{label}: resolved item kind changed")
    return errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record")
    parser.add_argument("--previous")
    args = parser.parse_args()
    try:
        errors = validate(read_json(args.record), read_json(args.previous) if args.previous else None)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors = [str(exc)]
    if errors:
        print("REJECTED — do not hand off")
        for error in errors:
            print("- " + error)
        return 1
    print("PASS — v1.2 supported invariants; not source authentication or authority to act")
    return 0

if __name__ == "__main__":
    sys.exit(main())
