#!/usr/bin/env python3
"""Generate deterministic, read-only dependency reconciliation proposals from a local bundle."""
import argparse
import json
from pathlib import Path
from configure_sources import read_json, safe_output
from program_data_integrity import day
from source_adapters import digest, normalize

# Every action describes a request for human evidence/review, not a tracker operation.
ACTIONS = {
    "INVENTORY_INCOMPLETE": "Establish the independent inventory scope and obtain missing evidence.",
    "SOURCE_INCOMPLETE": "Verify source permissions, scope and collection completeness before treating absence as missing.",
    "SOURCE_STALE": "Refresh the source capture and review its current scope.",
    "TRACKING_MISSING": "Verify unmapped items and the independent inventory; if genuinely absent, request a tracking record in an acceptable source.",
    "TRACKING_UNVERIFIED": "Obtain complete fresh evidence; do not propose creating a record based on absence alone.",
    "SUSPECTED_DEPENDENCY_VERIFY": "Ask the relevant teams whether this handoff is required; record dated evidence before confirming or dismissing.",
    "OUTSIDE_EXPECTED_TRACKING_SCOPE": "Review the crosswalk and acceptable sources with the program owner; retain the observed record.",
    "DUPLICATE_DEPENDENCY_IN_SOURCE": "Review the distinct native records and determine whether they represent one or multiple deliverables; do not merge automatically.",
    "NEEDED_BY_MISSING": "Obtain the needed-by date from the independent program plan.",
    "OWNER_CONFLICT": "Ask the accountable parties to agree on ownership; preserve every observed claim.",
    "DATE_CONFLICT": "Ask the accountable parties to reconcile dates against the needed-by date; preserve every observed claim.",
    "ACK_CONFLICT": "Obtain explicit current acknowledgment from the accountable parties; preserve conflicting evidence.",
    "OWNER_MISSING": "Obtain independent, revision-bound accountable-owner evidence; an assignee is not acceptance.",
    "DUE_DATE_MISSING": "Ask for a committed due date and verify the reviewed source field.",
    "DUE_AFTER_NEEDED_BY": "Review the delivery date with the accountable party and program decision-maker.",
    "ACK_NOT_ACCEPTED": "Obtain explicit acknowledgment bound to the observed revision; do not infer acceptance.",
    "RECORD_STALE": "Request current record evidence before making a readiness decision.",
    "RECORD_SOURCE_UNVERIFIED": "Restore complete fresh source coverage before validating the record.",
    "UNMAPPED_TRACKED_DEPENDENCY": "Review the canonical mapping against the independent inventory; do not silently add a dependency.",
    "LINK_REVIEW_REQUIRED": "Review this exact link, direction, target and origin revision; record the disposition with evidence.",
    "UNMAPPED_LINKED_ITEM": "Review the native item against the independent inventory; do not infer a canonical mapping.",
    "LINK_TARGET_NOT_VERIFIED": "Obtain authorized evidence for the link target; do not assume same-project coverage.",
    "ATTESTATION_REVISION_MISMATCH": "Reconfirm owner and acknowledgment against the current revision; earlier attestations remain historical.",
    "MAPPED_ITEM_NOT_RETRIEVED": "Verify coverage and the native ID; do not delete the mapping or infer removal.",
    "LINK_REVIEW_NOT_MATCHED": "Review the historical link disposition against current observations; do not silently carry it forward.",
    "UNMAPPED_OBSERVATION_REVIEW": "Review the observed item against independent expectations; record an explicit mapping only if supported."
}


