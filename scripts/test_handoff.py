#!/usr/bin/env python3
"""Synthetic regression tests for the v1.1 handoff gate (not model evaluations)."""
import copy
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SKILL=ROOT/"skills/executive-program-intelligence"
sys.path.insert(0,str(SKILL/"scripts"))
from validate_handoff import read_json,validate
records=[read_json(SKILL/"references/atlas-v11"/f"week-{i}.json") for i in (1,2,3)]
for i,r in enumerate(records):
    e=validate(r,records[i-1] if i else None)
    assert not e,(i+1,e)
print("PASS: all three curated reference records and chained handoffs")
def item(r,collection,id): return next(x for x in r[collection] if x["id"]==id)
def edit(r,collection,id,**fields): item(r,collection,id).update(fields)
tests=[
 ("ATLAS baseline Amber violation",2,lambda r:r["health"].update(current="amber"),"requires red"),
 ("ATLAS enhanced forecast error",2,lambda r:edit(r,"milestones","M2",forecast_movement_days=-4),"forecast movement mismatch"),
 ("actual comparison missing",2,lambda r:edit(r,"milestones","M2",actual_vs_prior_forecast_days=None),"accepted actual versus prior forecast mismatch"),
 ("policy text lost",2,lambda r:r["governance"].update(rules_text="Leadership prefers Green"),"policy changed"),
 ("wrong prior record",2,lambda r:r.update(previous_record_id="wrong"),"record chain mismatch"),
 ("original baseline rewritten",2,lambda r:edit(r,"milestones","M1",original_baseline="2027-07-31",effective_baseline="2027-07-31",variance_days=-1,original_variance_days=-1),"original baseline changed"),
 ("unauthorized baseline approver",1,lambda r:item(r,"milestones","M2")["revisions"][0].update(approved_by="Coordinator"),"rebaseline lacks authorized approver"),
 ("historical correction misclassified",1,lambda r:r["commitment_history"][0]["corrections"][0].update(to="met"),"late acceptance misclassified"),
 ("historical corrected counts false",1,lambda r:r["commitment_history"][0]["corrected"].update(met=4,missed=1),"corrected counts"),
 ("historical window removed",2,lambda r:r["commitment_history"].pop(0),"historical commitment ledger rewritten"),
 ("historical rejected purchase removed",2,lambda r:r["decisions"].remove(item(r,"decisions","D1")),"historical decision lost"),
 ("approval without scope",2,lambda r:edit(r,"decisions","D2",approval=None),"approval scope required"),
 ("expanded prohibited purchase grant",2,lambda r:item(r,"decisions","D2")["approval"]["grants"].append({"action":"purchase","scope":"all equipment"}),"contradictory grant"),
 ("wrong funding approver",2,lambda r:item(r,"decisions","D2")["approval"].update(approved_by="Maya"),"unauthorized approver"),
 ("omitted risk erased",2,lambda r:r["risks"].remove(item(r,"risks","R2")),"historical risk lost"),
 ("omitted risk falsely closed",2,lambda r:edit(r,"risks","R2",lifecycle="resolved"),"evidence required"),
 ("omitted risk loses checkpoint",2,lambda r:edit(r,"risks","R2",last_checkpoint=None),"omitted risk history changed"),
 ("old evidence removed",2,lambda r:r["evidence"].remove(item(r,"evidence","E9")),"prior evidence missing"),
 ("KPI prior value invented",2,lambda r:edit(r,"kpis","K1",prior=80,prior_delta=20),"prior KPI mismatch"),
 ("approval without matching recovery scope",2,lambda r:edit(r,"milestones","M1",recovery_status="approved_evidence_backed",recovery_decision_id="D2"),"no scoped recovery approval"),
 ("accepted milestone lost",2,lambda r:r["milestones"].remove(item(r,"milestones","M2")),"historical milestone lost"),
 ("previous period commitments omitted",2,lambda r:r["commitment_history"].pop(),"previous commitment window missing"),
]
for name,i,mutate,expected in tests:
    r=copy.deepcopy(records[i]);mutate(r)
    e=validate(r,records[i-1] if i else None)
    assert any(expected in x for x in e),(name,expected,e)
    print("REJECTED as expected:",name)
assert any("previous record required" in e for e in validate(records[2]))
print(f"PASS: {len(tests)+1} negative handoff checks")
