#!/usr/bin/env python3
"""Offline dependency proposal replay. Validates consistency, not source truth."""
import argparse
import copy
import datetime as dt
import heapq
import json
import re
import sys
from pathlib import Path

VERSION = "1.1"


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


def duration(value):
    check(value is None or (type(value) is int and value >= 0),
          "duration: nonnegative whole units or null")


def policy_check(policy):
    keys(policy, "id approvers schedule", "policy")
    token(policy["id"], "policy ID")
    approvers = policy["approvers"]
    check(isinstance(approvers, list) and len(approvers) > 0, "approvers required")
    for v in approvers:
        token(v, "approver")
    check(len(set(approvers)) == len(approvers), "duplicate approvers")
    schedule = policy["schedule"]
    keys(schedule, "unit method origin", "schedule")
    string(schedule["unit"], "unit")
    enum(schedule["method"], {"relative_fs_zero_lag_unconstrained", "unsupported"}, "method")
    string(schedule["origin"], "origin")


def snapshot(tasks, handoffs):
    return {"tasks": {i: row["duration"] for i, row in sorted(tasks.items())},
            "edges": [list(pair) for pair in sorted({
                (row["predecessor"], row["successor"]) for row in handoffs.values()
                if row["state"] == "confirmed"
            })]}


def cpm(graph, policy):
    """Compute a critical subgraph, without enumerating tied paths."""
    nodes, pairs = graph["tasks"], graph["edges"]
    base = {"unit": policy["schedule"]["unit"], "origin": policy["schedule"]["origin"]}
    def unavailable(reason):
        return {**base, "status": "unavailable", "reason": reason, "duration": None,
                "tasks": {}, "critical_tasks": [], "critical_edges": []}
    if policy["schedule"]["method"] != "relative_fs_zero_lag_unconstrained":
        return unavailable("unsupported_schedule_constraints")
    if not nodes:
        return unavailable("no_tasks")
    if any(v is None for v in nodes.values()):
        return unavailable("missing_duration")
    if any(a not in nodes or b not in nodes for a, b in pairs):
        return unavailable("missing_task_reference")
    pred = {i: [] for i in nodes}
    succ = {i: [] for i in nodes}
    for a, b in pairs:
        pred[b].append(a)
        succ[a].append(b)
    degree = {i: len(pred[i]) for i in nodes}
    ready = [i for i in nodes if degree[i] == 0]
    heapq.heapify(ready)
    order, table = [], {}
    while ready:
        i = heapq.heappop(ready)
        start = max((table[p]["EF"] for p in pred[i]), default=0)
        table[i] = {"ES": start, "EF": start + nodes[i]}
        order.append(i)
        for child in succ[i]:
            degree[child] -= 1
            if degree[child] == 0:
                heapq.heappush(ready, child)
    if len(order) != len(nodes):
        return unavailable("cycle")
    finish = max(row["EF"] for row in table.values())
    for i in reversed(order):
        end = min((table[s]["LS"] for s in succ[i]), default=finish)
        table[i].update(LF=end, LS=end - nodes[i], slack=end - nodes[i] - table[i]["ES"])
    critical = sorted(i for i in nodes if table[i]["slack"] == 0)
    critical_set = set(critical)
    return {**base, "status": "calculated", "reason": None, "duration": finish,
            "tasks": dict(sorted(table.items())), "critical_tasks": critical,
            "critical_edges": [[a, b] for a, b in pairs if a in critical_set and
                               b in critical_set and table[a]["EF"] == table[b]["ES"]]}


