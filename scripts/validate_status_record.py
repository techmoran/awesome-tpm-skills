#!/usr/bin/env python3
"""Validate the synthetic status record's arithmetic and referential integrity.

Standard library only. JSON Schema validation is optional with jsonschema installed.
This does not evaluate model responses or establish the truth of evidence.
"""
import argparse
import copy
import json
import math
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFS = ROOT / "skills/executive-program-intelligence/references"


def validate(record):
    errors = []

    def check(ok, message):
        if not ok:
            errors.append(message)

    def diff(value, baseline):
        if value is None or baseline is None:
            return None
        return (date.fromisoformat(value) - date.fromisoformat(baseline)).days

    def same_number(a, b):
        if a is None or b is None:
            return a is b
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)

    check(record["schema_version"] == "1.0", "unsupported schema version")
    period = record["period"]
    check(date.fromisoformat(period["start"]) <= date.fromisoformat(period["end"])
          <= date.fromisoformat(period["as_of"]), "invalid reporting window")
    identifiers = [x["id"] for x in record["evidence"]]
    check(len(identifiers) == len(set(identifiers)), "duplicate evidence IDs")
    evidence = set(identifiers)

    def refs(node):
        if isinstance(node, dict):
            if "evidence_ids" in node:
                check(set(node["evidence_ids"]) <= evidence, "dangling evidence reference")
            for value in node.values():
                refs(value)
        elif isinstance(node, list):
            for value in node:
                refs(value)

    refs(record)
    if record["previous_record_id"] is None:
        check(not record["health"]["comparable"] and record["health"]["previous"] is None,
              "no previous record but health comparison claimed")
    for m in record["milestones"]:
        check(not m["accepted"] or m["actual"] is not None, "accepted milestone lacks actual date")
        comparison = m["actual"] if m["accepted"] else m["forecast"]
        check(m["variance_days"] == diff(comparison, m["effective_baseline"]), "effective variance mismatch")
        check(m["original_variance_days"] == diff(comparison, m["original_baseline"]), "original variance mismatch")
        check(m["forecast_movement_days"] == (diff(m["forecast"], m["prior_forecast"]) if m["comparison_comparable"] else None), "forecast movement mismatch")
        if record["previous_record_id"] is None:
            check(not m["comparison_comparable"] and m["prior_forecast"] is None, "prior forecast without prior record")
        baseline = m["original_baseline"]
        for revision in m["revisions"]:
            check(baseline == revision["old_baseline"] and bool(revision["evidence_ids"]), "revision lacks provenance or continuity")
            baseline = revision["new_baseline"]
        check(baseline == m["effective_baseline"], "unexplained effective baseline")
    c = record["commitments"]
    check(date.fromisoformat(c["window_start"]) <= date.fromisoformat(c["window_end"]), "invalid commitment window")
    if all(c[k] is not None for k in ("due", "met", "missed", "unknown")):
        check(c["due"] == c["met"] + c["missed"] + c["unknown"], "commitment denominator mismatch")
    for k in record["kpis"]:
        def delta(field, comparable):
            return k["actual"] - k[field] if comparable and k["actual"] is not None and k[field] is not None else None
        check(same_number(k["target_delta"], delta("target", k["target_comparable"])), "target delta mismatch")
        check(same_number(k["prior_delta"], delta("prior", k["comparison_comparable"])), "prior delta mismatch")
        if k["unit"] == "percent":
            check(k["delta_unit"] == "percentage_points", "percent delta must use percentage points")
        if record["previous_record_id"] is None:
            check(not k["comparison_comparable"] and k["prior"] is None, "prior KPI without prior record")
    for decision in record["decisions"]:
        if decision["status"] == "approved":
            check(bool(decision["owner"] and decision["evidence_ids"]), "approval lacks owner or evidence references")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", action="store_true", help="also use installed jsonschema to check the formal schema")
    args = parser.parse_args()
    record = json.loads((REFS / "sample-status-record.json").read_text(encoding="utf-8"))
    schema = json.loads((REFS / "status-record.schema.json").read_text(encoding="utf-8"))
    if args.schema:
        from jsonschema import Draft202012Validator, FormatChecker
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(record)
        print("PASS: full JSON Schema conformance")
    errors = validate(record)
    if errors:
        raise SystemExit("\n".join("FAIL: " + e for e in errors))
    mutations = [
        ("variance", lambda x: x["milestones"][0].update(variance_days=99)),
        ("delta", lambda x: x["kpis"][0].update(prior_delta=999)),
        ("denominator", lambda x: x["commitments"].update(met=9)),
        ("evidence", lambda x: x["health"]["evidence_ids"].append("missing")),
        ("approval", lambda x: x["decisions"][0].update(status="approved", owner=None)),
        ("rebaseline", lambda x: x["milestones"][0].update(effective_baseline="2027-04-25")),
    ]
    for label, mutate in mutations:
        bad = copy.deepcopy(record)
        mutate(bad)
        if not validate(bad):
            raise SystemExit("FAIL: accepted corrupt " + label)
    print(f"PASS: sample record consistency and {len(mutations)} negative mutation checks")


if __name__ == "__main__":
    main()
