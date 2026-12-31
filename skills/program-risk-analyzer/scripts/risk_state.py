#!/usr/bin/env python3
"""Offline, deterministic risk ledger assembly and replay (Python 3.9+)."""
import argparse
import copy
import datetime as dt
import json
import re
import sys
from pathlib import Path

VERSION = "1.0"
DEFAULT_POLICY = {"id": "default-v1", "medium_min": 6, "high_min": 15,
                  "critical_impact": 5, "acceptors": []}
KINDS = {"risk", "issue", "assumption", "dependency"}
FIELDS = {"kind", "title", "cause", "event", "consequence", "commitments", "depends_on",
          "owner", "due", "mitigation", "mitigation_status", "contingency", "trigger",
          "checkpoint", "route", "probability", "impact", "rating_basis", "material"}
SCOPE = {"kind", "cause", "event", "consequence", "commitments", "depends_on",
         "probability", "impact", "rating_basis", "material"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}\Z")


class Invalid(ValueError):
    pass


def check(condition, message):
    if not condition:
        raise Invalid(message)


def keys(value, expected, label):
    check(isinstance(value, dict) and set(value) == set(expected), f"{label}: invalid fields")


def token(value, label):
    check(isinstance(value, str) and bool(ID.fullmatch(value)), f"{label}: invalid ID")


def string(value, label, nullable=False):
    check((nullable and value is None) or isinstance(value, str) and bool(value.strip()),
          f"{label}: expected nonempty text")


def date(value, label, nullable=False):
    if value is None and nullable:
        return
    check(isinstance(value, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)),
          f"{label}: expected YYYY-MM-DD")
    try:
        dt.date.fromisoformat(value)
    except ValueError as exc:
        raise Invalid(f"{label}: invalid date") from exc


def ids(value, label, nonempty=False):
    check(isinstance(value, list) and (not nonempty or bool(value)), f"{label}: expected ID list")
    for item in value:
        token(item, label)
    check(len(value) == len(set(value)), f"{label}: duplicate ID")


def enum(value, allowed, label):
    check(isinstance(value, str) and value in allowed, f"{label}: invalid value")


def integer(value, low, high, label, nullable=False):
    check((nullable and value is None) or type(value) is int and low <= value <= high,
          f"{label}: expected integer {low}..{high}")


def policy_check(policy):
    keys(policy, DEFAULT_POLICY, "policy")
    token(policy["id"], "policy ID")
    integer(policy["medium_min"], 2, 24, "medium_min")
    integer(policy["high_min"], 3, 25, "high_min")
    check(policy["medium_min"] < policy["high_min"], "policy: overlapping thresholds")
    integer(policy["critical_impact"], 1, 5, "critical_impact")
    ids(policy["acceptors"], "acceptors")


def item_check(data):
    keys(data, FIELDS, "observation")
    enum(data["kind"], KINDS, "kind")
    for k in ("title", "cause", "event", "consequence"):
        string(data[k], k)
    for k in ("owner", "mitigation", "contingency", "trigger", "route"):
        string(data[k], k, True)
    for k in ("due", "checkpoint"):
        date(data[k], k, True)
    ids(data["commitments"], "commitments")
    ids(data["depends_on"], "depends_on")
    integer(data["probability"], 1, 5, "probability", True)
    integer(data["impact"], 1, 5, "impact", True)
    check(data["kind"] == "risk" or data["probability"] is None, "only future risks have likelihood")
    check(data["material"] is None or type(data["material"]) is bool, "material must be true, false or null")
    enum(data["rating_basis"], {"supported", "provisional", "unknown"}, "rating_basis")
    check((data["rating_basis"] == "unknown") == (data["probability"] is None and data["impact"] is None),
          "unknown rating requires both ratings null; partial ratings require stated basis")
    enum(data["mitigation_status"], {"none", "proposed", "in_progress", "verified"}, "mitigation_status")
    check(data["mitigation_status"] == "none" or data["mitigation"] is not None,
          "mitigation status requires description")