def assemble(program_id, policy, periods):
    token(program_id, "program ID")
    policy_check(policy)
    check(isinstance(periods, list) and periods, "at least one period required")
    tasks, handoffs, evidence, event_ids = {}, {}, {}, set()
    baseline = asserted = None
    previous = None
    for period in periods:
        keys(period, "as_of evidence events", "period")
        as_of = period["as_of"]
        date(as_of, "as_of")
        check(previous is None or previous < as_of, "reporting periods must advance")
        check(isinstance(period["evidence"], list) and isinstance(period["events"], list),
              "evidence/events must be lists")
        for entry in period["evidence"]:
            keys(entry, "id observed_on actor source summary", "evidence")
            i = entry["id"]
            token(i, "evidence ID")
            check(i not in evidence, "duplicate evidence ID")
            date(entry["observed_on"], "evidence date")
            check(entry["observed_on"] <= as_of, "future evidence")
            token(entry["actor"], "source actor", True)
            for k in ("source", "summary"):
                string(entry[k], k)
            evidence[i] = entry
        touched = set()
        new_ids = {e["id"] for e in period["evidence"]}
        last_on = previous
        for event in period["events"]:
            keys(event, "id on op evidence data", "event")
            eid, on, op, refs, data = (event[k] for k in ("id", "on", "op", "evidence", "data"))
            token(eid, "event ID")
            check(eid not in event_ids, "duplicate event ID")
            event_ids.add(eid)
            date(on, "event date")
            check((previous is None or on > previous) and on <= as_of and
                  (last_on is None or last_on <= on), "event outside or out of order in period")
            last_on = on
            check(isinstance(refs, list) and len(refs) > 0, "event evidence required")
            for ref in refs:
                token(ref, "evidence reference")
                check(ref in evidence and evidence[ref]["observed_on"] <= on,
                      "missing or future event evidence")
            check(len(set(refs)) == len(refs), "duplicate event evidence")
            # New observations must cite at least one newly introduced source,
            # even when they also cite historical evidence.
            check(bool(new_ids.intersection(refs)), "event lacks newly supplied evidence")
            actors = {evidence[r]["actor"] for r in refs if r in new_ids}
            enum(op, {"task", "handoff", "observe", "no_update", "confirm", "transfer", "accept",
                      "resolve_gap", "retire", "reopen", "baseline", "status"}, "operation")
            if op == "task":
                keys(data, "task_id title duration", "task")
                tid = data["task_id"]
                token(tid, "task ID")
                string(data["title"], "title")
                duration(data["duration"])
                check(tid not in tasks or tasks[tid]["title"] == data["title"],
                      "task identity changed; new task ID required")
                tasks[tid] = {**data, "observed_on": on, "evidence": list(refs)}
                continue
            if op == "status":
                keys(data, "reported_status statement", "status")
                enum(data["reported_status"], {"green", "amber", "red", "unknown"}, "status")
                string(data["statement"], "reported statement")
                asserted = {**data, "on": on, "evidence": list(refs)}
                continue
            if op == "baseline":
                keys(data, "approver", "baseline")
                check(baseline is None, "baseline is immutable in v1; review migration separately")
                token(data["approver"], "approver")
                check(data["approver"] in policy["approvers"] and data["approver"] in actors,
                      "baseline approval not supported by supplied actor")
                graph = snapshot(tasks, handoffs)
                check(bool(graph["tasks"]), "baseline graph empty")
                check(all(a in tasks and b in tasks for a,b in graph["edges"]),
                      "baseline dangling task")
                baseline = {"on": on, "approver": data["approver"], "evidence": list(refs),
                            "graph": graph}
                continue
            check(isinstance(data, dict), "handoff event data must be object")
            hid = data.get("handoff_id")
            token(hid, "handoff ID")
            row = handoffs.get(hid)
            if op == "handoff":
                keys(data, "handoff_id deliverable predecessor successor provider consumer owner "
                           "need_by acceptance_criterion state question target_role requires_acceptance", "handoff")
                check(type(data["requires_acceptance"]) is bool, "requires_acceptance must be boolean")
                check(row is None, "handoff ID already exists")
                for k in ("deliverable",):
                    string(data[k], k)
                for k in ("predecessor", "successor", "provider", "consumer", "owner", "target_role"):
                    token(data[k], k, True)
                date(data["need_by"], "need by", True)
                string(data["acceptance_criterion"], "acceptance criterion", True)
                string(data["question"], "question", True)
                enum(data["state"], {"confirmed", "suspected", "unknown"}, "handoff state")
                if data["state"] == "confirmed":
                    check(data["predecessor"] is not None and data["successor"] is not None,
                          "confirmed edge requires endpoints")
                    check(any(a is not None and a in actors for a in
                              (data["provider"], data["consumer"], data["owner"])) or
                          bool(set(policy["approvers"]) & actors), "confirmed edge lacks identified source actor")
                else:
                    check(data["question"] is not None, "unconfirmed handoff requires question")
                row = {**data, "original_promise": {"on": on, "owner": data["owner"],
                       "need_by": data["need_by"], "evidence": list(refs)},
                       "reported_owner": data["owner"], "acceptance": None,
                       "transfer": None, "resolution": None, "forecast_need_by": data["need_by"]}
                handoffs[hid] = row
            else:
                check(row is not None, "unknown handoff ID")
                live = row["state"] in {"confirmed", "suspected", "unknown"}
                if op == "observe":
                    keys(data, "handoff_id reported_owner forecast_need_by acceptance_observation question target_role", "observe")
                    check(live, "reopen inactive handoff before observation")
                    token(data["reported_owner"], "reported owner", True)
                    date(data["forecast_need_by"], "forecast need-by", True)
                    string(data["question"], "question", True)
                    token(data["target_role"], "target role", True)
                    check(data["acceptance_observation"] in (None, "not_accepted"),
                          "unsupported acceptance observation")
                    check(any(data[k] is not None for k in
                              ("reported_owner", "forecast_need_by", "acceptance_observation")),
                          "observe requires substantive evidence; use no_update")
                    if data["acceptance_observation"] == "not_accepted":
                        check(row["requires_acceptance"] and row["acceptance"] is None and
                              row["consumer"] is not None and row["consumer"] in actors,
                              "not-accepted observation lacks receiving-party evidence")
                    # Null means no reported update, not a change or conflict resolution.
                    if data["reported_owner"] is not None:
                        row["reported_owner"] = data["reported_owner"]
                    if data["forecast_need_by"] is not None:
                        row["forecast_need_by"] = data["forecast_need_by"]
                    if data["question"] is not None:
                        row["question"], row["target_role"] = data["question"], data["target_role"]
                elif op == "no_update":
                    keys(data, "handoff_id", "no_update")
                    check(live, "inactive handoff cannot record no_update")
                    row["last_reported_on"] = on
                    row["reporting_evidence"] = list(refs)
                    continue
                elif op == "confirm":
                    keys(data, "handoff_id predecessor successor provider consumer acceptance_criterion", "confirm")
                    check(row["state"] in {"suspected", "unknown"}, "only unresolved handoff can be confirmed")
                    for k in ("predecessor", "successor"):
                        token(data[k], k)
                    for k in ("provider", "consumer"):
                        token(data[k], k, True)
                    string(data["acceptance_criterion"], "acceptance criterion", True)
                    check(any(data[k] is not None and data[k] in actors for k in ("provider", "consumer")),
                          "confirmation lacks provider or consumer source")
                    row.update({k: data[k] for k in ("predecessor", "successor", "provider",
                                                    "consumer", "acceptance_criterion")})
                    row.update(state="confirmed", question=None, target_role=None)
                elif op == "transfer":
                    keys(data, "handoff_id new_owner approver approval_evidence acknowledgment_evidence", "transfer")
                    check(live, "inactive handoff cannot transfer")
                    token(data["new_owner"], "new owner")
                    token(data["approver"], "approver")
                    check(data["new_owner"] != row["owner"], "owner unchanged")
                    approval, ack = data["approval_evidence"], data["acknowledgment_evidence"]
                    token(approval, "approval evidence ID")
                    token(ack, "acknowledgment evidence ID")
                    check(approval != ack and approval in refs and ack in refs and
                          approval in new_ids and ack in new_ids and
                          data["approver"] in policy["approvers"] and
                          evidence[approval]["actor"] == data["approver"] and
                          evidence[ack]["actor"] == data["new_owner"],
                          "transfer lacks distinct authorized approval and acknowledgment evidence")
                    row["owner"] = row["reported_owner"] = data["new_owner"]
                    row["transfer"] = {**data, "on": on, "evidence": list(refs)}
                elif op == "accept":
                    keys(data, "handoff_id consumer accepted_on result", "accept")
                    check(row["state"] == "confirmed" and row["requires_acceptance"] and row["acceptance"] is None,
                          "only a confirmed unaccepted handoff can be accepted")
                    token(data["consumer"], "consumer")
                    date(data["accepted_on"], "accepted_on")
                    string(data["result"], "acceptance result")
                    check(row["consumer"] == data["consumer"] and data["consumer"] in actors and
                          row["acceptance_criterion"] is not None, "acceptance lacks receiving-party evidence")
                    check(row["original_promise"]["on"] <= data["accepted_on"] <= on,
                          "acceptance date outside known history")
                    row["acceptance"] = {**data, "on": on, "evidence": list(refs)}
                    if row["reported_owner"] == row["owner"]:
                        row["question"], row["target_role"] = None, None
                elif op in {"resolve_gap", "retire", "reopen"}:
                    keys(data, "handoff_id approver reason", op)
                    token(data["approver"], "approver")
                    string(data["reason"], "reason")
                    check(data["approver"] in policy["approvers"] and data["approver"] in actors,
                          "change lacks authorized source")
                    if op == "resolve_gap":
                        check(row["state"] in {"suspected", "unknown"}, "resolve only unconfirmed gap")
                        row["state"] = "not_applicable"
                    elif op == "retire":
                        check(row["state"] == "confirmed", "retire only confirmed dependency")
                        row["state"] = "retired"
                    else:
                        check(row["state"] in {"not_applicable", "retired"} or row["acceptance"] is not None,
                              "reopen requires resolution or prior acceptance")
                        row["state"] = "unknown"
                        row["acceptance"] = None
                        row["question"] = data["reason"]
                        row["target_role"] = row["consumer"]
                    row["resolution"] = {"op": op, **data, "on": on, "evidence": list(refs)}
            touched.add(hid)
            row["last_reported_on"] = on
            row["reporting_evidence"] = list(refs)
            row["last_observed"] = on
            row["observation_evidence"] = list(refs)
        for hid, row in handoffs.items():
            if row["state"] == "confirmed":
                check(row["predecessor"] != row["successor"], "self dependency")
                check(row["predecessor"] in tasks and row["successor"] in tasks,
                      "confirmed edge has unknown task")
            if row["state"] in {"suspected", "unknown"}:
                check(row["question"] is not None, "unconfirmed handoff requires question")
            row["reporting"] = "reported" if hid in touched else "not_reported"
        previous = as_of
    as_of = periods[-1]["as_of"]
    gaps, conflicts, pending, missed, stale, missing_fields = [], [], [], [], [], {}
    for hid, row in sorted(handoffs.items()):
        live = row["state"] in {"confirmed", "suspected", "unknown"}
        original = row["original_promise"]["need_by"]
        acceptance = row["acceptance"]
        row["ownership_conflict"] = live and row["reported_owner"] is not None and row["reported_owner"] != row["owner"]
        row["promise_status"] = ("accepted_late" if acceptance and original and acceptance["accepted_on"] > original
                                 else "accepted" if acceptance else
                                 "overdue_unaccepted" if live and original and as_of >= original else
                                 "pending" if live else "inactive")
        if row["state"] in {"suspected", "unknown"}:
            gaps.append(hid)
        if row["ownership_conflict"]:
            conflicts.append(hid)
        if live and row["requires_acceptance"] and row["acceptance"] is None:
            pending.append(hid)
            missing = [k for k in ("provider", "consumer", "owner", "need_by", "acceptance_criterion") if row[k] is None]
            if missing:
                missing_fields[hid] = missing
        if row["promise_status"] in {"overdue_unaccepted", "accepted_late"}:
            missed.append(hid)
        if live and row["requires_acceptance"] and row["reporting"] == "not_reported" and row["acceptance"] is None:
            stale.append(hid)
    graph = snapshot(tasks, handoffs)
    current_schedule = cpm(graph, policy)
    current_schedule["scope"] = "conditional_known_graph" if gaps else "known_graph_only"
    original_schedule = cpm(baseline["graph"], policy) if baseline else None
    comparison = {"status": "unavailable", "delta": None}
    if original_schedule and original_schedule["duration"] is not None and current_schedule["duration"] is not None:
        same_topology = (set(baseline["graph"]["tasks"]) == set(graph["tasks"]) and
                         baseline["graph"]["edges"] == graph["edges"])
        comparison = {"status": "like_topology" if same_topology else "changed_topology_descriptive",
                      "delta": current_schedule["duration"] - original_schedule["duration"]}
    # Reachability denotes potential exposure, not a predicted delay.
    adjacency = {i: [] for i in tasks}
    for a,b in graph["edges"]:
        adjacency[a].append(b)
    exposure = {}
    for hid in pending:
        row = handoffs[hid]
        start = row["successor"]
        if row["state"] != "confirmed" or start not in tasks:
            continue
        visited, todo = set(), [start]
        while todo:
            node = todo.pop()
            if node not in visited:
                visited.add(node)
                todo.extend(adjacency[node])
        exposure[hid] = sorted(visited)
    reasons = []
    for flag, values in (("unconfirmed_handoffs", gaps), ("ownership_conflicts", conflicts),
                         ("pending_acceptance", pending), ("missed_or_unverified_promises", missed),
                         ("missing_current_updates", stale), ("missing_handoff_fields", missing_fields)):
        if values:
            reasons.append(flag)
    if comparison["delta"] is not None and comparison["delta"] > 0:
        reasons.append("forecast_duration_increased")
    if comparison["status"] != "like_topology":
        reasons.append("baseline_comparison_not_like_topology")
    if current_schedule["status"] != "calculated":
        reasons.append("schedule_unavailable")
    if asserted is None or asserted["on"] <= (periods[-2]["as_of"] if len(periods) > 1 else ""):
        reasons.append("missing_current_status")
    green_review = bool(asserted and asserted["reported_status"] == "green" and reasons)
    return {"schema_version": VERSION, "program_id": program_id, "policy": copy.deepcopy(policy),
            "periods": copy.deepcopy(periods), "tasks": [tasks[i] for i in sorted(tasks)],
            "handoffs": [handoffs[i] for i in sorted(handoffs)], "baseline": baseline,
            "derived": {"asserted_status": asserted, "green_requires_review": green_review,
                        "review_reasons": reasons, "unconfirmed_handoffs": gaps,
                        "ownership_conflicts": conflicts, "pending_acceptance": pending,
                        "missing_handoff_fields": missing_fields,
                        "missed_or_unverified_promises": missed, "stale_handoffs": stale,
                        "potential_downstream_exposure": exposure,
                        "baseline_schedule": original_schedule, "forecast_schedule": current_schedule,
                        "comparison": comparison}}


