#!/usr/bin/env python3
"""Deterministic regression tests (not model benchmarks)."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/program-risk-analyzer"
sys.path.insert(0, str(SKILL / "scripts"))
from risk_state import Invalid, extend, validate, load  # noqa: E402

PROPOSALS = json.loads((SKILL / "references/nova-proposals.json").read_text())
def proposal(n):
    return copy.deepcopy(PROPOSALS[n])
def chain(n):
    r = None
    for p in PROPOSALS[:n]:
        r = extend(p, r)
    return r
def row(record, iid="R1"):
    return next(r for r in record["items"] if r["id"] == iid)

class RiskStateTests(unittest.TestCase):
    def test_five_period_replay(self):
        statuses = ["open", "accepted", "open", "open", "closed"]
        scores = [12, 20, None, None, None]
        for n in range(1,6):
            r = chain(n)
            self.assertEqual(row(r)["status"], statuses[n-1])
            self.assertEqual(row(r)["score"], scores[n-1])
            self.assertEqual(validate(r), r)
            self.assertEqual(r["periods"], [p["period"] for p in PROPOSALS[:n]])
    def test_acceptance_does_not_suppress_escalation(self):
        self.assertIn("high_score", row(chain(2))["escalation_reasons"])
        self.assertIn("critical_impact", row(chain(2))["escalation_reasons"])
    def test_cascading_potential_exposure(self):
        r = chain(2)
        self.assertEqual(row(r,"D1")["upstream_escalations"], ["R1"])
        self.assertIn("upstream_exposure", row(r,"D1")["escalation_reasons"])
        self.assertEqual(row(r,"D1")["reporting"], "not_reported")
    def test_omission_does_not_close(self):
        dep = row(chain(5),"D1")
        self.assertEqual(dep["status"], "open")
        self.assertEqual(dep["reporting"], "not_reported")
        self.assertFalse(dep["upstream_escalations"])
    def test_realization_clears_old_ratings_and_acceptance(self):
        r = row(chain(3))
        self.assertEqual(r["observation"]["kind"], "issue")
        self.assertIsNone(r["observation"]["probability"])
        self.assertIsNone(r["observation"]["impact"])
        self.assertIsNone(r["acceptance"])
        self.assertIn("material_or_unknown_issue",r["escalation_reasons"])
    def test_verified_mitigation_not_closure(self):
        r = row(chain(4))
        self.assertEqual(r["observation"]["mitigation_status"], "verified")
        self.assertEqual(r["status"], "open")
    def test_low_likelihood_critical_impact(self):
        p=proposal(0); p["period"]["events"][0]["data"].update(probability=1,impact=5)
        r=row(extend(p))
        self.assertEqual(r["band"], "low")
        self.assertIn("critical_impact",r["escalation_reasons"])
    def test_missing_rating(self):
        p=proposal(0); p["period"]["events"][0]["data"].update(probability=None,impact=None,rating_basis="unknown")
        r=row(extend(p))
        self.assertIsNone(r["score"])
        self.assertIn("unscored_material_or_unknown_risk",r["escalation_reasons"])
    def test_custom_threshold(self):
        p=proposal(0); p["policy"]["high_min"]=12
        self.assertEqual(row(extend(p))["band"], "high")
    def test_expired_acceptance(self):
        p=proposal(2); p["period"]["events"]=[]; p["period"]["evidence"]=[]
        r=row(extend(p,chain(2)))
        self.assertEqual(r["status"],"open")
        self.assertIsNone(r["acceptance"])
        self.assertEqual(r["reporting"],"not_reported")
        self.assertEqual(r["rating_freshness"],"carried_forward")
    def test_changed_rating_revokes_acceptance(self):
        p=proposal(2); event=p["period"]["events"][0]; event.update(op="observe", on="2027-02-09")
        p["period"]["as_of"]="2027-02-09"
        p["period"]["evidence"][0]["observed_on"]="2027-02-09"
        event["data"]=copy.deepcopy(PROPOSALS[1]["period"]["events"][0]["data"])
        event["data"]["impact"]=4
        r=row(extend(p,chain(2)))
        self.assertEqual(r["status"], "open")
        self.assertIsNone(r["acceptance"])
    def test_reopen_requires_new_assessment(self):
        p=proposal(4); period=p["period"]; period["as_of"]="2027-03-01"
        period["evidence"][0].update(id="E-reopen",observed_on="2027-03-01")
        period["events"][0].update(id="V-reopen",on="2027-03-01",op="reopen",evidence=["E-reopen"],data={"reason":"fault recurred"})
        r=row(extend(p,chain(5)))
        self.assertEqual(r["status"],"open")
        self.assertIsNone(r["observation"]["impact"])
        self.assertIsNone(r["closure"])
    def test_circular_dependency_terminates(self):
        p=proposal(0); p["period"]["events"][0]["data"]["depends_on"]=["D1"]
        p["period"]["events"][0]["data"]["impact"]=5
        r=extend(p)
        self.assertNotIn("R1", row(r)["upstream_escalations"])
        self.assertIn("R1", row(r,"D1")["upstream_escalations"])
    def test_reject_mutations(self):
        mutations = [
            ("bad score type",0,lambda p:p["period"]["events"][0]["data"].update(probability=True)),
            ("out of range",0,lambda p:p["period"]["events"][0]["data"].update(impact=6)),
            ("issue scored",0,lambda p:p["period"]["events"][0]["data"].update(kind="issue")),
            ("unknown rating with value",0,lambda p:p["period"]["events"][0]["data"].update(rating_basis="unknown")),
            ("future evidence",0,lambda p:p["period"]["evidence"][0].update(observed_on="2027-02-02")),
            ("missing refs",0,lambda p:p["period"]["events"][0].update(evidence=["missing"])),
            ("self dependency",0,lambda p:p["period"]["events"][0]["data"].update(depends_on=["R1"])),
            ("unknown dependency",0,lambda p:p["period"]["events"][0]["data"].update(depends_on=["missing"])),
            ("unauthorized acceptance",1,lambda p:p["period"]["events"][1]["data"].update(approver="unknown")),
            ("policy drift",1,lambda p:p["policy"].update(high_min=16)),
            ("program drift",1,lambda p:p.update(program_id="OTHER")),
            ("same period",1,lambda p:p["period"].update(as_of="2027-02-01")),
            ("backdated event",1,lambda p:p["period"]["events"][0].update(on="2027-02-01")),
            ("rewrite evidence",1,lambda p:p["period"]["evidence"][0].update(id="E01-1")),
            ("duplicate event",1,lambda p:p["period"]["events"][0].update(id="V01-1")),
            ("wrong realization",2,lambda p:p["period"]["events"][0].update(item_id="D1")),
            ("missing closure",4,lambda p:p["period"]["events"][0]["data"].update(result="")),
            ("unknown field",0,lambda p:p["period"].update(extra=True)),
            ("unsupported version",0,lambda p:p.update(schema_version="2.0")),
        ]
        for name,n,mutate in mutations:
            with self.subTest(name=name):
                p=proposal(n); mutate(p)
                with self.assertRaises(Invalid):
                    extend(p,chain(n) if n else None)
    def test_reject_tampered_derived_state(self):
        r=chain(2); row(r)["score"]=2
        with self.assertRaises(Invalid): validate(r)
    def test_cli_exclusive_output_and_prior_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); script=SKILL/"scripts/risk_state.py"
            for name,value in (("p1",proposal(0)),("p2",proposal(1))):
                (d/name).write_text(json.dumps(value))
            def run(*a):
                return subprocess.run([sys.executable,str(script),*map(str,a)],capture_output=True,text=True)
            self.assertEqual(run("merge",d/"p1","--out",d/"r1").returncode,0)
            self.assertNotEqual(run("merge",d/"p1","--out",d/"r1").returncode,0)
            self.assertEqual(run("merge",d/"p2","--previous",d/"r1","--out",d/"r2").returncode,0)
            self.assertEqual(run("validate",d/"r2","--previous",d/"r1").returncode,0)
            self.assertNotEqual(run("validate",d/"r1","--previous",d/"r2").returncode,0)
            # A different, internally valid first-period ledger is not an accepted prefix.
            changed=proposal(0); changed["period"]["events"][0]["data"]["probability"]=2
            (d/"alternate").write_text(json.dumps(extend(changed)))
            self.assertNotEqual(run("validate",d/"r2","--previous",d/"alternate").returncode,0)
            (d/"dupe").write_text('{"id":1,"id":2}')
            with self.assertRaises(Invalid): load(d/"dupe")

if __name__ == "__main__":
    unittest.main(verbosity=2)