def assemble(program_id, policy, periods):
    """Reconstruct all derived state from immutable, ordered observations."""
    token(program_id, "program ID")
    policy_check(policy)
    check(isinstance(periods, list) and bool(periods), "at least one period required")
    evidence, events_seen, decisions_seen, items = {}, set(), set(), {}
    previous_date = None
    for period in periods:
        keys(period, {"as_of", "evidence", "events"}, "period")
        as_of = period["as_of"]
        date(as_of, "as_of")
        check(previous_date is None or as_of > previous_date, "periods must advance strictly")
        check(isinstance(period["evidence"], list) and isinstance(period["events"], list),
              "evidence and events must be lists")
        for ev in period["evidence"]:
            keys(ev, {"id", "observed_on", "source", "summary"}, "evidence")
            token(ev["id"], "evidence ID")
            check(ev["id"] not in evidence, "duplicate or rewritten evidence ID")
            date(ev["observed_on"], "observed_on")
            check(ev["observed_on"] <= as_of, "future evidence")
            string(ev["source"], "source")
            string(ev["summary"], "summary")
            evidence[ev["id"]] = ev
        touched = set()
        last_date = previous_date
        for event in period["events"]:
            keys(event, {"id", "item_id", "on", "op", "evidence", "data"}, "event")
            eid, iid, on, op, data = (event[k] for k in ("id", "item_id", "on", "op", "data"))
            token(eid, "event ID")
            token(iid, "item ID")
            check(eid not in events_seen, "duplicate event ID")
            events_seen.add(eid)
            date(on, "event date")
            check((previous_date is None or on > previous_date) and on <= as_of,
                  "event outside reporting period")
            check(last_date is None or on >= last_date, "events out of chronological order")
            last_date = on
            ids(event["evidence"], "event evidence", True)
            for ref in event["evidence"]:
                check(ref in evidence and evidence[ref]["observed_on"] <= on, "missing or future event evidence")
            enum(op, {"observe", "realize", "accept", "close", "reopen"}, "operation")
            row = items.get(iid)
            if op == "observe":
                item_check(data)
                if row is None:
                    row = {"id": iid, "status": "open", "first_observed": on,
                           "acceptance": None, "closure": None}
                    items[iid] = row
                else:
                    check(row["status"] != "closed", "reopen closed item before observing")
                    check(row["observation"]["kind"] == data["kind"], "use realize for risk-to-issue")
                    if any(row["observation"][k] != data[k] for k in SCOPE):
                        row["acceptance"] = None
                        row["status"] = "open"
                # A verified mitigation is a claim backed by the event's evidence, not closure.
                row["observation"] = copy.deepcopy(data)
                row["last_observed"] = on
                row["observation_evidence"] = list(event["evidence"])
            else:
                check(row is not None, "event references unknown item")
                if op == "realize":
                    keys(data, {"consequence"}, "realize")
                    string(data["consequence"], "actual consequence")
                    check(row["status"] != "closed" and row["observation"]["kind"] == "risk",
                          "only an open or accepted risk can become an issue")
                    row["observation"]["kind"] = "issue"
                    row["observation"]["probability"] = None
                    row["observation"]["impact"] = None
                    row["observation"]["rating_basis"] = "unknown"
                    row["observation"]["consequence"] = data["consequence"]
                    row["status"], row["acceptance"] = "open", None
                    row["last_observed"] = on
                    row["observation_evidence"] = list(event["evidence"])
                elif op == "accept":
                    keys(data, {"decision_id", "approver", "expires_on", "scope"}, "accept")
                    token(data["decision_id"], "decision ID")
                    check(data["decision_id"] not in decisions_seen, "duplicate decision ID")
                    decisions_seen.add(data["decision_id"])
                    token(data["approver"], "approver")
                    string(data["scope"], "acceptance scope")
                    date(data["expires_on"], "acceptance expiry")
                    check(row["status"] != "closed" and row["observation"]["kind"] == "risk",
                          "only a live future risk can be accepted")
                    check(data["approver"] in policy["acceptors"], "unrecognized acceptance authority")
                    check(data["expires_on"] >= on, "acceptance expired before decision")
                    row["status"] = "accepted"
                    row["acceptance"] = {**data, "on": on, "evidence": list(event["evidence"])}
                elif op == "close":
                    keys(data, {"criterion", "result"}, "close")
                    string(data["criterion"], "closure criterion")
                    string(data["result"], "closure result")
                    check(row["status"] != "closed", "item already closed")
                    row["status"], row["acceptance"] = "closed", None
                    row["closure"] = {**data, "on": on, "evidence": list(event["evidence"])}
                else:
                    keys(data, {"reason"}, "reopen")
                    string(data["reason"], "reopening reason")
                    check(row["status"] == "closed", "only a closed item can reopen")
                    row["status"], row["closure"], row["acceptance"] = "open", None, None
                    # Stale ratings cannot be treated as fresh after reopening.
                    row["observation"]["probability"] = None
                    row["observation"]["impact"] = None
                    row["observation"]["rating_basis"] = "unknown"
                    row["observation"]["mitigation_status"] = "none"
                    row["last_observed"] = on
                    row["observation_evidence"] = list(event["evidence"])
            row["last_event"] = on
            touched.add(iid)
        for iid, row in items.items():
            obs = row["observation"]
            check(iid not in obs["depends_on"], "self dependency")
            check(all(d in items for d in obs["depends_on"]), "unknown dependency ID")
            if row["acceptance"] and row["acceptance"]["expires_on"] < as_of:
                row["status"], row["acceptance"] = "open", None
            row["reporting"] = "reported" if iid in touched else "not_reported"
        previous_date = as_of

    as_of = periods[-1]["as_of"]
    for iid, row in items.items():
        obs = row["observation"]
        p, i = obs["probability"], obs["impact"]
        score = p * i if obs["kind"] == "risk" and p is not None and i is not None else None
        band = ("high" if score >= policy["high_min"] else
                "medium" if score >= policy["medium_min"] else "low") if score is not None else None
        reasons = []
        if row["status"] != "closed":
            if band == "high":
                reasons.append("high_score")
            if i is not None and i >= policy["critical_impact"]:
                reasons.append("critical_impact")
            if obs["kind"] == "issue" and obs["material"] is not False:
                reasons.append("material_or_unknown_issue")
            if obs["kind"] == "risk" and score is None and obs["material"] is not False:
                reasons.append("unscored_material_or_unknown_risk")
            if obs["checkpoint"] and obs["checkpoint"] <= as_of:
                reasons.append("checkpoint_due")
            if obs["due"] and obs["due"] < as_of:
                reasons.append("action_overdue")
            if row["reporting"] == "not_reported" and obs["material"] is not False:
                reasons.append("missing_current_update")
        row["score"], row["band"], row["escalation_reasons"] = score, band, reasons
        row["governance_gaps"] = [k for k in ("owner", "trigger", "checkpoint", "route")
                                  if row["status"] != "closed" and reasons and obs[k] is None]
        row["rating_freshness"] = "carried_forward" if row["reporting"] == "not_reported" else (
            "current_period" if row["last_observed"] > (periods[-2]["as_of"] if len(periods) > 1 else "")
            else "carried_forward")
    # Reachability is potential exposure, never a prediction of a missed commitment.
    direct_escalations = {iid for iid, row in items.items() if row["escalation_reasons"]}
    for iid, row in items.items():
        reached, pending = set(), list(row["observation"]["depends_on"])
        while pending:
            dep = pending.pop()
            if dep not in reached and dep != iid:
                reached.add(dep)
                pending.extend(items[dep]["observation"]["depends_on"])
        row["upstream_escalations"] = sorted(dep for dep in reached if dep in direct_escalations)
        if row["status"] != "closed" and row["upstream_escalations"]:
            row["escalation_reasons"].append("upstream_exposure")
            row["governance_gaps"] = [k for k in ("owner", "trigger", "checkpoint", "route")
                                      if row["observation"][k] is None]
    return {"schema_version": VERSION, "program_id": program_id, "policy": copy.deepcopy(policy),
            "periods": copy.deepcopy(periods), "items": [items[k] for k in sorted(items)]}