def check_expected_graph(actual, expected, label):
    """Compare an independently supplied graph; never infer source completeness."""
    keys(expected, "tasks edges", label)
    nodes, edges = expected["tasks"], expected["edges"]
    check(isinstance(nodes, dict) and isinstance(edges, list), "invalid expected graph")
    for tid, value in nodes.items():
        token(tid, "expected task ID")
        duration(value)
    pairs = []
    for edge in edges:
        check(isinstance(edge, list) and len(edge) == 2, "invalid expected edge")
        a, b = edge
        token(a, "expected predecessor")
        token(b, "expected successor")
        check(a in nodes and b in nodes and a != b, "invalid expected edge endpoints")
        pairs.append((a, b))
    check(len(set(pairs)) == len(pairs), "duplicate expected edge")
    normalized = {"tasks": nodes, "edges": [list(p) for p in sorted(pairs)]}
    check(actual is not None and canonical(actual) == canonical(normalized),
          f"{label} does not match independently supplied graph")


def check_graphs(record, expected_baseline=None, expected_forecast=None):
    if expected_baseline is not None:
        check_expected_graph(record["baseline"]["graph"] if record["baseline"] else None,
                             expected_baseline, "baseline graph")
    if expected_forecast is not None:
        graph = snapshot({r["task_id"]: r for r in record["tasks"]},
                         {r["handoff_id"]: r for r in record["handoffs"]})
        check_expected_graph(graph, expected_forecast, "forecast graph")


