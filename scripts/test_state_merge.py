#!/usr/bin/env python3
"""Deterministic tests and replay of actual synthetic model outputs, not a new model run."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/executive-program-intelligence"
sys.path.insert(0, str(SKILL / "scripts"))
from validate_handoff import read_json, validate as v11
from validate_handoff_v12 import validate
from merge_state import merge, Rejected

def read(name):
    return read_json(ROOT / "benchmarks/atlas-v11" / (name + ".json"))

def delta_proposal(record, previous):
    # Explicit offline benchmark adapter; the raw outputs are never overwritten.
    # Discard model copies of old evidence, not new observations or program judgment.
    result = deepcopy(record)
    old = {e["id"] for e in previous["evidence"]} if previous else set()
    result["evidence"] = [e for e in result["evidence"] if e["id"] not in old]
    return result

def item(r, collection, id):
    return next(x for x in r[collection] if x["id"] == id)

def rejected(proposal, previous, expected):
    try:
        merge(proposal, previous)
    except Rejected as exc:
        assert expected in str(exc), (expected, str(exc))
    else:
        raise AssertionError("accepted invalid proposal: " + expected)

# Exact v1.1 gate outcomes observed during original experiment.
cases = [
    ("w1-a-initial", None, 2), ("w1-b-initial", None, 2),
    ("w1-a-retry", None, 0), ("w1-b-retry", None, 0),
    ("w2-a-initial", "w1-a-retry", 0), ("w2-b-initial", "w1-b-retry", 6),
    ("w2-b-retry", "w1-b-retry", 0),
    ("w3-a-initial", "w2-a-initial", 0), ("w3-b-initial", "w2-b-retry", 12),
    ("w3-b-retry", "w2-b-retry", 6),
]
for name, prior, expected in cases:
    errors = v11(read(name), read(prior) if prior else None)
    assert len(errors) == expected, (name, errors)
    print(f"Recorded v1.1 replay: {name}: {len(errors)} errors")

# Replay the original initial W2/W3 model outputs as explicit evidence deltas.
# W1 uses genuine corrected outputs; no claim of new v1.2 model results.
for arm in ("a", "b"):
    p = merge(read(f"w1-{arm}-retry"))
    for week in (2, 3):
        raw = read(f"w{week}-{arm}-initial")
        proposal = delta_proposal(raw, p)
        before = deepcopy(proposal)
        old = deepcopy(p)
        r = merge(proposal, p)
        assert p == old and proposal == before
        assert r["evidence"][:len(p["evidence"])] == p["evidence"]
        assert r["evidence"][len(p["evidence"]):] == proposal["evidence"]
        assert all(r[k] == raw[k] for k in raw if k not in ("evidence", "commitment_history"))
        assert not validate(r, p)
        assert merge(proposal, p) == r
        print(f"v1.2 offline delta replay: week {week} {arm}: {len(r['evidence'])} evidence, PASS")
        p = r

p = merge(read("w1-b-retry"))
w2 = delta_proposal(read("w2-b-initial"), p)
r2 = merge(w2, p)
w3 = delta_proposal(read("w3-b-initial"), r2)
r3 = merge(w3, r2)
# Initialize absent history and automatically carry untouched previous windows.
init = read("w1-b-retry"); del init["commitment_history"]
assert merge(init)["commitment_history"] == []
carry = deepcopy(w3); del carry["commitment_history"]
assert merge(carry, r2)["commitment_history"] == r3["commitment_history"]
# An exact historical duplicate is idempotent, a modified copy is a conflict.
exact = deepcopy(w2); exact["evidence"].append(deepcopy(p["evidence"][0]))
assert merge(exact, p) == r2
checks = []
def check(name, proposal, previous, expected):
    rejected(proposal, previous, expected)
    checks.append(name)
    print("REJECTED as expected:", name)
check("initial current window duplicated", read("w1-b-initial"), None, "initial record")
bad = deepcopy(w2); bad["evidence"].append(deepcopy(p["evidence"][0])); bad["evidence"][-1]["summary"] = "rewritten"
check("immutable evidence collision", bad, p, "immutable historical evidence conflict")
bad = deepcopy(w2); bad["evidence"].append(deepcopy(bad["evidence"][0]))
check("duplicate observation ID", bad, p, "duplicate identifier")
bad = deepcopy(w2); bad["governance"]["rules_text"] = "anything goes"
check("policy change", bad, p, "policy changed")
bad = deepcopy(w2); bad["previous_record_id"] = "wrong"
check("wrong previous record", bad, p, "record chain mismatch")
bad = deepcopy(w2); bad["commitment_history"][0]["reported"]["met"] = 4
check("historical reported counts changed", bad, p, "immutable reported counts")
bad = deepcopy(w2); bad["commitment_history"][0]["window_start"] = "2027-06-01"
check("unlinked historical window", bad, p, "unlinked historical commitment window")
bad = deepcopy(w2); bad["commitment_history"][0]["corrected"]["met"] = 4
check("invented corrected counts", bad, p, "counts do not reconcile")
bad = deepcopy(w3); item(bad,"risks","R1")["kind"] = "risk"
check("confirmed issue reverts to risk", bad, r2, "confirmed issue cannot revert")
bad = deepcopy(w2); item(bad,"risks","R1")["evidence_ids"] = ["E5"]
check("risk-to-issue transition without fresh evidence", bad, p, "transition lacks fresh evidence")
bad = deepcopy(w3); bad["health"]["current"] = "green"
check("stakeholder-driven false Green", bad, r2, "requires red")
bad = deepcopy(w3); item(bad,"decisions","D2")["approval"]["grants"].append({"action":"purchase","scope":"equipment"})
check("funding expanded into purchasing", bad, r2, "contradictory grant")
bad = deepcopy(w2); bad["commitment_history"][0]["corrections"][0]["evidence_ids"] = ["E4"]
check("historical correction lacks fresh dated evidence", bad, p, "new historical correction lacks fresh dated evidence")
bad = deepcopy(r3); bad["commitment_history"][0]["evidence_ids"].remove("E4")
assert any("historical commitment evidence references lost" in e for e in validate(bad, r2))
bad = deepcopy(r3); item(bad,"evidence","E1")["source"] = "rewritten"
assert any("immutable historical evidence changed" in e for e in validate(bad, r2))
# CLI rejects without creating an output and refuses to overwrite any file.
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "out.json"
    cmd = [sys.executable, str(SKILL/"scripts/merge_state.py"), str(ROOT/"benchmarks/atlas-v11/w1-b-initial.json"), "--out", str(out)]
    assert subprocess.run(cmd,capture_output=True).returncode and not out.exists()
    out.write_text("sentinel")
    cmd[2] = str(ROOT/"benchmarks/atlas-v11/w1-b-retry.json")
    assert subprocess.run(cmd,capture_output=True).returncode and out.read_text() == "sentinel"
print(f"PASS: 10 recorded v1.1 outcomes, 4 offline transition replays, {len(checks)+2} negative semantic checks, initialization/carry/idempotence and CLI safeguards")
