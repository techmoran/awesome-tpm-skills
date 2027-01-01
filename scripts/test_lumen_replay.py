#!/usr/bin/env python3
"""Replay the untouched observed Gemini pilot using the archived v1.0 validator."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "benchmarks" / "lumen-pilot-v1"
spec = importlib.util.spec_from_file_location("dependency_state_v1_0", PILOT / "dependency_state_v1_0.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)


class FrozenLumen(unittest.TestCase):
    def test_archive_hashes(self):
        manifest = json.loads((PILOT / "manifest.json").read_text())
        for f, digest in manifest["files"].items():
            with self.subTest(file=f):
                self.assertEqual(hashlib.sha256((PILOT / f).read_bytes()).hexdigest(), digest)

    def test_original_outcomes(self):
        with self.assertRaises(json.JSONDecodeError):
            old.load(PILOT / "w1-response.txt")
        seed = old.load(PILOT / "w1-curated-seed.json")
        old.validate(seed)
        w2 = old.extend(old.load(PILOT / "w2-response.txt"), seed)
        self.assertEqual(w2, old.load(PILOT / "w2-accepted.json"))
        old.validate(w2, seed)
        g = next(r for r in w2["handoffs"] if r["handoff_id"] == "G1")
        self.assertEqual(g["last_observed"], "2027-02-12")
        self.assertEqual(g["reporting"], "reported")  # historical semantic defect
        with self.assertRaisesRegex(old.Invalid, "transfer lacks authorized decision or acknowledgment"):
            old.extend(old.load(PILOT / "w3-response.txt"), w2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
