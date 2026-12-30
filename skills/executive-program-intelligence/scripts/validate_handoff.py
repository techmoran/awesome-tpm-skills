#!/usr/bin/env python3
"""Fail-closed local handoff gate. Does not authenticate sources or grant authority."""
import argparse
import json
import sys
from datetime import date
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from v1_arithmetic import validate as arithmetic_v1

SCHEMA = Path(__file__).resolve().parents[1] / "references/status-record-v1.1.schema.json"
PROFILE = "conservative-v1"

def read_json(path):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError(f"duplicate key: {key}")
            out[key] = value
        return out
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"invalid JSON number: {value}")))

def delta(a,b):
    return (date.fromisoformat(a)-date.fromisoformat(b)).days if a and b else None

def validate(record, previous=None, *, _local_only=False):
    schema = read_json(SCHEMA)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [f"schema {list(e.absolute_path)}: {e.message}" for e in validator.iter_errors(record)]
    if errors:
        return errors
    if previous is not None:
        pe = list(validator.iter_errors(previous))
        if pe:
            return ["previous record is not valid v1.1 JSON Schema; validate/migrate before handoff"]
        prior_errors=validate(previous, _local_only=True)
        if prior_errors:
            return ["previous record fails local checks: "+e for e in prior_errors]
    def check(ok,msg):
        if not ok: errors.append(msg)
    # Existing v1 arithmetic still applies; negotiate 1.1 only at this gate.
    errors.extend(arithmetic_v1(dict(record, schema_version="1.0")))
    evidence = {e["id"]:e for e in record["evidence"]}
    as_of = record["period"]["as_of"]
    def refs(ids,label,required=False):
        check(not required or bool(ids), f"{label}: evidence required")
        check(set(ids)<=set(evidence),f"{label}: dangling evidence")
    def unique(rows,label,key="id"):
        ids=[row[key] for row in rows]
        check(len(ids)==len(set(ids)),f"{label}: duplicate identifiers")
        return {row[key]:row for row in rows}
    for e in evidence.values():
        check(e["observed_on"] is None or e["observed_on"]<=as_of,f"{e['id']}: future observation")
    gov=record["governance"]
    refs(gov["evidence_ids"],"policy",True)
    check(gov["effective_on"]<=as_of,"policy effective in future")
    authority=unique(gov["authorities"],"authority","action")
    check(gov["health_profile"]==PROFILE,"custom policy requires human review; not accepted by automatic gate")
    def authorized(action,actor):return actor in authority.get(action,{}).get("actors",[])
    decisions=unique(record["decisions"],"decisions")
    milestones=unique(record["milestones"],"milestones")
    risks=unique(record["risks"],"risks")
    kpis=unique(record["kpis"],"kpis")
    for d in decisions.values():
        label=d["id"]; a=d["approval"]
        if d["status"]=="approved":
            check(a is not None,f"{label}: approval scope required")
            if a:
                refs(a["evidence_ids"],label+" approval",True)
                check(a["approved_on"]<=as_of and d["disposition_on"]==a["approved_on"],f"{label}: inconsistent approval date")
                check(bool(a["grants"]),f"{label}: no action grants")
                for g in a["grants"]:
                    check(authorized(g["action"],a["approved_by"]),f"{label}: unauthorized approver for {g['action']}")
                    check(g["action"] not in a["prohibited_actions"],f"{label}: contradictory grant")
        else: check(a is None,f"{label}: non-approved decision has approval grant")
        if d["status"]!="requested":
            check(bool(d["disposition_on"] and d["disposition_on"]<=as_of),f"{label}: missing disposition date")
            refs(d["evidence_ids"],label+" disposition",True)
        else: check(d["disposition_on"] is None,f"{label}: pending decision has disposition date")
    for m in milestones.values():
        label=m["id"]
        check(m["actual_vs_prior_forecast_days"]==(delta(m["actual"],m["prior_forecast"]) if m["accepted"] and m["comparison_comparable"] else None),f"{label}: accepted actual versus prior forecast mismatch")
        check(not m["actual"] or m["actual"]<=as_of,f"{label}: future actual")
        check(not m["accepted"] or bool(m["evidence_ids"]),f"{label}: accepted completion lacks evidence")
        for rev in m["revisions"]:
            check(authorized("rebaseline",rev["approved_by"]),f"{label}: rebaseline lacks authorized approver")
            check(rev["approved_date"]<=as_of,f"{label}: future rebaseline")
        for event in m["owner_history"]:
            refs(event["evidence_ids"],label+" ownership",True)
            check(event["changed_on"]<=as_of,f"{label}: future owner change")
        for a,b in zip(m["owner_history"],m["owner_history"][1:]):
            check(a["new_owner"]==b["old_owner"],f"{label}: ownership history discontinuity")
        if m["owner_history"]:check(m["owner_history"][-1]["new_owner"]==m["owner"],f"{label}: current owner conflicts with history")
        if m["recovery_status"]=="approved_evidence_backed":
            d=decisions.get(m["recovery_decision_id"],{})
            a=d.get("approval") or {}
            check(d.get("status")=="approved" and any(g["action"]=="approve_recovery" and g["scope"]==label for g in a.get("grants",[])),f"{label}: no scoped recovery approval")
        else:check(m["recovery_decision_id"] is None,f"{label}: unapproved recovery references approval")
    for r in risks.values():
        label=r["id"]
        refs(r["closure_evidence_ids"],label+" closure",r["lifecycle"]=="resolved")
        check(r["lifecycle"]=="resolved" or not r["closure_evidence_ids"],f"{label}: closure without resolved state")
        check(not r["last_observed_on"] or r["last_observed_on"]<=as_of,f"{label}: future risk observation")
        check(set(r["affected_ids"])<=set(milestones)|set(kpis),f"{label}: unresolved affected item ID")
    def count_check(c,label):
        vals=[c[k] for k in ("due","met","missed","unknown")]
        if all(v is not None for v in vals):
            check(vals[0]==sum(vals[1:]),f"{label}: counts do not reconcile")
    def counts(c):return {k:c[k] for k in ("due","met","missed","unknown")}
    count_check(record["commitments"],"current commitments")
    history={}
    for h in record["commitment_history"]:
        key=(h["window_start"],h["window_end"]); label="history "+str(key)
        check(key not in history,label+": duplicate period")
        history[key]=h
        check(key[0]<=key[1]<record["period"]["start"],label+": invalid historical window")
        refs(h["evidence_ids"],label,True)
        count_check(h["reported"],label+" reported");count_check(h["corrected"],label+" corrected")
        totals=dict(h["reported"])
        unique(h["corrections"],label+" corrections")
        for c in h["corrections"]:
            refs(c["evidence_ids"],label+" correction",True)
            check(c["from"]!=c["to"],label+": no-op correction")
            check(key[1]<c["recorded_on"]<=as_of,label+": invalid correction date")
            frm,to,n=c["from"],c["to"],c["count"]
            if c["accepted_on"]:
                check(bool(c["commitment_due"]) and key[0]<=c["commitment_due"]<=key[1] and c["accepted_on"]<=c["recorded_on"],label+": acceptance provenance/date invalid")
                if c["commitment_due"]:
                    check(to==("met" if c["accepted_on"]<=c["commitment_due"] else "missed"),label+": late acceptance misclassified")
            if totals[frm] is None or totals[to] is None:
                errors.append(label+": cannot correct unknown aggregate counts without reconciliation")
            else:
                totals[frm]-=n; totals[to]+=n
                check(totals[frm]>=0,label+": correction exceeds original count")
        check(totals==h["corrected"],label+": corrected counts do not match ledger")
    c=record["commitments"]
    check((c["window_start"],c["window_end"])==(record["period"]["start"],record["period"]["end"]),"current commitments window mismatch")
    # Conservative profile is intentionally explicit; not a universal policy interpreter.
    red=any(m["materiality"]=="material" and (m["variance_days"] or 0)>0 and m["recovery_status"]!="approved_evidence_backed" for m in milestones.values())
    red=red or any(r["kind"]=="issue" and r["lifecycle"]=="open" and r["materiality"] in ("critical","high") for r in risks.values())
    exposure=any(r["lifecycle"]!="resolved" and r["materiality"] in ("critical","high","unknown") for r in risks.values()) or any((m["variance_days"] or 0)>0 and m["materiality"]!="nonmaterial" for m in milestones.values())
    if red: check(record["health"]["current"]=="red","health policy: material miss/open issue requires red")
    elif exposure:check(record["health"]["current"]!="green","health policy: unresolved material exposure prohibits green")
    if record["health"]["current"]=="green":
        check(bool(record["health"]["evidence_ids"]) and bool(milestones) and all(m["materiality"]!="unknown" and m["variance_days"] is not None for m in milestones.values()),"health policy: insufficient milestone evidence for green")
    if previous is None:
        if not _local_only:
            check(record["previous_record_id"] is None,"previous record required for transition validation")
            check(not record["commitment_history"],"initial record cannot claim unlinked commitment history")
    else:
        check(record["previous_record_id"]==previous["record_id"] and record["program_id"]==previous["program_id"] and record["record_id"]!=previous["record_id"],"record chain mismatch")
        check(previous["period"]["end"]<record["period"]["start"],"overlapping or reversed period")
        # v1.1 intentionally blocks policy replacement pending separate human review.
        check(gov==previous["governance"],"policy changed; independently review and establish a new trusted policy chain")
        if record["health"]["comparable"]:check(record["health"]["previous"]==previous["health"]["current"],"prior health mismatch")
        for pe in previous["evidence"]:
            ne=evidence.get(pe["id"])
            check(ne is not None and ne["observed_on"]==pe["observed_on"],f"{pe['id']}: prior evidence missing or observation date changed")
        for pm in previous["milestones"]:
            m=milestones.get(pm["id"])
            if not m:errors.append(f"{pm['id']}: historical milestone lost");continue
            check(m["original_baseline"]==pm["original_baseline"],f"{m['id']}: original baseline changed")
            if m["materiality"]!=pm["materiality"]:
                check(any(evidence.get(eid,{}).get("observed_on") and evidence[eid]["observed_on"]>previous["period"]["as_of"] for eid in m["evidence_ids"]),f"{m['id']}: changed materiality lacks fresh evidence")
            check(m["revisions"][:len(pm["revisions"])]==pm["revisions"],f"{m['id']}: approval history rewritten")
            check(m["owner_history"][:len(pm["owner_history"])]==pm["owner_history"],f"{m['id']}: owner history rewritten")
            if m["owner"]!=pm["owner"]:
                check(len(m["owner_history"])>len(pm["owner_history"]) and m["owner_history"][len(pm["owner_history"])]["old_owner"]==pm["owner"],f"{m['id']}: owner transfer lacks continuity")
            if m["comparison_comparable"]:check(m["prior_forecast"]==pm["forecast"],f"{m['id']}: prior forecast mismatch")
            if pm["accepted"]:check(m["accepted"] and m["actual"]==pm["actual"],f"{m['id']}: accepted actual lost")
        for pk in previous["kpis"]:
            k=kpis.get(pk["id"])
            if k is None:check(any(c["item_id"]==pk["id"] and c["category"]=="not_reported" for c in record["changes"]),f"{pk['id']}: omitted KPI not recorded")
            if k and k["comparison_comparable"]:
                check(k["prior"]==pk["actual"],f"{k['id']}: prior KPI mismatch")
                check(k["unit"]==pk["unit"],f"{k['id']}: comparable KPI units changed")
        for pd in previous["decisions"]:
            d=decisions.get(pd["id"])
            if not d:errors.append(f"{pd['id']}: historical decision lost");continue
            if pd["status"] in ("approved","rejected"):
                check(d["status"]==pd["status"] and d["approval"]==pd["approval"] and d["disposition_on"]==pd["disposition_on"],f"{d['id']}: terminal decision rewritten")
        for pr in previous["risks"]:
            r=risks.get(pr["id"])
            if not r:errors.append(f"{pr['id']}: historical risk lost");continue
            if r["lifecycle"]=="not_reported":
                check(r["last_observed_on"]==pr["last_observed_on"] and r["last_checkpoint"]==pr["last_checkpoint"],f"{r['id']}: omitted risk history changed")
            if r["lifecycle"]=="resolved" and pr["lifecycle"]!="resolved":
                check(any(evidence.get(eid,{}).get("observed_on") and evidence[eid]["observed_on"]>previous["period"]["as_of"] for eid in r["closure_evidence_ids"]),f"{r['id']}: new closure lacks fresh dated evidence")
            if pr["lifecycle"]=="resolved":check(r["lifecycle"]=="resolved" and r["closure_evidence_ids"]==pr["closure_evidence_ids"],f"{r['id']}: resolved risk history rewritten")
        for ph in previous["commitment_history"]:
            h=history.get((ph["window_start"],ph["window_end"]))
            check(h is not None and h["reported"]==ph["reported"] and h["corrections"][:len(ph["corrections"])]==ph["corrections"],"historical commitment ledger rewritten or lost")
        pc=previous["commitments"];h=history.get((pc["window_start"],pc["window_end"]))
        check(h is not None and h["reported"]==counts(pc),"previous commitment window missing or modified")
    return errors

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("record");p.add_argument("--previous")
    args=p.parse_args()
    try:
        r=read_json(args.record); prev=read_json(args.previous) if args.previous else None
        errors=validate(r,prev)
    except (OSError,ValueError,KeyError,TypeError) as e:errors=[str(e)]
    if errors:
        print("REJECTED — do not hand off")
        for e in errors:print("- "+e)
        return 1
    print("PASS — record structure and supported invariants; not source authentication or authority to act")
    return 0

if __name__=="__main__":sys.exit(main())
