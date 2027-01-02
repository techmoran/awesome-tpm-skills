#!/usr/bin/env python3
"""Synthetic deterministic tests; no vendor connection or model invocation."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from program_data_integrity import evaluate, reject_duplicates

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/program-data-integrity/snapshot.json"


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text())
        self.clean = copy.deepcopy(self.data)
        self.clean["sources"] = self.clean["sources"][:1]
        self.clean["expectations"] = self.clean["expectations"][:1]
        self.clean["records"] = self.clean["records"][:1]

    def codes(self, data):
        return {f["code"] for f in evaluate(data)["findings"]}

    def test_harbor_snapshot(self):
        r = evaluate(self.data)
        self.assertEqual(r, json.loads((FIXTURE.parent / "expected-report.json").read_text()))
        self.assertEqual((r["gate"], r["known_confirmed"], r["known_recorded"], r["known_validated"], r["suspected"]), ("blocked", 4, 2, 1, 1))
        statuses = {x["dependency_id"]: x["tracking_status"] for x in r["dependencies"]}
        self.assertEqual(statuses, {"D1": "recorded", "D2": "missing", "D3": "unverified", "D4": "suspected", "D5": "recorded"})
        self.assertEqual(self.codes(self.data), {"SOURCE_INCOMPLETE", "TRACKING_MISSING", "TRACKING_UNVERIFIED",
            "SUSPECTED_DEPENDENCY_VERIFY", "OWNER_CONFLICT", "DATE_CONFLICT", "DUE_AFTER_NEEDED_BY",
            "ACK_NOT_ACCEPTED", "RECORD_STALE", "RECORD_SOURCE_UNVERIFIED"})

    def test_clean_and_deterministic(self):
        self.assertEqual(evaluate(self.clean)["gate"], "pass")
        self.assertEqual(evaluate(self.clean), evaluate(copy.deepcopy(self.clean)))

    def test_does_not_mutate_input(self):
        before = copy.deepcopy(self.data)
        evaluate(self.data)
        self.assertEqual(before, self.data)

    def test_incomplete_inventory_blocks_even_clean_data(self):
        self.clean["inventory"]["coverage"] = "unknown"
        self.assertEqual(evaluate(self.clean)["gate"], "blocked")
        self.assertIn("INVENTORY_INCOMPLETE", self.codes(self.clean))

    def test_missing_record_complete_scope(self):
        self.clean["records"] = []
        self.assertIn("TRACKING_MISSING", self.codes(self.clean))

    def test_missing_record_partial_scope(self):
        self.clean["records"] = []
        self.clean["sources"][0]["coverage"] = "partial"
        self.assertIn("TRACKING_UNVERIFIED", self.codes(self.clean))
        self.assertNotIn("TRACKING_MISSING", self.codes(self.clean))

    def test_stale_scope_is_not_absence(self):
        self.clean["records"] = []
        self.clean["sources"][0]["observed_on"] = "2026-12-31"
        self.assertEqual(self.codes(self.clean), {"SOURCE_STALE", "TRACKING_UNVERIFIED"})

    def test_unavailable_scope_is_not_absence(self):
        self.clean["records"] = []
        self.clean["sources"][0].update(coverage="unavailable", observed_on=None)
        self.assertIn("TRACKING_UNVERIFIED", self.codes(self.clean))

    def test_noncritical_gap_requires_review(self):
        self.clean["expectations"][0]["critical"] = False
        self.clean["records"][0]["owner"] = None
        self.assertEqual(evaluate(self.clean)["gate"], "review")

    def test_suspected_is_not_promoted_to_confirmed(self):
        self.clean["expectations"][0]["certainty"] = "suspected"
        r = evaluate(self.clean)
        self.assertEqual((r["known_confirmed"], r["suspected"], r["gate"]), (0, 1, "blocked"))

    def test_unmapped_record_blocks(self):
        self.clean["expectations"] = []
        self.assertIn("UNMAPPED_TRACKED_DEPENDENCY", self.codes(self.clean))

    def test_empty_attested_scope(self):
        self.clean["expectations"] = []
        self.clean["records"] = []
        self.assertEqual(evaluate(self.clean)["gate"], "pass")
        self.assertEqual(evaluate(self.clean)["known_confirmed"], 0)

    def test_missing_owner_due_and_milestone(self):
        self.clean["records"][0].update(owner=None, due_on=None)
        self.clean["expectations"][0]["needed_by"] = None
        self.assertEqual(self.codes(self.clean), {"OWNER_MISSING", "DUE_DATE_MISSING", "NEEDED_BY_MISSING"})

    def test_ack_requires_evidence(self):
        self.clean["records"][0]["ack_evidence_ref"] = None
        with self.assertRaises(ValueError):
            evaluate(self.clean)

    def test_unknown_ack_blocks(self):
        self.clean["records"][0].update(acknowledgment="unknown", ack_evidence_ref=None)
        self.assertIn("ACK_NOT_ACCEPTED", self.codes(self.clean))

    def test_ack_conflict(self):
        self.data["records"][2].update(acknowledgment="declined", ack_evidence_ref="notes:declined")
        self.assertIn("ACK_CONFLICT", self.codes(self.data))

    def test_exact_date_boundary(self):
        self.clean["records"][0]["due_on"] = self.clean["expectations"][0]["needed_by"]
        self.clean["records"][0]["updated_on"] = "2027-01-01"
        self.assertEqual(evaluate(self.clean)["gate"], "pass")

    def test_duplicate_native_record_rejected(self):
        self.clean["records"].append(copy.deepcopy(self.clean["records"][0]))
        with self.assertRaises(ValueError):
            evaluate(self.clean)

    def test_duplicate_canonical_record_flagged(self):
        r = copy.deepcopy(self.clean["records"][0])
        r["record_id"] = "102"
        self.clean["records"].append(r)
        self.assertIn("DUPLICATE_DEPENDENCY_IN_SOURCE", self.codes(self.clean))

    def test_outside_scope_not_counted_as_tracked(self):
        self.data["expectations"][0]["tracking_sources"] = ["JIRA-synthetic"]
        r = evaluate(self.data)
        self.assertEqual(r["dependencies"][0]["tracking_status"], "unverified")
        self.assertIn("OUTSIDE_EXPECTED_TRACKING_SCOPE", self.codes(self.data))

    def test_malformed_mutations(self):
        mutations = [
            lambda d: d.update(schema_version="2.0"),
            lambda d: d.update(max_age_days=True),
            lambda d: d.update(as_of="20270108"),
            lambda d: d.update(sources=[]),
            lambda d: d["sources"][0].update(observed_on="2027-01-09"),
            lambda d: d["sources"][0].update(coverage="invalid"),
            lambda d: d["records"][0].update(updated_on="2027-01-09"),
            lambda d: d["expectations"][0].update(tracking_sources=["unknown"]),
            lambda d: d["expectations"][0].update(critical="true"),
            lambda d: d["records"][0].update(evidence_ref=""),
            lambda d: d["records"][0].update(owner=" "),
            lambda d: d["records"][0].update(extra="unknown"),
            lambda d: d["sources"].append(copy.deepcopy(d["sources"][0])),
            lambda d: d["expectations"].append(copy.deepcopy(d["expectations"][0])),
            lambda d: d["sources"][0].update(coverage="unavailable", observed_on=None),
        ]
        for index, mutate in enumerate(mutations):
            with self.subTest(index=index), self.assertRaises(ValueError):
                data = copy.deepcopy(self.clean)
                mutate(data)
                evaluate(data)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}', object_pairs_hook=reject_duplicates)

    def test_cli_exit_codes(self):
        script = ROOT / "scripts/program_data_integrity.py"
        run = subprocess.run([sys.executable, str(script), str(FIXTURE)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertEqual(json.loads(run.stdout)["gate"], "blocked")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "input.json"
            p.write_text(json.dumps(self.clean))
            run = subprocess.run([sys.executable, str(script), str(p)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0)
            p.write_text('{"schema_version":"1.0","schema_version":"2.0"}')
            run = subprocess.run([sys.executable, str(script), str(p)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, "")


if __name__ == "__main__":
    unittest.main()
