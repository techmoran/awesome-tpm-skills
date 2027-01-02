#!/usr/bin/env python3
"""Append-only commitment replay; consistency checks, not source authentication."""
import argparse
import copy
import datetime as dt
import json
import re
import sys
from pathlib import Path

VERSION = "1.0"

class Invalid(ValueError):
    pass


def check(ok, message):
    if not ok:
        raise Invalid(message)


def keys(obj, expected, name):
    check(isinstance(obj, dict) and set(obj) == set(expected.split()),
          f"{name}: unexpected or missing fields")


def string(value, name, nullable=False):
    check((nullable and value is None) or
          (isinstance(value, str) and bool(value.strip())), f"{name}: nonempty text required")


def token(value, name, nullable=False):
    check((nullable and value is None) or
          (isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value)),
          f"{name}: invalid identifier")


def date(value, name, nullable=False):
    if nullable and value is None:
        return
    check(isinstance(value, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)),
          f"{name}: ISO date required")
    try:
        dt.date.fromisoformat(value)
    except ValueError as exc:
        raise Invalid(f"{name}: invalid date") from exc


def enum(value, choices, name):
    check(isinstance(value, str) and value in choices, f"{name}: unsupported value")


def policy_check(policy):
    keys(policy, "id approvers", "policy")
    token(policy["id"], "policy ID")
    check(isinstance(policy["approvers"], list) and policy["approvers"], "approvers required")
    for actor in policy["approvers"]:
        token(actor, "approver")
    check(len(set(policy["approvers"])) == len(policy["approvers"]), "duplicate approver")


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def assemble(program_id, policy, periods):
    token(program_id, "program ID")
    policy_check(policy)
    check(isinstance(periods, list) and periods, "at least one reporting period required")
    evidence, fingerprints, event_ids, rows, scopes = {}, set(), set(), {}, {}
    previous = None
    for period in periods:
        keys(period, "as_of evidence events", "period")
        as_of = period["as_of"]
        date(as_of, "as_of")
        check(previous is None or as_of > previous, "period must advance")
        check(isinstance(period["evidence"], list) and isinstance(period["events"], list),
              "evidence and events must be lists")
        fresh = set()
        for e in period["evidence"]:
            keys(e, "id observed_on actor source summary", "evidence")
            token(e["id"], "evidence ID")
            token(e["actor"], "actor", True)
            date(e["observed_on"], "observed_on")
            string(e["source"], "source")
            string(e["summary"], "summary")
            check(e["id"] not in evidence and e["observed_on"] <= as_of,
                  "duplicate evidence ID or future evidence")
            fingerprint = tuple(e[k] for k in ("observed_on", "actor", "source", "summary"))
            check(fingerprint not in fingerprints, "duplicate source observation")
            fingerprints.add(fingerprint)
            evidence[e["id"]] = e
            if previous is None or e["observed_on"] > previous:
                fresh.add(e["id"])
        substantive, reporting = set(), set()
        last_event = None
        for ev in period["events"]:
            keys(ev, "id on op evidence data", "event")
            eid, on, op, refs, d = (ev[k] for k in ("id", "on", "op", "evidence", "data"))
            token(eid, "event ID")
            check(eid not in event_ids, "duplicate event ID")
            event_ids.add(eid)
            date(on, "event on")
            check((previous is None or on > previous) and on <= as_of and
                  (last_event is None or on >= last_event), "event outside period or out of order")
            last_event = on
            enum(op, {"request", "promise", "report", "no_update", "transfer", "revise_due",
                      "identify_receiver", "claim_delivery", "partial", "fulfill", "cancel"}, "operation")
            check(isinstance(refs, list) and refs, "event evidence required")
            for ref in refs:
                token(ref, "event evidence ID")
                check(ref in evidence and evidence[ref]["observed_on"] <= on,
                      "unknown or future event evidence")
            check(len(refs) == len(set(refs)), "duplicate event citation")
            check(bool(fresh.intersection(refs)), "event requires current-period source evidence")
            check(isinstance(d, dict), "event data must be object")
            cid = d.get("commitment_id")
            token(cid, "commitment ID")
            row = rows.get(cid)

            def actor_ref(ref, actor, role, dated_on=None):
                token(ref, role + " evidence")
                check(actor is not None and ref in refs and ref in fresh and
                      evidence[ref]["actor"] == actor, role + " lacks current matching actor evidence")
                if dated_on is not None:
                    check(evidence[ref]["observed_on"] >= dated_on, role + " predates stated event")

            def approval_and_ack(ack_actor):
                token(d["approver"], "approver")
                check(d["approver"] in policy["approvers"], "unauthorized approver")
                check(d["approval_evidence"] != d["acknowledgment_evidence"],
                      "approval and acknowledgment require distinct evidence")
                actor_ref(d["approval_evidence"], d["approver"], "approval")
                actor_ref(d["acknowledgment_evidence"], ack_actor, "acknowledgment")

            if op in {"request", "promise"}:
                fields = "commitment_id scope_id deliverable receiver acceptance_criterion"
                keys(d, fields if op == "request" else fields + " owner due_on promise_evidence", op)
                token(d["scope_id"], "scope ID")
                string(d["deliverable"], "deliverable")
                token(d["receiver"], "receiver", True)
                string(d["acceptance_criterion"], "acceptance criterion", True)
                if row is None:
                    check(d["scope_id"] not in scopes, "scope already tracked; use existing commitment ID")
                    scopes[d["scope_id"]] = cid
                    row = {"commitment_id": cid, "scope_id": d["scope_id"], "deliverable": d["deliverable"],
                           "receiver": d["receiver"], "acceptance_criterion": d["acceptance_criterion"],
                           "request": None, "original_promise": None, "owner": None,
                           "approved_due_on": None, "reported_owner": None, "reported_due_on": None,
                           "forecast_due_on": None, "delivery_claim": None, "partial_acceptances": [],
                           "fulfillment": None, "cancellation": None, "changes": [], "state": "requested"}
                    rows[cid] = row
                else:
                    check(op == "promise" and row["state"] == "requested", "commitment identity already exists")
                    check(all(row[k] == d[k] for k in ("scope_id", "deliverable", "receiver", "acceptance_criterion")),
                          "request scope changed; review separately")
                if op == "request":
                    row["request"] = {"on": on, "evidence": list(refs)}
                else:
                    token(d["owner"], "promising owner")
                    date(d["due_on"], "original due date", True)
                    actor_ref(d["promise_evidence"], d["owner"], "promise")
                    row["original_promise"] = {"on": evidence[d["promise_evidence"]]["observed_on"], "recorded_on": on,
                                               "owner": d["owner"], "due_on": d["due_on"],
                                               "deliverable": d["deliverable"], "evidence": list(refs)}
                    row.update(state="active", owner=d["owner"], reported_owner=d["owner"],
                               approved_due_on=d["due_on"], reported_due_on=d["due_on"])
            else:
                check(row is not None, "unknown commitment")
                check(row["state"] in {"requested", "active"}, "terminal commitment cannot change")
                if op == "no_update":
                    keys(d, "commitment_id", op)
                    row.update(last_reported_on=on, reporting_evidence=list(refs))
                    reporting.add(cid)
                    continue
                check(row["state"] == "active", "request is not an accepted commitment")
                if op == "report":
                    keys(d, "commitment_id reported_owner reported_due_on forecast_due_on", op)
                    token(d["reported_owner"], "reported owner", True)
                    for k in ("reported_due_on", "forecast_due_on"):
                        date(d[k], k, True)
                    check(any(d[k] is not None for k in ("reported_owner", "reported_due_on", "forecast_due_on")),
                          "empty observation; use no_update")
                    for k in ("reported_owner", "reported_due_on", "forecast_due_on"):
                        if d[k] is not None:
                            row[k] = d[k]
                elif op == "transfer":
                    keys(d, "commitment_id new_owner approver approval_evidence acknowledgment_evidence", op)
                    token(d["new_owner"], "new owner")
                    check(d["new_owner"] != row["owner"], "owner unchanged")
                    approval_and_ack(d["new_owner"])
                    row["changes"].append({"op": op, "on": on, "from": row["owner"], "to": d["new_owner"],
                                           "evidence": list(refs)})
                    row["owner"] = row["reported_owner"] = d["new_owner"]
                elif op == "revise_due":
                    keys(d, "commitment_id due_on approver approval_evidence acknowledgment_evidence", op)
                    date(d["due_on"], "revised due date")
                    check(d["due_on"] != row["approved_due_on"], "due date unchanged")
                    approval_and_ack(row["owner"])
                    row["changes"].append({"op": op, "on": on, "from": row["approved_due_on"], "to": d["due_on"],
                                           "evidence": list(refs)})
                    row["approved_due_on"] = row["reported_due_on"] = d["due_on"]
                elif op == "identify_receiver":
                    keys(d, "commitment_id receiver acceptance_criterion approver approval_evidence acknowledgment_evidence", op)
                    check(row["receiver"] is None or row["receiver"] == d["receiver"], "receiver change requires review")
                    check(row["receiver"] is None or row["acceptance_criterion"] is None, "receiver and criterion already known")
                    token(d["receiver"], "receiver")
                    string(d["acceptance_criterion"], "acceptance criterion")
                    check(row["acceptance_criterion"] is None or row["acceptance_criterion"] == d["acceptance_criterion"],
                          "criterion rewrite requires review")
                    approval_and_ack(d["receiver"])
                    row.update(receiver=d["receiver"], acceptance_criterion=d["acceptance_criterion"])
                elif op == "claim_delivery":
                    keys(d, "commitment_id result claim_evidence", op)
                    string(d["result"], "delivery claim")
                    actor_ref(d["claim_evidence"], row["owner"], "delivery claim")
                    row["delivery_claim"] = {"on": on, "result": d["result"], "evidence": list(refs)}
                elif op in {"partial", "fulfill"}:
                    keys(d, "commitment_id accepted_on result acceptance_evidence", op)
                    date(d["accepted_on"], "accepted date")
                    check(row["original_promise"]["on"] <= d["accepted_on"] <= on,
                          "acceptance outside known timeline")
                    check(row["acceptance_criterion"] is not None, "missing acceptance criterion")
                    string(d["result"], "acceptance result")
                    actor_ref(d["acceptance_evidence"], row["receiver"], "receiving acceptance", d["accepted_on"])
                    receipt = {"on": on, "accepted_on": d["accepted_on"], "result": d["result"], "evidence": list(refs)}
                    check(not row["partial_acceptances"] or d["accepted_on"] >= row["partial_acceptances"][-1]["accepted_on"],
                          "acceptance dates out of order")
                    if op == "partial":
                        check(not any(d["acceptance_evidence"] in x["evidence"] for x in row["partial_acceptances"]),
                              "duplicate partial acceptance evidence")
                        row["partial_acceptances"].append(receipt)
                    else:
                        check(not any(d["acceptance_evidence"] in x["evidence"] for x in row["partial_acceptances"]),
                              "partial evidence cannot establish full fulfillment")
                        row.update(state="fulfilled", fulfillment=receipt)
                elif op == "cancel":
                    keys(d, "commitment_id approver approval_evidence reason", op)
                    token(d["approver"], "approver")
                    check(d["approver"] in policy["approvers"], "unauthorized cancellation")
                    actor_ref(d["approval_evidence"], d["approver"], "cancellation")
                    string(d["reason"], "cancellation reason")
                    row.update(state="cancelled", cancellation={"on": on, "reason": d["reason"], "evidence": list(refs)})
            row.update(last_reported_on=on, reporting_evidence=list(refs))
            observed = max(evidence[r]["observed_on"] for r in refs if r in fresh)
            if observed >= row.get("last_observed", ""):
                row.update(last_observed=observed, observation_evidence=list(refs))
            substantive.add(cid)
            reporting.add(cid)
        for cid, row in rows.items():
            row["reporting"] = "substantive" if cid in substantive else ("no_update" if cid in reporting else "not_reported")
        previous = as_of
    derived = {k: [] for k in ("requests", "owner_conflicts", "date_conflicts", "stale",
                                 "overdue", "original_missed_or_unverified", "missing_fields",
                                 "delivery_unverified", "forecast_beyond_due", "partial", "fulfilled", "cancelled")}
    for cid, row in sorted(rows.items()):
        state = row["state"]
        original = row["original_promise"]
        due = row["approved_due_on"]
        receipt = row["fulfillment"]
        current_date = receipt["accepted_on"] if receipt else as_of
        if state == "cancelled":
            current_date = row["cancellation"]["on"]
        for key, flag in (
            ("requests", state == "requested"),
            ("owner_conflicts", original is not None and row["reported_owner"] != row["owner"]),
            ("date_conflicts", original is not None and row["reported_due_on"] != due),
            ("stale", state in {"active", "requested"} and row["reporting"] != "substantive"),
            ("overdue", state == "active" and due is not None and as_of > due),
            ("original_missed_or_unverified", original is not None and original["due_on"] is not None and current_date > original["due_on"]),
            ("missing_fields", state == "active" and any(row[k] is None for k in ("receiver", "acceptance_criterion", "approved_due_on"))),
            ("delivery_unverified", state == "active" and row["delivery_claim"] is not None),
            ("forecast_beyond_due", state == "active" and due is not None and
             row["forecast_due_on"] is not None and row["forecast_due_on"] > due),
            ("partial", state == "active" and bool(row["partial_acceptances"])),
            ("fulfilled", state == "fulfilled"), ("cancelled", state == "cancelled")):
            if flag:
                derived[key].append(cid)
        row["original_outcome"] = ("not_committed" if original is None else
            "unknown_due" if original["due_on"] is None else
            "accepted_late" if receipt and current_date > original["due_on"] else
            "accepted_on_time" if receipt else
            "cancelled_after_due_unverified" if state == "cancelled" and current_date > original["due_on"] else
            "cancelled_before_or_on_due" if state == "cancelled" else
            "past_due_unverified" if current_date > original["due_on"] else "pending")
        row["current_due_outcome"] = ("not_committed" if original is None else
            "unknown_due" if due is None else
            "accepted_late" if receipt and current_date > due else
            "accepted_on_time" if receipt else
            "cancelled_after_due_unverified" if state == "cancelled" and current_date > due else
            "cancelled_before_or_on_due" if state == "cancelled" else
            "past_due_unverified" if current_date > due else "pending")
        row["current_due_delta_days"] = ((dt.date.fromisoformat(due) - dt.date.fromisoformat(original["due_on"])).days
                                         if original and original["due_on"] and due else None)
    return {"schema_version": VERSION, "program_id": program_id, "policy": copy.deepcopy(policy),
            "periods": copy.deepcopy(periods), "commitments": [rows[k] for k in sorted(rows)], "derived": derived}


