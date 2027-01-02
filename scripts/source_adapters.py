#!/usr/bin/env python3
"""Normalize authorized local ADO/Jira exports and run the v0.5 integrity gate.

No networking, credentials, tracker mutations, or external model calls.
"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from program_data_integrity import day, evaluate, items, need, obj, one_of, reject_duplicates, string

ERROR_CODES = ("access_denied", "timeout", "rate_limited", "truncated", "other", "tls_certificate")
ADO_RELATIONS = {"System.LinkTypes.Dependency-Forward": "outgoing",
                 "System.LinkTypes.Dependency-Reverse": "incoming"}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def utc_timestamp(value, label):
    string(value, label)
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{label}: invalid timestamp") from exc
    need(d.tzinfo is not None and "T" in value, f"{label}: explicit timezone required")
    return d.astimezone(timezone.utc)


def native_id(value, vendor):
    if vendor == "ado":
        need(type(value) is int and value > 0, "ADO native ID must be a positive integer")
        return str(value)
    need(isinstance(value, str) and bool(re.fullmatch(r"[1-9][0-9]*", value)), "Jira immutable numeric ID required")
    return value


def nullable_text(value, label):
    return None if value is None else string(value, label)


def rows(value, label):
    need(isinstance(value, dict), f"{label}: object required")
    return value


def ado_items(payload, issue):
    obj(payload, ["query", "query_limited", "batches"], "ADO export payload")
    need(type(payload["query_limited"]) is bool, "query_limited must be boolean")
    if payload["query_limited"]:
        issue("QUERY_TRUNCATED")
    q = rows(payload["query"], "ADO query")
    need(q.get("queryType") == "flat", "only flat WIQL query exports supported")
    queried = [native_id(rows(v, "WIQL item").get("id"), "ado")
               for v in items(q.get("workItems"), "WIQL workItems")]
    need(len(queried) == len(set(queried)), "duplicate WIQL IDs")
    result = []
    for batch in items(payload["batches"], "ADO batches"):
        b = rows(batch, "ADO batch")
        values = items(b.get("value"), "ADO batch value")
        need(type(b.get("count")) is int and b["count"] >= 0, "invalid ADO batch count")
        if b["count"] != len(values) or len(values) > 200:
            issue("BATCH_COUNT_MISMATCH")
        result.extend(values)
    retrieved = [native_id(rows(v, "ADO item").get("id"), "ado") for v in result]
    need(len(retrieved) == len(set(retrieved)), "duplicate ADO native IDs")
    need(set(retrieved) <= set(queried), "ADO item outside query ID manifest")
    if set(queried) != set(retrieved):
        issue("QUERY_IDS_NOT_RETRIEVED")
    return result, {"query_id_count": len(queried), "retrieved_count": len(retrieved),
                    "unretrieved_native_ids": sorted(set(queried) - set(retrieved))}


def jira_items(payload, issue):
    obj(payload, ["pages"], "Jira export payload")
    result, expected_token, seen, terminal = [], None, set(), False
    pages = items(payload["pages"], "Jira pages")
    if not pages:
        issue("PAGINATION_INCOMPLETE")
    for page in pages:
        obj(page, ["request_token", "response"], "Jira page")
        token = nullable_text(page["request_token"], "Jira request token")
        need(not terminal, "Jira page after terminal page")
        if token != expected_token or token in seen:
            issue("PAGINATION_CHAIN_BROKEN")
        seen.add(token)
        body = rows(page["response"], "Jira response")
        result.extend(items(body.get("issues"), "Jira issues"))
        last = body.get("isLast")
        next_token = nullable_text(body.get("nextPageToken"), "Jira next token")
        if type(last) is not bool:
            issue("PAGINATION_TERMINAL_UNKNOWN")
        if last is True and next_token is not None:
            issue("PAGINATION_CONTRADICTORY")
        if last is not True and (next_token is None or next_token in seen):
            issue("PAGINATION_INCOMPLETE")
        expected_token = next_token
        terminal = last is True
    if not terminal:
        issue("PAGINATION_INCOMPLETE")
    ids = [native_id(rows(v, "Jira issue").get("id"), "jira") for v in result]
    need(len(ids) == len(set(ids)), "duplicate Jira native IDs")
    return result, {"page_count": len(pages), "terminal_page_seen": terminal, "retrieved_count": len(ids)}


def relation_target_ado(url, tenant):
    """Only recognize IDs in the declared ADO organization; never follow a URL."""
    if not isinstance(url, str):
        return None
    try:
        u = urlsplit(url)
    except ValueError:
        return None
    if (u.scheme, u.hostname) != ("https", "dev.azure.com") or u.username or u.password or u.query or u.fragment:
        return None
    m = re.fullmatch(r"/([^/]+)/(?:[^/]+/)?_apis/wit/workitems/([1-9][0-9]*)", u.path, re.I)
    return m.group(2) if m and m.group(1).casefold() == tenant.casefold() else None


def normalize(bundle):
    obj(bundle, ["schema_version", "program", "sources", "crosswalk", "link_reviews"], "adapter bundle")
    need(bundle["schema_version"] == "1.0", "unsupported adapter contract")
    program = obj(bundle["program"], ["program_id", "as_of", "max_age_days", "inventory", "expectations"], "program")
    as_of = day(program["as_of"], "program as_of")
    source_defs = {}
    for s in items(bundle["sources"], "sources"):
        obj(s, ["source_id", "vendor", "tenant", "project", "query_scope", "evidence_ref", "due_field",
                "jira_dependency_type_ids", "capture"], "source definition")
        sid = string(s["source_id"], "source ID")
        need(sid not in source_defs, "duplicate source ID")
        one_of(s["vendor"], ["ado", "jira"], "source vendor")
        for k in ("tenant", "project", "query_scope", "evidence_ref", "due_field"):
            string(s[k], k)
        types = items(s["jira_dependency_type_ids"], "Jira dependency link type IDs")
        need(all(isinstance(t, str) and t.strip() == t and bool(t) for t in types) and len(types) == len(set(types)),
             "invalid link type IDs")
        need(s["vendor"] == "jira" or not types, "Jira link type IDs only apply to Jira")
        source_defs[sid] = s
    need(bool(source_defs), "declare at least one source")
    # One record per explicit, reviewed native-ID mapping. Tracker assignee is not proof of accountability.
    mappings = {}
    for m in items(bundle["crosswalk"], "crosswalk"):
        obj(m, ["source_id", "native_id", "dependency_id", "mapping_evidence_ref", "owner",
                "owner_evidence_ref", "acknowledgment", "ack_evidence_ref", "attested_revision"], "crosswalk row")
        sid = string(m["source_id"], "mapping source")
        need(sid in source_defs, "mapping references undeclared source")
        rid = string(m["native_id"], "mapping native ID")
        need(bool(re.fullmatch(r"[1-9][0-9]*", rid)), "mapping requires immutable numeric ID")
        eid = string(m["dependency_id"], "mapped dependency ID")
        string(m["mapping_evidence_ref"], "mapping evidence")
        owner = nullable_text(m["owner"], "accountable owner")
        owner_ref = nullable_text(m["owner_evidence_ref"], "owner evidence")
        ack_ref = nullable_text(m["ack_evidence_ref"], "acknowledgment evidence")
        revision = nullable_text(m["attested_revision"], "attested revision")
        one_of(m["acknowledgment"], ["accepted", "declined", "unknown"], "acknowledgment")
        need(owner is None or owner_ref is not None, "accountable owner requires independent evidence")
        need(m["acknowledgment"] == "unknown" or (ack_ref and owner), "explicit acknowledgment needs owner and evidence")
        need((owner is None and m["acknowledgment"] == "unknown") or revision is not None,
             "owner or acknowledgment attestation must bind to observed revision")
        need((sid, rid) not in mappings, "duplicate crosswalk native ID")
        mappings[(sid, rid)] = m

    expectations = {string(rows(e, "expectation").get("dependency_id"), "dependency ID")
                    for e in items(program["expectations"], "expectations")}
    reviews = {}
    for review in items(bundle["link_reviews"], "link reviews"):
        obj(review, ["source_id", "origin_native_id", "origin_revision", "direction", "target_native_id",
                     "link_type", "disposition", "dependency_id", "evidence_ref"], "link review")
        sid = string(review["source_id"], "review source")
        need(sid in source_defs, "review source undeclared")
        key = tuple(string(review[k], k) for k in ("source_id", "origin_native_id", "origin_revision",
                                                  "direction", "target_native_id", "link_type"))
        need(all(re.fullmatch(r"[1-9][0-9]*", key[i]) for i in (1, 4)), "review requires native IDs")
        one_of(review["direction"], ["incoming", "outgoing", "inwardIssue", "outwardIssue"], "link direction")
        one_of(review["disposition"], ["mapped", "not_dependency"], "link disposition")
        string(review["evidence_ref"], "link review evidence")
        if review["disposition"] == "mapped":
            need(string(review["dependency_id"], "review dependency") in expectations, "review dependency not in inventory")
        else:
            need(review["dependency_id"] is None, "not_dependency cannot map a canonical ID")
        need(key not in reviews, "duplicate link review")
        reviews[key] = review

    snapshot = {"schema_version": "1.0", **program, "sources": [], "records": []}
    matched_reviews = set()
    receipts, observations, intake = [], [], []
    for sid, s in sorted(source_defs.items()):
        problems = set()
        def issue(code):
            problems.add(code)
        c = s["capture"]
        coverage, observed, receipt_meta = "unavailable", None, {"retrieved_count": 0}
        projected = []
        if c is None:
            issue("CAPTURE_MISSING")
        else:
            obj(c, ["observed_at", "scope_attested", "error_codes", "payload"], "capture")
            seen_at = utc_timestamp(c["observed_at"], "capture timestamp")
            observed = seen_at.date().isoformat()
            need(seen_at.date() <= as_of, "capture after program as_of")
            need(type(c["scope_attested"]) is bool, "scope_attested boolean required")
            if s["vendor"] == "jira" and not s["jira_dependency_type_ids"]:
                issue("LINK_TYPES_UNCONFIGURED")
            if not c["scope_attested"]:
                issue("SCOPE_NOT_ATTESTED")
            for e in items(c["error_codes"], "error codes"):
                one_of(e, ERROR_CODES, "collection error")
                issue("COLLECTION_" + e.upper())
            payload = c["payload"]
            if payload is None:
                issue("PAYLOAD_MISSING")
            else:
                # Only normalized projections are emitted, not raw work-item content.
                raw, receipt_meta = (ado_items if s["vendor"] == "ado" else jira_items)(payload, issue)
                for item in raw:
                    r = rows(item, "work item")
                    rid = native_id(r.get("id"), s["vendor"])
                    f = rows(r.get("fields"), "work item fields")
                    ado = s["vendor"] == "ado"
                    project = f.get("System.TeamProject") if ado else rows(f.get("project"), "Jira project").get("id")
                    need(project == s["project"], "retrieved work item outside declared project")
                    updated = utc_timestamp(f.get("System.ChangedDate" if ado else "updated"), "record update")
                    need(updated <= seen_at, "record updated after capture")
                    rev = r.get("rev") if ado else f["updated"]
                    if ado:
                        need(type(rev) is int and rev > 0, "ADO revision required")
                    revision = str(rev)
                    if s["due_field"] not in f:
                        issue("DUE_FIELD_NOT_RETURNED")
                    raw_due = f.get(s["due_field"])
                    due = None if raw_due is None else (
                        utc_timestamp(raw_due, "ADO due timestamp").date().isoformat() if "T" in string(raw_due, "due date")
                        else day(raw_due, "due date").isoformat())
                    assignee = f.get("System.AssignedTo" if ado else "assignee")
                    if assignee is not None:
                        assignee = rows(assignee, "assigned identity").get("displayName")
                    assignee = nullable_text(assignee, "reported assignee")
                    relation_field = r.get("relations") if ado else f.get("issuelinks")
                    # Omitted relation field is not an empty list.
                    if relation_field is None:
                        issue("RELATIONS_NOT_RETURNED")
                        relation_field = []
                    links = []
                    for rel in items(relation_field, "dependency relations"):
                        l = rows(rel, "link")
                        if ado:
                            if l.get("rel") not in ADO_RELATIONS:
                                continue
                            links.append((ADO_RELATIONS[l["rel"]], relation_target_ado(l.get("url"), s["tenant"]), l["rel"]))
                        else:
                            typ = rows(l.get("type"), "Jira link type").get("id")
                            if typ not in s["jira_dependency_type_ids"]:
                                continue
                            dirs = [d for d in ("inwardIssue", "outwardIssue") if d in l]
                            need(len(dirs) == 1, "Jira dependency direction ambiguous")
                            target = rows(l[dirs[0]], "Jira linked issue").get("id")
                            links.append((dirs[0], None if target is None else native_id(target, "jira"), typ))
                    projected.append({"native_id": rid, "updated_at": updated.isoformat(), "revision": revision,
                                      "due_on": due, "reported_assignee": assignee, "links": links})
                # Unavailable is not empty complete: a valid empty terminal result may be complete only with attestation.
                coverage = "partial" if problems else "complete"
                if problems and not projected and c["error_codes"]:
                    coverage = "unavailable"
        snapshot["sources"].append({"source_id": sid, "scope": s["query_scope"], "coverage": coverage,
                                    "observed_on": observed, "evidence_ref": s["evidence_ref"]})
        present = {x["native_id"] for x in projected}
        receipts.append({"source_id": sid, "vendor": s["vendor"], "scope": s["query_scope"],
                         "tenant": s["tenant"], "project": s["project"], "due_field": s["due_field"],
                         "scope_attested": None if c is None else c["scope_attested"],
                         "observed_at": None if c is None else c["observed_at"], "coverage": coverage,
                         "evidence_ref": s["evidence_ref"], "capture_sha256": None if c is None else digest(c),
                         "collection_findings": sorted(problems), **receipt_meta})
        for r in sorted(projected, key=lambda x: x["native_id"]):
            rid = r["native_id"]
            m = mappings.get((sid, rid))
            evidence = f"{s['evidence_ref']}:item:{rid}:revision:{r['revision']}"
            link_observations = []
            for d, t, k in sorted(set(r["links"]), key=lambda z: (z[0], z[1] or "", z[2])):
                key = (sid, rid, r["revision"], d, t, k)
                review = reviews.get(key)
                if review is not None:
                    matched_reviews.add(key)
                else:
                    intake.append({"code": "LINK_REVIEW_REQUIRED", "source_id": sid, "native_id": rid,
                                   "target_native_id": t, "link_type": k, "direction": d, "evidence_ref": evidence})
                link_observations.append({"direction": d, "target_native_id": t, "type": k,
                    "target_in_export": t in present,
                    "disposition": None if review is None else review["disposition"],
                    "dependency_id": None if review is None else review["dependency_id"],
                    "review_evidence_ref": None if review is None else review["evidence_ref"]})
            observations.append({"source_id": sid, "native_id": rid, "revision": r["revision"],
                                 "updated_at": r["updated_at"], "reported_assignee": r["reported_assignee"],
                                 "due_on": r["due_on"], "evidence_ref": evidence,
                                 "mapped_dependency_id": None if m is None else m["dependency_id"],
                                 "mapping_evidence_ref": None if m is None else m["mapping_evidence_ref"],
                                 "owner_evidence_ref": None if m is None else m["owner_evidence_ref"],
                                 "ack_evidence_ref": None if m is None else m["ack_evidence_ref"],
                                 "attestation_revision": None if m is None else m["attested_revision"],
                                 "links": link_observations})
            # A relation is only a candidate, never a verified canonical dependency.
            if m is None and any(link["disposition"] is None for link in link_observations):
                intake.append({"code": "UNMAPPED_LINKED_ITEM", "source_id": sid, "native_id": rid, "evidence_ref": evidence})
            if any(t is None or t not in present for _, t, _ in r["links"]):
                intake.append({"code": "LINK_TARGET_NOT_VERIFIED", "source_id": sid, "native_id": rid, "evidence_ref": evidence})
            if m is not None:
                current = m["attested_revision"] == r["revision"]
                if not current and (m["owner"] is not None or m["acknowledgment"] != "unknown"):
                    intake.append({"code": "ATTESTATION_REVISION_MISMATCH", "source_id": sid,
                                   "native_id": rid, "evidence_ref": evidence})
                snapshot["records"].append({"source_id": sid, "record_id": rid, "dependency_id": m["dependency_id"],
                    "owner": m["owner"] if current else None, "due_on": r["due_on"],
                    "acknowledgment": m["acknowledgment"] if current else "unknown",
                    "ack_evidence_ref": m["ack_evidence_ref"] if current else None,
                    "updated_on": r["updated_at"][:10], "evidence_ref": evidence})
        for key, m in sorted(mappings.items()):
            if key[0] == sid and key[1] not in present:
                # Mapping survives a missing or failed collection but does not create a record.
                intake.append({"code": "MAPPED_ITEM_NOT_RETRIEVED", "source_id": sid,
                               "native_id": key[1], "evidence_ref": m["mapping_evidence_ref"]})
    for key in sorted(set(reviews) - matched_reviews):
        intake.append({"code": "LINK_REVIEW_NOT_MATCHED", "source_id": key[0], "native_id": key[1],
                       "evidence_ref": reviews[key]["evidence_ref"]})
    gate = evaluate(snapshot)
    combined = "blocked" if gate["gate"] == "blocked" or intake else gate["gate"]
    boundary = {"analysis_mode": "scoped" if combined == "pass" else "provisional_only",
                "external_actions_authorized": False, "launch_approval_authorized": False,
                "coverage_rule": "Unverified is not missing. Verify coverage before proposing a new record.",
                "tracking_rule": "At least one acceptable tracking source is sufficient; compare all observed eligible records. Required source coverage is separate.",
                "dependency_language": [{"dependency_id": d["dependency_id"], "status": d["tracking_status"],
                    "permitted_statement": {"missing": "No eligible record found within the declared complete fresh scopes.",
                                            "unverified": "Tracking could not be verified; absence is not established.",
                                            "suspected": "Suspected handoff; seek confirmation.",
                                            "recorded": "Eligible record observed; delivery and approval are not established."}[d["tracking_status"]]}
                    for d in gate["dependencies"]]}
    return {"schema_version": "1.0", "input_sha256": digest(bundle), "snapshot": snapshot,
            "source_receipts": receipts, "observations": observations, "intake_findings": intake,
            "integrity_report": gate, "combined_gate": combined, "downstream_boundary": boundary}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    args = p.parse_args()
    try:
        data = json.loads(args.bundle.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicates)
        result = normalize(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        p.exit(2, f"Invalid export bundle: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["combined_gate"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
