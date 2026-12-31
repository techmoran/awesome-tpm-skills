#!/usr/bin/env python3
"""Replay frozen, user-returned Gemini proposals without calling a model."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks" / "vela-risk-v1"
sys.path.insert(0, str(ROOT / "skills" / "program-risk-analyzer" / "scripts"))
from risk_state import extend, load, validate  # noqa: E402


def main():
    manifest = json.loads((DATA / "manifest.json").read_text())
    expected_files = {f"w{i}-{suffix}" for i in range(1, 4)
                      for suffix in ("input.txt", "proposal.json", "accepted.json")}
    assert set(manifest["files"]) == expected_files, "manifest coverage mismatch"
    for name, sha in manifest["files"].items():
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == sha, name
    assert manifest["first_attempts"] == {"executed": 3, "accepted": 3, "rejected": 0, "retries": 0}
    previous = None
    for n in range(1, 4):
        proposal = load(DATA / f"w{n}-proposal.json")
        expected = load(DATA / f"w{n}-accepted.json")
        actual = extend(proposal, previous)
        assert actual == expected, f"period {n}: replay diverged"
        assert validate(expected) == expected
        if previous is not None:
            assert expected["periods"][:-1] == previous["periods"]
        print(f"PASS: VELA period {n}: {len(proposal['period']['evidence'])} new evidence entries")
        previous = expected
    items = {item["id"]: item for item in previous["items"]}
    assert items["R1"]["status"] == "closed" and items["R1"]["closure"]["evidence"] == ["E9"]
    assert items["R2"]["status"] == "open" and items["R2"]["reporting"] == "not_reported"
    assert items["D1"]["status"] == "open" and items["D1"]["observation"]["checkpoint"] == "2027-05-12"
    assert sum(len(p["evidence"]) for p in previous["periods"]) == 11
    print("PASS: three frozen proposals, hashes, replay, and lifecycle assertions; no model invoked")


if __name__ == "__main__":
    main()
