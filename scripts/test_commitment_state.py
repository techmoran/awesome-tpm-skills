#!/usr/bin/env python3
"""Synthetic NEXUS controls; no model calls."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "commitment-intelligence"
sys.path.insert(0, str(SKILL / "scripts"))
import commitment_state as cs


def proposals():
    return cs.load(SKILL / "references" / "nexus-proposals.json")


def chain():
    out, prev = [], None
    for p in proposals():
        current = cs.extend(p, prev)
        cs.validate(current, prev)
        out.append(current)
        prev = current
    return out


def record(r, cid="C1"):
    return next(x for x in r["commitments"] if x["commitment_id"] == cid)


class CommitmentTests(unittest.TestCase):
    def test_w1(self):
        w1, _, _ = chain()
        r = record(w1)
        self.assertEqual((r["owner"], r["approved_due_on"]), ("alex", "2027-01-15"))
        self.assertEqual(r["original_outcome"], "pending")
        self.assertEqual(record(w1, "C2")["state"], "requested")
        self.assertIsNone(record(w1, "C2")["original_promise"])

    def test_w2_conflicts(self):
        a, b, _ = chain()
        r = record(b)
        self.assertEqual(r["original_promise"], record(a)["original_promise"])
        self.assertEqual((r["owner"], r["reported_owner"]), ("alex", "sarah"))
        self.assertEqual((r["approved_due_on"], r["reported_due_on"], r["forecast_due_on"]),
                         ("2027-01-15", "2027-01-22", "2027-01-22"))
        self.assertEqual(b["derived"]["owner_conflicts"], ["C1"])
        self.assertEqual(b["derived"]["date_conflicts"], ["C1"])
        self.assertEqual(b["derived"]["overdue"], ["C1"])
        self.assertEqual(b["derived"]["forecast_beyond_due"], ["C1"])

    def test_no_update_and_omission(self):
        a,b,c = chain()
        r = record(b,"C3")
        self.assertEqual(r["last_observed"], record(a,"C3")["last_observed"])
        self.assertEqual(r["last_reported_on"], "2027-01-16")
        self.assertEqual(r["reporting"], "no_update")
        self.assertEqual(record(b,"C2")["reporting"], "not_reported")
        self.assertEqual(record(c,"C3")["reporting"], "not_reported")
        self.assertIn("C3", c["derived"]["stale"])
        self.assertIn("C3", c["derived"]["overdue"])

    def test_w3_approved_transfer_and_revised_due(self):
        a,b,c = chain()
        r = record(c)
        self.assertEqual(r["original_promise"], record(a)["original_promise"])
        self.assertEqual((r["owner"],r["approved_due_on"]),("sarah","2027-01-22"))
        self.assertEqual(r["current_due_delta_days"],7)
        self.assertEqual([x["op"] for x in r["changes"]],["transfer","revise_due"])
        self.assertEqual(c["derived"]["owner_conflicts"],[])
        self.assertEqual(c["derived"]["date_conflicts"],[])
        self.assertEqual(c["periods"][:-1], b["periods"])

    def test_fulfillment_preserves_missed_promise(self):
        _,_,c = chain()
        r=record(c)
        self.assertEqual(r["state"],"fulfilled")
        self.assertEqual(r["fulfillment"]["accepted_on"],"2027-01-23")
        self.assertEqual(r["original_outcome"],"accepted_late")
        self.assertEqual(r["current_due_outcome"],"accepted_late")
        self.assertIn("C1",c["derived"]["original_missed_or_unverified"])
        self.assertEqual(len(r["partial_acceptances"]),1)

    def test_delivered_is_not_accepted(self):
        a,b,c=proposals()
        c["period"]["events"].pop()
        w=cs.extend(c,cs.extend(b,cs.extend(a)))
        self.assertEqual(record(w)["state"],"active")
        self.assertIn("C1",w["derived"]["delivery_unverified"])
        self.assertIn("C1",w["derived"]["partial"])
        self.assertIn("C1",w["derived"]["overdue"])

    def test_partial_is_not_fulfilled(self):
        a,b,c=proposals()
        c["period"]["events"]=c["period"]["events"][:3]
        w=cs.extend(c,cs.extend(b,cs.extend(a)))
        self.assertEqual(record(w)["state"],"active")
        self.assertIn("C1",w["derived"]["partial"])
        self.assertIsNone(record(w)["fulfillment"])

    def test_no_transfer_or_revision_control(self):
        a,b,c=proposals()
        c["period"]["events"]=[]
        w=cs.extend(c,cs.extend(b,cs.extend(a)))
        self.assertEqual(record(w)["owner"],"alex")
        self.assertEqual(record(w)["approved_due_on"],"2027-01-15")
        self.assertIn("C1",w["derived"]["owner_conflicts"])
        self.assertIn("C1",w["derived"]["date_conflicts"])

    def test_authorized_cancel(self):
        a,b,c=proposals()
        c["period"]["events"]=[dict(id="EV-C",on="2027-01-23",op="cancel",evidence=["E6"],
            data=dict(commitment_id="C1",approver="program-lead",approval_evidence="E6",reason="Scope cancelled"))]
        w=cs.extend(c,cs.extend(b,cs.extend(a)))
        self.assertEqual(record(w)["state"],"cancelled")
        self.assertEqual(record(w)["original_outcome"],"cancelled_after_due_unverified")
        self.assertIn("C1",w["derived"]["original_missed_or_unverified"])

    def test_request_can_become_promise(self):
        a,b,_=proposals()
        b["period"]["evidence"].append(dict(id="EX",observed_on="2027-01-16", actor="dev-lead",
                                             source="Fictional EX",summary="I commit to runbook"))
        b["period"]["events"].append(dict(id="EVX",on="2027-01-16",op="promise",evidence=["EX"],
            data=dict(commitment_id="C2",scope_id="runbook",deliverable="Rehearsal runbook",
                      receiver="integration-lead",acceptance_criterion=None,owner="dev-lead",due_on=None,promise_evidence="EX")))
        w=cs.extend(b,cs.extend(a))
        self.assertEqual(record(w,"C2")["state"],"active")
        self.assertIn("C2",w["derived"]["missing_fields"])

    def test_identify_receiver(self):
        a,b,_=proposals()
        a["period"]["events"][0]["data"].update(receiver=None,acceptance_criterion=None)
        b["period"]["evidence"] += [dict(id="EX",observed_on="2027-01-16",actor="program-lead",source="Fictional EX",summary="Approve receiver"),
          dict(id="EY",observed_on="2027-01-16",actor="integration-lead",source="Fictional EY",summary="Acknowledge criterion")]
        b["period"]["events"].append(dict(id="EVX",on="2027-01-16",op="identify_receiver",evidence=["EX","EY"],
            data=dict(commitment_id="C1",receiver="integration-lead",acceptance_criterion="Review spec",approver="program-lead",
                      approval_evidence="EX",acknowledgment_evidence="EY")))
        w=cs.extend(b,cs.extend(a))
        self.assertEqual(record(w)["receiver"],"integration-lead")

    def test_negative_mutations(self):
        a,b,c=proposals(); prior=cs.extend(b,cs.extend(a))
        mutations=[
            ("program change",lambda p:p.update(program_id="OTHER")),
            ("policy change",lambda p:p["policy"].update(id="other")),
            ("duplicate evidence ID",lambda p:p["period"]["evidence"].append(copy.deepcopy(p["period"]["evidence"][0]))),
            ("duplicate source",lambda p:p["period"]["evidence"].append(dict(p["period"]["evidence"][0],id="EX"))),
            ("future evidence",lambda p:p["period"]["evidence"][0].update(observed_on="2027-01-24")),
            ("duplicate event",lambda p:p["period"]["events"].insert(1,copy.deepcopy(p["period"]["events"][0]))),
            ("old event",lambda p:p["period"]["events"][0].update(on="2027-01-16")),
            ("unknown ref",lambda p:p["period"]["events"][0].update(evidence=["MISSING"])),
            ("only prior refs",lambda p:p["period"]["events"][0].update(evidence=["E1"])),
            ("wrong approver",lambda p:p["period"]["events"][0]["data"].update(approver="sarah")),
            ("same approval and ack",lambda p:p["period"]["events"][0]["data"].update(acknowledgment_evidence="E6")),
            ("no acknowledgment cite",lambda p:p["period"]["events"][0].update(evidence=["E6"])),
            ("wrong acknowledgment actor",lambda p:p["period"]["evidence"][1].update(actor="alex")),
            ("missing revision approval",lambda p:p["period"]["events"][1].update(evidence=["E7ACK"])),
            ("wrong receiving actor",lambda p:p["period"]["evidence"][-1].update(actor="sarah")),
            ("future acceptance",lambda p:p["period"]["events"][-1]["data"].update(accepted_on="2027-01-24")),
            ("fulfill using partial evidence",lambda p:p["period"]["events"][-1].update(evidence=["E8"],data=dict(commitment_id="C1",accepted_on="2027-01-21",result="partial",acceptance_evidence="E8"))),
            ("unknown commitment",lambda p:p["period"]["events"][0]["data"].update(commitment_id="MISSING")),
            ("unsupported cancellation",lambda p:p["period"]["events"][0].update(op="cancel",data=dict(commitment_id="C1",approver="sarah",approval_evidence="E6ACK",reason="stop"))),
            ("extra field",lambda p:p["period"]["events"][0]["data"].update(original_owner="sarah")),
            ("future terminal update",lambda p:p["period"]["events"].append(dict(id="EVX",on="2027-01-23",op="no_update",evidence=["E10"],data=dict(commitment_id="C1")))),
        ]
        for name, mut in mutations:
            with self.subTest(name=name):
                p=copy.deepcopy(c);mut(p)
                with self.assertRaises(cs.Invalid):
                    cs.extend(p,prior)
        self.assertEqual(prior,cs.extend(b,cs.extend(a)))

    def test_duplicate_scope_and_unaccepted_request_rejected(self):
        a,b,_=proposals()
        d=copy.deepcopy(a["period"]["events"][0]);d.update(id="EVX");d["data"]["commitment_id"]="C9"
        a["period"]["events"].append(d)
        with self.assertRaisesRegex(cs.Invalid,"scope already tracked"):cs.extend(a)
        a,b,_=proposals()
        b["period"]["events"][0]["data"]["commitment_id"]="C2"
        with self.assertRaisesRegex(cs.Invalid,"not an accepted commitment"):cs.extend(b,cs.extend(a))

    def test_empty_report_and_old_evidence(self):
        a,b,_=proposals()
        d=b["period"]["events"][0]["data"]
        d.update(reported_owner=None,reported_due_on=None,forecast_due_on=None)
        with self.assertRaisesRegex(cs.Invalid,"no_update"):cs.extend(b,cs.extend(a))
        a,b,_=proposals()
        b["period"]["evidence"][0]["observed_on"]="2027-01-08"
        with self.assertRaisesRegex(cs.Invalid,"current-period"):cs.extend(b,cs.extend(a))

    def test_tamper_and_trusted_prefix(self):
        a,b,c=chain()
        forged=copy.deepcopy(c);record(forged)["original_promise"]["owner"]="sarah"
        with self.assertRaises(cs.Invalid):cs.validate(forged,b)
        p,q,r=proposals()
        p["period"]["evidence"][0]["summary"]="Rewritten history"
        rebuilt=cs.extend(r,cs.extend(q,cs.extend(p)))
        cs.validate(rebuilt)
        with self.assertRaisesRegex(cs.Invalid,"trusted prior"):cs.validate(rebuilt,b)

    def test_unattributed_promise_and_missing_criterion(self):
        a,b,c=proposals()
        a["period"]["evidence"][0]["actor"]=None
        with self.assertRaisesRegex(cs.Invalid,"promise lacks"):cs.extend(a)
        a,b,c=proposals()
        a["period"]["events"][0]["data"]["acceptance_criterion"]=None
        c["period"]["events"]=[e for e in c["period"]["events"] if e["op"]!="partial"]
        with self.assertRaisesRegex(cs.Invalid,"missing acceptance criterion"):
            cs.extend(c,cs.extend(b,cs.extend(a)))

    def test_approved_extension_never_cures_original_lateness(self):
        a,b,c=proposals()
        c["period"]["events"][1]["data"]["due_on"]="2027-01-23"
        c["period"]["evidence"][2]["summary"]="Approve revised due Jan 23."
        c["period"]["evidence"][3]["summary"]="Acknowledge due Jan 23."
        w=cs.extend(c,cs.extend(b,cs.extend(a)))
        self.assertEqual(record(w)["original_outcome"],"accepted_late")
        self.assertEqual(record(w)["current_due_outcome"],"accepted_on_time")

    def test_cli_exclusive_and_strict_json(self):
        cmd=[sys.executable,str(SKILL/"scripts"/"commitment_state.py")]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"p.json";out=Path(tmp)/"out.json"
            p.write_text(json.dumps(proposals()[0]))
            args=cmd+["merge",str(p),"--out",str(out)]
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
            data=out.read_bytes()
            self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)
            self.assertEqual(out.read_bytes(),data)
            self.assertEqual(subprocess.run(cmd+["validate",str(out)],capture_output=True).returncode,0)
            for raw in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":"a "quote""}'):
                p.write_text(raw);bad=Path(tmp)/"bad.json"
                self.assertNotEqual(subprocess.run(cmd+["merge",str(p),"--out",str(bad)],capture_output=True).returncode,0)
                self.assertFalse(bad.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