def reconcile(bundle):
    report = normalize(bundle)
    snap, gate = report["snapshot"], report["integrity_report"]
    receipts = {r["source_id"]: r for r in report["source_receipts"]}
    observations = {(o["source_id"], o["native_id"]): o for o in report["observations"]}
    records = snap["records"]
    as_of = day(snap["as_of"], "as_of")
    fresh = {s["source_id"]: s["coverage"] == "complete" and
             (as_of - day(s["observed_on"], "observed_on")).days <= snap["max_age_days"]
             for s in snap["sources"]}
    expectations = {e["dependency_id"]: e for e in snap["expectations"]}
    dep_rows = []
    for d in gate["dependencies"]:
        eid = d["dependency_id"]
        e = expectations[eid]
        comparisons = []
        observed_sources = {r["source_id"] for r in records if r["dependency_id"] == eid}
        for sid in sorted(set(e["tracking_sources"]) | observed_sources):
            matching = sorted([r for r in records if r["dependency_id"] == eid and r["source_id"] == sid],
                              key=lambda r: r["record_id"])
            claims = [{"native_id": r["record_id"], "revision": observations[(sid, r["record_id"])]["revision"],
                       "owner": r["owner"], "due_on": r["due_on"], "acknowledgment": r["acknowledgment"],
                       "updated_on": r["updated_on"], "evidence_ref": r["evidence_ref"],
                       "mapping_evidence_ref": observations[(sid, r["record_id"])]["mapping_evidence_ref"],
                       "owner_evidence_ref": observations[(sid, r["record_id"])]["owner_evidence_ref"],
                       "ack_evidence_ref": r["ack_evidence_ref"],
                       "attestation_revision": observations[(sid, r["record_id"])]["attestation_revision"]}
                      for r in matching]
            comparisons.append({"source_id": sid, "expected_source": sid in e["tracking_sources"],
                                "coverage": receipts[sid]["coverage"], "fresh_complete": fresh[sid],
                                "status": "outside_expected_scope" if sid not in e["tracking_sources"] else
                                "mapped_record_observed" if claims else
                                "no_mapped_record_in_scope" if fresh[sid] else "unverified",
                                "claims": claims})
        dep_rows.append({**d, "critical": e["critical"], "needed_by": e["needed_by"],
                         "expectation_evidence_ref": e["evidence_ref"], "source_comparison": comparisons})

    proposals = []
    def proposal(code, level, dependency_id, source_id, native_id, refs, detail):
        row = {"code": code, "level": level, "dependency_id": dependency_id, "source_id": source_id,
               "native_id": native_id, "evidence_refs": sorted(set(refs)), "detail": detail,
               "recommended_review": ACTIONS.get(code, "Review the original finding and obtain supporting evidence."),
               "status": "proposed", "external_action_authorized": False}
        proposals.append({"proposal_id": digest(row), **row})

    for f in gate["findings"]:
        proposal(f["code"], f["level"], f["dependency_id"], f["source_id"], None, f["evidence_refs"], f)
    for f in report["intake_findings"]:
        o = observations.get((f["source_id"], f["native_id"]))
        proposal(f["code"], "block", o["mapped_dependency_id"] if o else None, f["source_id"],
                 f["native_id"], [f["evidence_ref"]],
                 {**f, "observed_revision": o["revision"] if o else None})
    # Ordinary unmapped work items are review candidates, not automatically dependencies.
    # They do not introduce a new blocking finding or alter the underlying gate.
    for o in report["observations"]:
        if o["mapped_dependency_id"] is None:
            proposal("UNMAPPED_OBSERVATION_REVIEW", "review", None, o["source_id"], o["native_id"],
                     [o["evidence_ref"]], {"revision": o["revision"], "due_on": o["due_on"]})

    # Stable IDs for identical evidence; collapse exact duplicates only, not competing records.
    distinct = {p["proposal_id"]: p for p in proposals}
    ordered = sorted(distinct.values(), key=lambda p: (p["level"] != "block", p["dependency_id"] or "",
                     p["source_id"] or "", p["native_id"] or "", p["code"], p["proposal_id"]))
    return {"schema_version": "1.0", "program_id": snap["program_id"], "as_of": snap["as_of"],
            "input_sha256": report["input_sha256"], "integrity_input_sha256": gate["input_sha256"],
            "combined_gate": report["combined_gate"], "dependencies": dep_rows,
            "source_coverage": [{"source_id": sid, "coverage": r["coverage"], "fresh_complete": fresh[sid],
                                 "retrieved_count": r["retrieved_count"], "collection_findings": r["collection_findings"],
                                 "capture_sha256": r["capture_sha256"]} for sid, r in sorted(receipts.items())],
            "proposals": ordered, "external_actions_authorized": False, "launch_approval_authorized": False,
            "policy": "At least one acceptable source suffices; no automatic joins, precedence, writes or approvals. "
                      "A proposal is not a resolution. Retain the original bundle and rerun after independently evidenced review."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = reconcile(read_json(args.bundle))
        safe_output(args.out, result)
        print("Local reconciliation report saved. Gate:", result["combined_gate"],
              "| Proposals:", len(result["proposals"]), "| External actions: not authorized")
        return 0 if result["combined_gate"] == "pass" else 1
    except (ValueError, TypeError, KeyError, OSError):
        parser.exit(2, "Invalid bundle or local output; no successful reconciliation report saved.\n")


if __name__ == "__main__":
    raise SystemExit(main())
