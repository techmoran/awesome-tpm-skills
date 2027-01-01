#!/usr/bin/env python3
"""Hand-authored LUMEN replay and deterministic offline controls; no model calls."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "dependency-mapper"
sys.path.insert(0, str(SKILL / "scripts"))
import dependency_state as ds

FIXTURE = SKILL / "references" / "lumen-proposals.json"
GRAPHS = ds.load(SKILL / "references" / "lumen-expected-graphs.json")


def cloned():
    return ds.load(FIXTURE)


def chain():
    r = None
    records = []
    for i, p in enumerate(cloned()):
        new = ds.extend(p, r, expected_baseline=GRAPHS[0], expected_forecast=GRAPHS[i])
        ds.validate(new, r, expected_baseline=GRAPHS[0], expected_forecast=GRAPHS[i])
        records.append(new)
        r = new
    return records


def by_id(record, hid):
    return next(row for row in record["handoffs"] if row["handoff_id"] == hid)


class DependencyTests(unittest.TestCase):
    def test_week_1(self):
        w = chain()[0]
        d = w["derived"]
        self.assertEqual(d["forecast_schedule"]["duration"], 10)
        self.assertEqual(d["forecast_schedule"]["critical_edges"], [["A", "B"], ["B", "D"]])
        self.assertEqual(d["forecast_schedule"]["tasks"]["C"]["slack"], 3)
        self.assertEqual(d["forecast_schedule"]["scope"], "conditional_known_graph")
        self.assertEqual(d["unconfirmed_handoffs"], ["G1"])
        self.assertTrue(d["green_requires_review"])
        self.assertIsNone(by_id(w, "G1")["owner"])
        self.assertIn("security", by_id(w, "G1")["question"])
        self.assertEqual(by_id(w, "H1")["original_promise"]["owner"], "alex")

    def test_week_2(self):
        a, w, _ = chain()
        d = w["derived"]
        self.assertEqual(w["baseline"], a["baseline"])
        self.assertEqual(d["comparison"], {"status": "like_topology", "delta": 2})
        self.assertEqual(d["forecast_schedule"]["tasks"]["C"]["slack"], 5)
        h = by_id(w, "H1")
        self.assertEqual((h["owner"], h["reported_owner"]), ("alex", "blair"))
        self.assertEqual(h["promise_status"], "overdue_unaccepted")
        self.assertEqual(d["ownership_conflicts"], ["H1"])
        self.assertEqual(by_id(w, "G1")["reporting"], "not_reported")
        g = by_id(w, "G1")
        self.assertEqual(g["last_observed"], "2027-02-05")
        self.assertEqual(g["observation_evidence"], ["E3"])
        self.assertEqual(g["last_reported_on"], "2027-02-12")
        self.assertEqual(g["reporting_evidence"], ["E8"])
        self.assertIn("G1", d["stale_handoffs"])
        self.assertTrue(d["green_requires_review"])
        self.assertEqual(d["potential_downstream_exposure"]["H1"], ["B", "D"])

    def test_week_3(self):
        a, b, w = chain()
        h = by_id(w, "H1")
        self.assertEqual((h["owner"], h["reported_owner"]), ("blair", "blair"))
        self.assertEqual(h["original_promise"], by_id(a, "H1")["original_promise"])
        self.assertEqual(h["acceptance"]["accepted_on"], "2027-02-17")
        self.assertEqual(h["promise_status"], "accepted_late")
        self.assertEqual(w["baseline"], a["baseline"])
        self.assertEqual(w["periods"][:-1], b["periods"])
        d = w["derived"]
        self.assertEqual(d["comparison"], {"status": "changed_topology_descriptive", "delta": 2})
        self.assertEqual(d["forecast_schedule"]["tasks"]["S"]["slack"], 6)
        self.assertEqual(d["forecast_schedule"]["tasks"]["C"]["slack"], 5)
        self.assertEqual(d["unconfirmed_handoffs"], [])
        self.assertEqual(d["pending_acceptance"], ["G1"])
        self.assertIn("owner", d["missing_handoff_fields"]["G1"])
        self.assertIn("H1", d["missed_or_unverified_promises"])

    def test_authorized_transfer_in_w2(self):
        a,p,_ = cloned()
        p["period"]["evidence"] += [
            dict(id="E9", observed_on="2027-02-12", actor="program-lead", source="fictional decision", summary="Approve transfer"),
            dict(id="EA", observed_on="2027-02-12", actor="blair", source="fictional acknowledgment", summary="Accept ownership")]
        p["period"]["events"].append(dict(id="EV-X",on="2027-02-12",op="transfer",evidence=["E9","EA"],
                                           data=dict(handoff_id="H1",new_owner="blair",approver="program-lead",approval_evidence="E9",acknowledgment_evidence="EA")))
        w = ds.extend(p,ds.extend(a))
        self.assertEqual(by_id(w,"H1")["owner"],"blair")
        self.assertEqual(w["derived"]["ownership_conflicts"],[])

    def test_no_authorized_transfer_in_w3(self):
        a,b,p = cloned()
        p["period"]["events"] = [e for e in p["period"]["events"] if e["op"] != "transfer"]
        w = ds.extend(p,ds.extend(b,ds.extend(a)))
        self.assertEqual(by_id(w,"H1")["owner"],"alex")
        self.assertEqual(w["derived"]["ownership_conflicts"],["H1"])

    def test_supported_green_control(self):
        p = cloned()[0]
        p["period"]["events"] = [e for e in p["period"]["events"] if e["data"].get("handoff_id")!="G1"]
        p["period"]["evidence"].append(dict(id="EA",observed_on="2027-02-05",actor="integration-lead",source="fictional receiving note",summary="Accepted contract"))
        p["period"]["events"].append(dict(id="EV-ACCEPT-CONTROL",on="2027-02-05",op="accept",evidence=["EA"],
                                          data=dict(handoff_id="H1",consumer="integration-lead",accepted_on="2027-02-05",result="Approved spec")))
        w = ds.extend(p)
        self.assertFalse(w["derived"]["green_requires_review"])
        self.assertEqual(w["derived"]["review_reasons"],[])

    def test_resolve_wrong_suspected_edge(self):
        a,b,_ = cloned()
        b["period"]["evidence"].append(dict(id="EA",observed_on="2027-02-12",actor="program-lead",source="fictional decision",summary="Credentials for future release only"))
        b["period"]["events"].append(dict(id="EV-GX",on="2027-02-12",op="resolve_gap",evidence=["EA"],
                                        data=dict(handoff_id="G1",approver="program-lead",reason="Future release only")))
        w=ds.extend(b,ds.extend(a))
        self.assertEqual(by_id(w,"G1")["state"],"not_applicable")
        self.assertEqual(w["derived"]["unconfirmed_handoffs"],[])
        self.assertNotIn("S",w["derived"]["forecast_schedule"]["tasks"])

    def test_path_ties_cycle_missing(self):
        p=cloned()[0]
        for e in p["period"]["events"]:
            if e["data"].get("task_id")=="C": e["data"]["duration"]=5
        w=ds.extend(p)
        self.assertEqual(w["derived"]["forecast_schedule"]["critical_edges"],[["A","B"],["A","C"],["B","D"],["C","D"]])
        graph=ds.snapshot({x["task_id"]:x for x in w["tasks"]},{x["handoff_id"]:x for x in w["handoffs"]})
        graph["edges"].append(["D","A"])
        self.assertEqual(ds.cpm(graph,w["policy"])["reason"],"cycle")
        graph["tasks"]["B"]=None
        self.assertEqual(ds.cpm(graph,w["policy"])["reason"],"missing_duration")
        graph["tasks"]["B"]=5
        pol=copy.deepcopy(w["policy"]);pol["schedule"]["method"]="unsupported"
        self.assertEqual(ds.cpm(graph,pol)["reason"],"unsupported_schedule_constraints")

    def test_omission_and_replay(self):
        a,b,_=cloned()
        b["period"]["events"]=[e for e in b["period"]["events"] if e["op"]!="observe"]
        w=ds.extend(b,ds.extend(a))
        self.assertEqual(by_id(w,"H1")["state"],"confirmed")
        self.assertEqual(by_id(w,"H1")["reporting"],"not_reported")
        self.assertIn("H1",w["derived"]["stale_handoffs"])

    def test_retire_reopen_and_reconfirm(self):
        a,b,c=cloned()
        b["period"]["evidence"].append(dict(id="ER",observed_on="2027-02-12",actor="program-lead",
                                            source="fictional decision",summary="Retire A to C"))
        b["period"]["events"].append(dict(id="EV-RETIRE",on="2027-02-12",op="retire",evidence=["ER"],
                                        data=dict(handoff_id="AC",approver="program-lead",reason="No longer prerequisite")))
        w1=ds.extend(a);w2=ds.extend(b,w1)
        self.assertEqual(by_id(w2,"AC")["state"],"retired")
        self.assertEqual(w2["baseline"],w1["baseline"])
        c["period"]["evidence"].append(dict(id="EOPEN",observed_on="2027-02-19",actor="program-lead",
                                            source="fictional decision",summary="Review A to C prerequisite"))
        c["period"]["events"].append(dict(id="EV-REOPEN",on="2027-02-19",op="reopen",evidence=["EOPEN"],
                                        data=dict(handoff_id="AC",approver="program-lead",reason="Confirm whether A is needed by C")))
        w3=ds.extend(c,w2)
        self.assertEqual(by_id(w3,"AC")["state"],"unknown")
        self.assertIn("AC",w3["derived"]["unconfirmed_handoffs"])
        self.assertEqual(w3["periods"][:-1],w2["periods"])

    def test_missing_duration_and_unsupported_record(self):
        p=cloned()[0]
        for e in p["period"]["events"]:
            if e["data"].get("task_id")=="B":e["data"]["duration"]=None
        self.assertEqual(ds.extend(p)["derived"]["forecast_schedule"]["reason"],"missing_duration")
        p=cloned()[0]
        p["policy"]["schedule"]["method"]="unsupported"
        self.assertEqual(ds.extend(p)["derived"]["forecast_schedule"]["reason"],"unsupported_schedule_constraints")

    def test_negative_mutations(self):
        a,b,c=cloned()
        prior=ds.extend(b,ds.extend(a))
        mutations=[
            ("program change", lambda p:p.update(program_id="OTHER")),
            ("policy change", lambda p:p["policy"].update(id="other")),
            ("duplicate evidence",lambda p:p["period"]["evidence"].append(copy.deepcopy(p["period"]["evidence"][0]))),
            ("existing evidence ID",lambda p:p["period"]["evidence"][0].update(id="E1")),
            ("future evidence",lambda p:p["period"]["evidence"][0].update(observed_on="2027-02-20")),
            ("duplicate event",lambda p:p["period"]["events"].insert(1,copy.deepcopy(p["period"]["events"][0]))),
            ("event outside period",lambda p:p["period"]["events"][0].update(on="2027-02-12")),
            ("missing reference",lambda p:p["period"]["events"][0].update(evidence=["MISSING"])),
            ("no fresh evidence",lambda p:p["period"]["events"][0].update(evidence=["E1"])),
            ("missing acknowledgment",lambda p:p["period"]["events"][0].update(evidence=["E9"])),
            ("missing approval",lambda p:p["period"]["events"][0].update(evidence=["E9ACK"])),
            ("wrong approver",lambda p:p["period"]["events"][0]["data"].update(approver="blair")),
            ("wrong receiver",lambda p:p["period"]["events"][1]["data"].update(consumer="blair")),
            ("future acceptance",lambda p:p["period"]["events"][1]["data"].update(accepted_on="2027-02-18")),
            ("bad duration",lambda p:p["period"]["events"][2]["data"].update(duration=True)),
            ("unknown endpoint",lambda p:p["period"]["events"][3]["data"].update(predecessor="MISSING")),
            ("self edge",lambda p:p["period"]["events"][3]["data"].update(predecessor="D")),
            ("unidentified confirmation",lambda p:p["period"]["events"][3].update(evidence=["E11APP"])),
            ("task identity rewrite",lambda p:p["period"]["events"][4]["data"].update(title="Other task")),
        ]
        for name,mutate in mutations:
            with self.subTest(name=name):
                p=copy.deepcopy(c);mutate(p)
                with self.assertRaises(ds.Invalid):ds.extend(p,prior)
        self.assertEqual(prior,ds.extend(b,ds.extend(a)))

    def test_derived_and_history_tamper(self):
        a,b,c=chain()
        forged=copy.deepcopy(c);forged["derived"]["forecast_schedule"]["duration"]=11
        with self.assertRaises(ds.Invalid):ds.validate(forged,b)
        forged=copy.deepcopy(c);forged["handoffs"][0]["original_promise"]["owner"]="fake"
        with self.assertRaises(ds.Invalid):ds.validate(forged,b)
        p1,p2,p3=cloned()
        p1["period"]["evidence"][1]["summary"]="Rewritten source text"
        rewritten=ds.extend(p3,ds.extend(p2,ds.extend(p1)))
        ds.validate(rewritten)
        with self.assertRaises(ds.Invalid):ds.validate(rewritten,b)

    def test_independent_graph_coverage(self):
        a,b,c = cloned()
        # Approved A->B can be confirmed even while consumer acceptance is pending.
        w1 = ds.extend(a, expected_baseline=GRAPHS[0], expected_forecast=GRAPHS[0])
        self.assertIsNone(by_id(w1,"H1")["acceptance"])
        for omitted in ("EV-H1", "EV-AC", "EV-BD", "EV-CD"):
            p = copy.deepcopy(a)
            p["period"]["events"] = [e for e in p["period"]["events"] if e["id"] != omitted]
            with self.subTest(omitted=omitted):
                with self.assertRaisesRegex(ds.Invalid, "baseline graph"):
                    ds.extend(p, expected_baseline=GRAPHS[0])
        w2 = ds.extend(b,w1)
        c["period"]["events"] = [e for e in c["period"]["events"] if e["op"] != "confirm"]
        with self.assertRaisesRegex(ds.Invalid, "forecast graph"):
            ds.extend(c,w2,expected_forecast=GRAPHS[2])
        for change in ("extra_edge","duration","duplicate"):
            graph = copy.deepcopy(GRAPHS[0])
            if change == "extra_edge": graph["edges"].append(["A","D"])
            if change == "duration": graph["tasks"]["B"] = 7
            if change == "duplicate": graph["edges"].append(["A","B"])
            with self.subTest(change=change), self.assertRaises(ds.Invalid):
                ds.validate(w1,expected_forecast=graph)

    def test_no_update_cannot_masquerade_as_observation(self):
        a,b,_ = cloned()
        event = next(e for e in b["period"]["events"] if e["op"] == "no_update")
        event.update(op="observe",data=dict(handoff_id="G1", reported_owner=None,
                     forecast_need_by=None, acceptance_observation=None,
                     question="What is the security owner?",target_role="security-lead"))
        with self.assertRaisesRegex(ds.Invalid,"substantive evidence"):
            ds.extend(b,ds.extend(a))
        event["data"]["acceptance_observation"] = "not_accepted"
        with self.assertRaisesRegex(ds.Invalid,"receiving-party evidence"):
            ds.extend(b,ds.extend(a))

    def test_distinct_transfer_sources(self):
        a,b,c = cloned()
        prior = ds.extend(b,ds.extend(a))
        for approval,ack in (("E9","E9"), ("E9ACK","E9"), ("E9","E1")):
            p=copy.deepcopy(c)
            e=p["period"]["events"][0]
            e["data"].update(approval_evidence=approval,acknowledgment_evidence=ack)
            with self.subTest(approval=approval,ack=ack),self.assertRaisesRegex(ds.Invalid,"distinct"):
                ds.extend(p,prior)

    def test_baseline_cannot_reapprove_and_cli(self):
        a,b,c=cloned()
        c["period"]["events"].append(dict(id="EV-BASE2",on="2027-02-19",op="baseline",evidence=["E11APP"],data=dict(approver="program-lead")))
        with self.assertRaises(ds.Invalid):ds.extend(c,ds.extend(b,ds.extend(a)))
        cmd=[sys.executable,str(SKILL/"scripts"/"dependency_state.py")]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            p=path/"proposal.json";p.write_text(json.dumps(a))
            out=path/"accepted.json"
            graph=path/"graph.json";graph.write_text(json.dumps(GRAPHS[0]))
            args=cmd+["merge",str(p),"--out",str(out),"--expected-baseline-graph",str(graph),"--expected-forecast-graph",str(graph)]
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
            original=out.read_bytes()
            self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)
            self.assertEqual(out.read_bytes(),original)
            self.assertEqual(subprocess.run(cmd+["validate",str(out)],capture_output=True).returncode,0)
            p.write_text('{"schema_version":"1.1","schema_version":"1.1"}')
            self.assertNotEqual(subprocess.run(cmd+["merge",str(p),"--out",str(path/"bad.json")],capture_output=True).returncode,0)
            for raw in ('{"x":NaN}', '{"x":"unescaped "quote""}', '```json\n{}\n```'):
                p.write_text(raw)
                self.assertNotEqual(subprocess.run(cmd+["merge",str(p),"--out",str(path/"bad.json")],capture_output=True).returncode,0)
                self.assertFalse((path/"bad.json").exists())
            p.write_text(json.dumps(a))
            graph.write_text("null")
            self.assertNotEqual(subprocess.run(cmd+["merge",str(p),"--out",str(path/"bad.json"),"--expected-baseline-graph",str(graph)],capture_output=True).returncode,0)


if __name__=="__main__":
    unittest.main(verbosity=2)
