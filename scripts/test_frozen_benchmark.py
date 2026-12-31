#!/usr/bin/env python3
"""Replay immutable v1.2 benchmark proposals; not a model execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks/atlas-v12"
sys.path.insert(0, str(ROOT / "skills/executive-program-intelligence/scripts"))
from merge_state import merge, Rejected
from validate_handoff import read_json
from validate_handoff_v12 import validate

manifest = read_json(BENCH / "manifest.json")
assert len(manifest) == 6
for name, meta in manifest.items():
    assert hashlib.sha256((BENCH/name).read_bytes()).hexdigest() == meta["sha256"], name
for arm in ("a", "b"):
    prior = None
    for week in (1, 2, 3):
        name = f"w{week}-{arm}-proposal.json"
        proposal = read_json(BENCH/name)
        expected = manifest[name]["expected_gate"]
        try:
            accepted = merge(proposal, prior)
        except Rejected as exc:
            assert expected == "rejected" and week == 3 and arm == "a"
            assert "R2: omitted risk history changed" in str(exc), str(exc)
            print(f"EXPECTED REJECTION: {name}: {exc}")
            continue
        assert expected == "passed", name
        assert not validate(accepted, prior)
        old = prior["evidence"] if prior else []
        assert accepted["evidence"] == old + proposal["evidence"]
        assert len(accepted["evidence"]) == (7, 18, 28)[week-1]
        assert all(accepted[k] == proposal[k] for k in proposal
                   if k not in {"evidence", "commitment_history"})
        prior = accepted
        print(f"PASS: {name}: {len(accepted['evidence'])} evidence")
print("PASS: frozen benchmark, 5 accepted proposals / 1 expected rejection")