def extend(proposal, previous=None):
    keys(proposal, {"schema_version", "program_id", "policy", "period"}, "proposal")
    check(proposal["schema_version"] == VERSION, "unsupported schema version")
    history = []
    if previous is not None:
        validate(previous)
        check(previous["program_id"] == proposal["program_id"], "program changed")
        check(previous["policy"] == proposal["policy"], "policy changed; requires review/new migration")
        history = previous["periods"]
    return assemble(proposal["program_id"], proposal["policy"], history + [proposal["period"]])


def validate(record):
    keys(record, {"schema_version", "program_id", "policy", "periods", "items"}, "record")
    check(record["schema_version"] == VERSION, "unsupported schema version")
    expected = assemble(record["program_id"], record["policy"], record["periods"])
    # Compare canonical JSON, not Python equality (True == 1).
    check(json.dumps(record, sort_keys=True) == json.dumps(expected, sort_keys=True),
          "record does not match deterministic replay")
    return expected


def load(path):
    def pairs(entries):
        obj = {}
        for key, value in entries:
            check(key not in obj, "duplicate JSON key")
            obj[key] = value
        return obj
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda s: (_ for _ in ()).throw(Invalid("invalid JSON constant")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    merge = sub.add_parser("merge")
    merge.add_argument("proposal")
    merge.add_argument("--previous")
    merge.add_argument("--out", required=True)
    verify = sub.add_parser("validate")
    verify.add_argument("record")
    verify.add_argument("--previous", help="verify immutable history prefix against trusted previous record")
    args = parser.parse_args()
    try:
        if args.command == "merge":
            result = extend(load(args.proposal), load(args.previous) if args.previous else None)
            with Path(args.out).open("x", encoding="utf-8") as out:
                json.dump(result, out, indent=2, ensure_ascii=False)
                out.write("\n")
        else:
            result = validate(load(args.record))
            if args.previous:
                prior = validate(load(args.previous))
                check(result["program_id"] == prior["program_id"] and result["policy"] == prior["policy"],
                      "prior program or policy differs")
                check(len(result["periods"]) == len(prior["periods"]) + 1 and
                      result["periods"][:-1] == prior["periods"], "history is not an exact prior prefix")
        print("PASS: deterministic risk record; evidence truth and authority not authenticated.")
    except (Invalid, OSError, ValueError, TypeError, KeyError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
