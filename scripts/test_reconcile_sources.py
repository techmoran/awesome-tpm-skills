#!/usr/bin/env python3
"""Offline reconciliation tests using fictional RIDGE adapter evidence."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from reconcile_sources import reconcile
from source_adapters import normalize

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/source-adapters/bundle.json"


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads(FIXTURE.read_text())

    def result(self):
        return reconcile(self.bundle)

    def dep(self, eid):
        return next(d for d in self.result()["dependencies"] if d["dependency_id"] == eid)

    def test_deterministic_and_no_mutation(self):
        before = copy.deepcopy(self.bundle)
        self.assertEqual(self.result(), self.result())
        self.assertEqual(self.bundle, before)

    def test_gate_and_hash_unchanged(self):
        r, base = self.result(), normalize(self.bundle)
        self.assertEqual(r["combined_gate"], base["combined_gate"])
        self.assertEqual(r["input_sha256"], base["input_sha256"])
        self.assertEqual(r["integrity_input_sha256"], base["integrity_report"]["input_sha256"])

    def test_missing_distinct_from_unverified(self):
        self.assertEqual(self.dep("D2")["tracking_status"], "missing")
        self.assertEqual(self.dep("D3")["tracking_status"], "unverified")
        self.assertEqual(self.dep("D3")["source_comparison"][0]["status"], "unverified")
        self.assertEqual(self.dep("D2")["source_comparison"][0]["status"], "no_mapped_record_in_scope")
        p = next(p for p in self.result()["proposals"] if p["code"] == "TRACKING_UNVERIFIED")
        self.assertIn("do not propose creating", p["recommended_review"])

    def test_conflicting_claims_retained(self):
        d = self.dep("D5")
        claims = [c for s in d["source_comparison"] for c in s["claims"]]
        self.assertEqual(len(claims), 2)
        self.assertEqual(len({c["due_on"] for c in claims}), 2)
        self.assertTrue(all(c["revision"] and c["evidence_ref"] for c in claims))
        self.assertIn("DATE_CONFLICT", {p["code"] for p in self.result()["proposals"]})

    def test_suspected_not_confirmed(self):
        self.assertEqual(self.dep("D4")["tracking_status"], "suspected")
        self.assertIn("SUSPECTED_DEPENDENCY_VERIFY", {p["code"] for p in self.result()["proposals"]})

    def test_no_actions_or_approval(self):
        r = self.result()
        self.assertFalse(r["external_actions_authorized"])
        self.assertFalse(r["launch_approval_authorized"])
        self.assertTrue(all(p["status"] == "proposed" and not p["external_action_authorized"] for p in r["proposals"]))

    def test_all_base_findings_have_proposals(self):
        r, base = self.result(), normalize(self.bundle)
        actual = {(p["code"], p["dependency_id"], p["source_id"]) for p in r["proposals"]}
        expected = {(f["code"], f["dependency_id"], f["source_id"]) for f in base["integrity_report"]["findings"]}
        self.assertTrue(expected <= actual)
        intake = {(p["code"], p["source_id"], p["native_id"]) for p in r["proposals"]}
        self.assertTrue({(f["code"], f["source_id"], f["native_id"]) for f in base["intake_findings"]} <= intake)

    def test_no_assignee_based_mapping(self):
        self.bundle["crosswalk"] = []
        r = self.result()
        self.assertTrue(all(not s["claims"] for d in r["dependencies"] for s in d["source_comparison"]))
        self.assertIn("UNMAPPED_OBSERVATION_REVIEW", {p["code"] for p in r["proposals"]})
        self.assertNotIn("reported_assignee", json.dumps(r))

    def test_stale_source_absence_unverified(self):
        self.bundle["program"]["as_of"] = "2027-02-08"
        self.assertEqual(self.dep("D2")["source_comparison"][0]["status"], "unverified")

    def test_revision_change_invalidates_attestation(self):
        self.bundle["crosswalk"][0]["attested_revision"] = "stale"
        d = self.dep("D1")
        claims = [c for s in d["source_comparison"] for c in s["claims"]]
        self.assertIsNone(claims[0]["owner"])
        self.assertEqual(claims[0]["acknowledgment"], "unknown")
        self.assertIn("ATTESTATION_REVISION_MISMATCH", {p["code"] for p in self.result()["proposals"]})

    def test_alternative_sources_not_independent_requirements(self):
        self.bundle["program"]["expectations"][0]["tracking_sources"] = ["ado-ridge", "jira-ridge"]
        r = self.dep("D1")
        self.assertEqual(r["tracking_status"], "recorded")
        self.assertEqual(len(r["source_comparison"]), 2)
        self.assertNotIn("TRACKING_MISSING", {p["code"] for p in self.result()["proposals"] if p["dependency_id"] == "D1"})

    def test_unexpected_source_claim_preserved(self):
        self.bundle["program"]["expectations"][-1]["tracking_sources"] = ["ado-ridge"]
        claims = self.dep("D5")["source_comparison"]
        outside = next(s for s in claims if not s["expected_source"])
        self.assertEqual(outside["status"], "outside_expected_scope")
        self.assertTrue(outside["claims"])
        self.assertIn("OUTSIDE_EXPECTED_TRACKING_SCOPE", {p["code"] for p in self.result()["proposals"]})

    def test_unique_proposal_ids_and_block_first(self):
        ps = self.result()["proposals"]
        self.assertEqual(len(ps), len({p["proposal_id"] for p in ps}))
        self.assertEqual([p["level"] == "review" for p in ps], sorted(p["level"] == "review" for p in ps))

    def test_cli_blocked_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            cmd = [sys.executable, str(ROOT / "scripts/reconcile_sources.py"), str(FIXTURE), "--out", str(path)]
            first = subprocess.run(cmd, capture_output=True)
            self.assertEqual(first.returncode, 1)
            before = path.read_bytes()
            self.assertEqual(json.loads(before)["combined_gate"], "blocked")
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
