#!/usr/bin/env python3
"""Read-only, deterministic assessment of a normalized dependency snapshot."""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path


def need(ok, message):
    if not ok:
        raise ValueError(message)


def obj(value, fields, label):
    need(isinstance(value, dict) and set(value) == set(fields), f"{label}: unexpected or missing fields")
    return value


def string(value, label):
    need(isinstance(value, str) and bool(value.strip()) and value == value.strip(), f"{label}: nonempty trimmed text required")
    return value


def day(value, label):
    string(value, label)
    try:
        result = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{label}: expected YYYY-MM-DD") from exc
    need(result.isoformat() == value, f"{label}: expected YYYY-MM-DD")
    return result


def items(value, label):
    need(isinstance(value, list), f"{label}: expected array")
    return value


def one_of(value, choices, label):
    need(isinstance(value, str) and value in choices, f"{label}: invalid value")


def unique(rows, key, label):
    result = {}
    for row in rows:
        k = string(row[key], label)
        need(k not in result, f"{label}: duplicate {k}")
        result[k] = row
    return result


def evaluate(data):
    obj(data, ["schema_version", "program_id", "as_of", "max_age_days", "inventory", "sources", "expectations", "records"], "snapshot")
    need(data["schema_version"] == "1.0", "unsupported schema version")
    string(data["program_id"], "program ID")
    as_of = day(data["as_of"], "as_of")
    age = data["max_age_days"]
    need(type(age) is int and age >= 0, "max_age_days: nonnegative integer required")
    inventory = obj(data["inventory"], ["coverage", "scope", "evidence_ref"], "inventory")
    one_of(inventory["coverage"], ["complete", "partial", "unknown"], "inventory coverage")
    string(inventory["scope"], "inventory scope")
    string(inventory["evidence_ref"], "inventory evidence")
    src = unique([obj(s, ["source_id", "scope", "coverage", "observed_on", "evidence_ref"], "source")
                  for s in items(data["sources"], "sources")], "source_id", "source ID")
    need(bool(src), "at least one required source must be declared")
    findings = []
    usable = set()

    def finding(code, level, dependency_id=None, source_id=None, refs=()):
        findings.append({"code": code, "level": level, "dependency_id": dependency_id,
                         "source_id": source_id, "evidence_refs": sorted(set(refs))})

    if inventory["coverage"] != "complete":
        finding("INVENTORY_INCOMPLETE", "block", refs=[inventory["evidence_ref"]])
    for sid, s in sorted(src.items()):
        string(s["scope"], "source scope")
        string(s["evidence_ref"], "source evidence")
        one_of(s["coverage"], ["complete", "partial", "unavailable"], "source coverage")
        if s["observed_on"] is not None:
            observed = day(s["observed_on"], "source observation")
            need(observed <= as_of, "source observation in future")
        else:
            need(s["coverage"] == "unavailable", "source observation required")
            observed = None
        if s["coverage"] != "complete":
            finding("SOURCE_INCOMPLETE", "block", source_id=sid, refs=[s["evidence_ref"]])
        elif (as_of - observed).days > age:
            finding("SOURCE_STALE", "block", source_id=sid, refs=[s["evidence_ref"]])
        else:
            usable.add(sid)

    exp = unique([obj(e, ["dependency_id", "certainty", "critical", "needed_by", "tracking_sources", "evidence_ref"], "expectation")
                  for e in items(data["expectations"], "expectations")], "dependency_id", "dependency ID")
    for eid, e in sorted(exp.items()):
        one_of(e["certainty"], ["confirmed", "suspected"], "certainty")
        need(type(e["critical"]) is bool, "critical must be boolean")
        if e["needed_by"] is not None:
            day(e["needed_by"], "needed_by")
        string(e["evidence_ref"], "expectation evidence")
        ss = items(e["tracking_sources"], "tracking_sources")
        need(bool(ss) and all(isinstance(s, str) and s in src for s in ss) and len(set(ss)) == len(ss), "invalid tracking sources")

    grouped = {}
    seen = set()
    for r in items(data["records"], "records"):
        obj(r, ["source_id", "record_id", "dependency_id", "owner", "due_on", "acknowledgment", "ack_evidence_ref", "updated_on", "evidence_ref"], "record")
        sid = string(r["source_id"], "record source")
        need(sid in src and src[sid]["coverage"] != "unavailable", "record source unregistered or unavailable")
        rid = string(r["record_id"], "native record ID")
        need((sid, rid) not in seen, "duplicate native record")
        seen.add((sid, rid))
        eid = string(r["dependency_id"], "record dependency ID")
        string(r["evidence_ref"], "record evidence")
        if r["owner"] is not None:
            string(r["owner"], "owner")
        if r["due_on"] is not None:
            day(r["due_on"], "due_on")
        one_of(r["acknowledgment"], ["accepted", "declined", "unknown"], "acknowledgment")
        if r["ack_evidence_ref"] is not None:
            string(r["ack_evidence_ref"], "ack evidence")
        if r["acknowledgment"] != "unknown":
            need(r["ack_evidence_ref"] is not None, "explicit acknowledgment requires evidence")
        updated = day(r["updated_on"], "record updated_on")
        need(updated <= day(src[sid]["observed_on"], "source observation"), "record update is after source observation")
        grouped.setdefault(eid, []).append(r)

    rows = []
    for eid, e in sorted(exp.items()):
        records = grouped.get(eid, [])
        eligible = [r for r in records if r["source_id"] in e["tracking_sources"]]
        refs = [e["evidence_ref"]] + [r["evidence_ref"] for r in records]
        severity = "block" if e["critical"] else "review"
        before = len(findings)
        if e["certainty"] == "suspected":
            finding("SUSPECTED_DEPENDENCY_VERIFY", severity, eid, refs=refs)
            status = "suspected"
        elif not eligible:
            complete = all(s in usable for s in e["tracking_sources"])
            status = "missing" if complete else "unverified"
            finding("TRACKING_MISSING" if complete else "TRACKING_UNVERIFIED",
                    severity, eid, refs=refs + [src[s]["evidence_ref"] for s in e["tracking_sources"]])
        else:
            status = "recorded"
        if any(r["source_id"] not in e["tracking_sources"] for r in records):
            finding("OUTSIDE_EXPECTED_TRACKING_SCOPE", severity, eid, refs=refs)
        if len({r["source_id"] for r in records}) != len(records):
            finding("DUPLICATE_DEPENDENCY_IN_SOURCE", severity, eid, refs=refs)
        if e["needed_by"] is None:
            finding("NEEDED_BY_MISSING", severity, eid, refs=refs)
        if eligible:
            for key, code in [("owner", "OWNER_CONFLICT"), ("due_on", "DATE_CONFLICT"), ("acknowledgment", "ACK_CONFLICT")]:
                values = {r[key] for r in eligible if r[key] not in (None, "unknown")}
                if len(values) > 1:
                    finding(code, severity, eid, refs=refs + [r["ack_evidence_ref"] for r in eligible if r["ack_evidence_ref"]])
            for r in sorted(eligible, key=lambda x: (x["source_id"], x["record_id"])):
                rr = [r["evidence_ref"], e["evidence_ref"]]
                sid = r["source_id"]
                if r["owner"] is None:
                    finding("OWNER_MISSING", severity, eid, sid, rr)
                if r["due_on"] is None:
                    finding("DUE_DATE_MISSING", severity, eid, sid, rr)
                elif e["needed_by"] is not None and day(r["due_on"], "due_on") > day(e["needed_by"], "needed_by"):
                    finding("DUE_AFTER_NEEDED_BY", severity, eid, sid, rr)
                if r["acknowledgment"] != "accepted":
                    finding("ACK_NOT_ACCEPTED", severity, eid, sid, rr + ([r["ack_evidence_ref"]] if r["ack_evidence_ref"] else []))
                if (as_of - day(r["updated_on"], "updated_on")).days > age:
                    finding("RECORD_STALE", severity, eid, sid, rr)
                if sid not in usable:
                    finding("RECORD_SOURCE_UNVERIFIED", severity, eid, sid, rr)
        rows.append({"dependency_id": eid, "certainty": e["certainty"], "tracking_status": status,
                     "validated": status == "recorded" and len(findings) == before,
                     "record_refs": sorted([{"source_id": r["source_id"], "record_id": r["record_id"]} for r in records],
                                           key=lambda x: (x["source_id"], x["record_id"]))})
    for eid in sorted(set(grouped) - set(exp)):
        finding("UNMAPPED_TRACKED_DEPENDENCY", "block", eid, refs=[r["evidence_ref"] for r in grouped[eid]])

    known = [r for r in rows if r["certainty"] == "confirmed"]
    gate = "blocked" if any(f["level"] == "block" for f in findings) else "review" if findings else "pass"
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return {"schema_version": "1.0", "program_id": data["program_id"], "as_of": data["as_of"],
            "input_sha256": hashlib.sha256(canonical).hexdigest(), "gate": gate,
            "inventory_scope": inventory["scope"], "inventory_coverage": inventory["coverage"],
            "known_confirmed": len(known), "known_recorded": sum(r["tracking_status"] == "recorded" for r in known),
            "known_validated": sum(r["validated"] for r in known), "suspected": len(rows) - len(known),
            "findings": findings, "dependencies": rows}


def reject_duplicates(pairs):
    output = {}
    for key, value in pairs:
        need(key not in output, f"duplicate JSON key: {key}")
        output[key] = value
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.snapshot.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicates)
        report = evaluate(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"Invalid snapshot: {exc}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["gate"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