def extend(proposal, previous=None):
    keys(proposal, "schema_version program_id policy period", "proposal")
    check(proposal["schema_version"] == VERSION, "unsupported schema")
    history = []
    if previous is not None:
        validate(previous)
        check(proposal["program_id"] == previous["program_id"] and proposal["policy"] == previous["policy"],
              "program or policy changed")
        history = previous["periods"]
    return assemble(proposal["program_id"], proposal["policy"], history + [proposal["period"]])


def validate(record, previous=None):
    keys(record, "schema_version program_id policy periods commitments derived", "record")
    check(record["schema_version"] == VERSION, "unsupported schema")
    expected = assemble(record["program_id"], record["policy"], record["periods"])
    check(canonical(expected) == canonical(record), "record does not match deterministic replay")
    if previous is not None:
        validate(previous)
        check(record["program_id"] == previous["program_id"] and record["policy"] == previous["policy"] and
              len(record["periods"]) == len(previous["periods"]) + 1 and
              canonical(record["periods"][:-1]) == canonical(previous["periods"]),
              "history is not exact trusted prior prefix")
    return expected


def load(path):
    def pairs(items):
        obj = {}
        for k, v in items:
            check(k not in obj, "duplicate JSON key")
            obj[k] = v
        return obj
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(Invalid("invalid JSON constant")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for op in ("merge", "validate"):
        p = sub.add_parser(op)
        p.add_argument("input")
        p.add_argument("--previous")
        if op == "merge":
            p.add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        previous = load(args.previous) if args.previous else None
        if args.command == "merge":
            record = extend(load(args.input), previous)
            with Path(args.out).open("x", encoding="utf-8") as out:
                json.dump(record, out, indent=2, ensure_ascii=False, allow_nan=False)
                out.write("\n")
        else:
            validate(load(args.input), previous)
        print("PASS: deterministic commitment state; source truth and authority not authenticated.")
    except (Invalid, OSError, ValueError, TypeError, KeyError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
