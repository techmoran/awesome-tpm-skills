#!/usr/bin/env python3
"""Replay the actual three Gemini final answers; no model calls."""
import hashlib
import json
from pathlib import Path
import commitment_state_v1_0 as cs

ROOT = Path(__file__).resolve().parent
manifest = json.loads((ROOT / "manifest.json").read_text())
for filename, digest in manifest["files"].items():
    assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == digest, filename

def fnv(s):
    h = 2166136261
    for c in s:
        h = ((h ^ ord(c)) * 16777619) & 0xffffffff
    return f"{h:08x}"

for filename, capture in manifest["browser_captures"].items():
    s = (ROOT / filename).read_text()
    assert len(s) == capture["length"] and fnv(s) == capture["fnv1a"], filename

prior = None
for i in range(1, 4):
    actual = cs.extend(cs.load(ROOT / f"w{i}-response.txt"), prior)
    cs.validate(actual, prior)
    assert actual == cs.load(ROOT / f"w{i}-accepted.json")
    c1, c2, c3 = actual["commitments"]
    assert c1["original_promise"]["owner"] == "Alex"
    assert c1["original_promise"]["due_on"] == "2027-01-15"
    assert c2["state"] == "requested" and c2["original_promise"] is None
    assert c3["owner"] == "Casey" and c3["last_observed"] == "2027-01-08"
    if i == 1:
        assert c1["owner"] == "Alex" and c1["approved_due_on"] == "2027-01-15"
    elif i == 2:
        assert c1["owner"] == "Alex" and c1["reported_owner"] == "Sarah"
        assert c1["approved_due_on"] == "2027-01-15" and c1["forecast_due_on"] == "2027-01-22"
        assert actual["derived"]["owner_conflicts"] == ["C1"] and actual["derived"]["date_conflicts"] == ["C1"]
        assert c3["reporting"] == "no_update" and c3["last_reported_on"] == "2027-01-16"
    else:
        assert c1["owner"] == "Sarah" and c1["approved_due_on"] == "2027-01-22"
        assert [e["op"] for e in c1["changes"]] == ["transfer", "revise_due"]
        assert c1["fulfillment"]["accepted_on"] == "2027-01-23"
        assert c1["original_outcome"] == c1["current_due_outcome"] == "accepted_late"
        assert c1["partial_acceptances"][0]["accepted_on"] == "2027-01-21"
        assert c1["delivery_claim"]["on"] == "2027-01-22"
        assert c3["reporting"] == "not_reported" and "C3" in actual["derived"]["overdue"]
    print(f"PASS: W{i} exact accepted state, preserved history and planned deterministic assertions")
    prior = actual
print("PASS: 3/3 final JSON proposals; semantic caveat in report; no model invoked.")