def extend(proposal, previous=None, *, expected_baseline=None, expected_forecast=None):
    keys(proposal, "schema_version program_id policy period", "proposal")
    check(proposal["schema_version"] == VERSION, "unsupported schema version")
    history = []
    if previous is not None:
        validate(previous)
        check(proposal["program_id"] == previous["program_id"] and
              proposal["policy"] == previous["policy"], "program or policy changed")
        history = previous["periods"]
    record = assemble(proposal["program_id"], proposal["policy"], history + [proposal["period"]])
    check_graphs(record, expected_baseline, expected_forecast)
    return record


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def validate(record, previous=None, *, expected_baseline=None, expected_forecast=None):
    keys(record, "schema_version program_id policy periods tasks handoffs baseline derived", "record")
    check(record["schema_version"] == VERSION, "unsupported schema version")
    expected = assemble(record["program_id"], record["policy"], record["periods"])
    check(canonical(expected) == canonical(record), "record does not match deterministic replay")
    if previous is not None:
        validate(previous)
        check(record["program_id"] == previous["program_id"] and record["policy"] == previous["policy"] and
              len(record["periods"]) == len(previous["periods"]) + 1 and
              canonical(record["periods"][:-1]) == canonical(previous["periods"]),
              "history is not exact trusted prior prefix")
    check_graphs(expected, expected_baseline, expected_forecast)
    return expected


def load(path):
    def pairs(items):
        obj = {}
        for k,v in items:
            check(k not in obj, "duplicate JSON key")
            obj[k] = v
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
    verify.add_argument("--previous")
    for command in (merge, verify):
        command.add_argument("--expected-baseline-graph")
        command.add_argument("--expected-forecast-graph")
    args = parser.parse_args()
    try:
        prior = load(args.previous) if args.previous else None
        graphs = dict(expected_baseline=load(args.expected_baseline_graph) if args.expected_baseline_graph else None,
                      expected_forecast=load(args.expected_forecast_graph) if args.expected_forecast_graph else None)
        for path, graph in ((args.expected_baseline_graph, graphs["expected_baseline"]),
                            (args.expected_forecast_graph, graphs["expected_forecast"])):
            check(not path or isinstance(graph, dict), "expected graph must be an object")
        if args.command == "merge":
            record = extend(load(args.proposal), prior, **graphs)
            with Path(args.out).open("x", encoding="utf-8") as out:
                json.dump(record, out, indent=2, ensure_ascii=False, allow_nan=False)
                out.write("\n")
        else:
            validate(load(args.record), prior, **graphs)
        print("PASS: deterministic dependency state; source truth and authority not authenticated.")
        if not args.expected_baseline_graph or not args.expected_forecast_graph:
            print("NOTE: graph coverage is unchecked for any graph without independent expected input.")
    except (Invalid, OSError, ValueError, TypeError, KeyError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
