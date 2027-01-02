#!/usr/bin/env python3
"""Portable, credential-free configuration for the personal read-only pilot."""
import argparse
import json
import re
import sys
from pathlib import Path

from collect_source import validate_source, write_new
from program_data_integrity import items, need, obj, reject_duplicates, string
from source_adapters import normalize, rows, utc_timestamp

CONFIG_VERSION = "1.0"
MODE = "personal-sandbox-read-only"
SOURCE_FIELDS = {"source_id", "vendor", "tenant", "project", "due_field",
                 "jira_dependency_type_ids"}
MAX_BYTES = 8 * 1024 * 1024
MAX_SOURCES = 20


def read_json(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    need(len(raw) <= MAX_BYTES, "input exceeds size limit")
    return json.loads(raw, object_pairs_hook=reject_duplicates)


def validate_output(path):
    """Only write to ignored .local inside a Git checkout."""
    path = Path(path).resolve()
    for parent in path.parents:
        if (parent / ".git").exists():
            need(".local" in path.relative_to(parent).parts[:-1], "use ignored .local directory")
            break
    if path.exists():
        raise FileExistsError("output exists")
    need(path.parent.is_dir(), "output directory must exist")
    return path


def safe_output(path, value):
    write_new(validate_output(path), value)


def source_spec(config):
    obj(config, SOURCE_FIELDS, "configured source")
    sid = string(config["source_id"], "source ID")
    need(bool(re.fullmatch(r"[a-z][a-z0-9-]{0,62}", sid)), "invalid source ID")
    types = items(config["jira_dependency_type_ids"], "link type IDs")
    # Deliberately fixed scope and evidence labels. A declaration is not an attestation.
    s = {**config, "jira_dependency_type_ids": list(types),
         "query_scope": "Personal fictional project: all work items visible to authorized read query",
         "evidence_ref": "sandbox:" + sid, "capture": None}
    return validate_source(s)


def configured_sources(config):
    obj(config, {"schema_version", "mode", "sources"}, "connector configuration")
    need(config["schema_version"] == CONFIG_VERSION, "unsupported config version")
    need(config["mode"] == MODE, "only the personal read-only mode is supported")
    sources = items(config["sources"], "sources")
    need(1 <= len(sources) <= MAX_SOURCES, "invalid source count")
    specs = [source_spec(s) for s in sources]
    ids = [s["source_id"] for s in specs]
    targets = [(s["vendor"], s["tenant"].casefold(), s["project"].casefold()) for s in specs]
    need(len(ids) == len(set(ids)), "duplicate source ID")
    need(len(targets) == len(set(targets)), "duplicate source target")
    return specs


def build(config, independent_program):
    specs = configured_sources(config)
    program = rows(independent_program, "independent program")
    need(bool(items(program.get("expectations"), "independent expectations")),
         "independent inventory must have at least one expectation")
    bundle = {"schema_version": "1.0", "program": program, "sources": specs,
              "crosswalk": [], "link_reviews": []}
    # Reuse the deterministic contract; reject unknown source references, bad dates,
    # duplicate expectations, malformed inventory or other invalid inputs.
    report = normalize(bundle)
    need(report["combined_gate"] == "blocked", "uncollected sources cannot pass")
    return bundle


def identifier(value, pattern, label):
    need(isinstance(value, str) and bool(re.fullmatch(pattern, value)), label)
    return value


def label(value):
    need(isinstance(value, str) and 0 < len(value) <= 256 and value.strip() == value
         and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value), "invalid metadata label")
    return value


def metadata_candidates(vendor, fields, links=None):
    """Project only explicitly date-typed fields and Jira link metadata from local exports.
    Candidate labels do not identify a due date or prove applicability to a work item type.
    """
    need(vendor in ("ado", "jira"), "unsupported metadata vendor")
    fields = items(rows(fields, "ADO field catalog").get("value"), "ADO fields") if vendor == "ado" else items(fields, "Jira fields")
    result = {"vendor": vendor, "date_fields": [], "link_types": [],
              "scope_verified": False, "selection_required": True}
    seen = set()
    for f in fields:
        f = rows(f, "field")
        if vendor == "ado":
            if f.get("type") != "dateTime":
                continue
            ref = f.get("referenceName")
        else:
            schema = f.get("schema")
            if not isinstance(schema, dict) or schema.get("type") not in ("date", "datetime"):
                continue
            ref = f.get("id")
        ref = identifier(ref, r"[A-Za-z][A-Za-z0-9_.]*", "invalid field ID")
        need(ref not in seen, "duplicate date field ID")
        seen.add(ref)
        result["date_fields"].append({"id": ref, "name": label(f.get("name"))})
    if vendor == "ado":
        need(links is None, "ADO dependency relations use fixed supported link types")
    else:
        if links is not None:
            seen = set()
            for link in items(rows(links, "Jira link catalog").get("issueLinkTypes"), "Jira links"):
                link = rows(link, "link type")
                ref = identifier(link.get("id"), r"[1-9][0-9]*", "invalid link ID")
                need(ref not in seen, "duplicate link ID")
                seen.add(ref)
                result["link_types"].append({"id": ref, "name": label(link.get("name")),
                                             "inward": label(link.get("inward")),
                                             "outward": label(link.get("outward"))})
    result["date_fields"].sort(key=lambda x: x["id"])
    result["link_types"].sort(key=lambda x: x["id"])
    return result


def verify_metadata(spec, fields, links=None):
    """Check selection against an operator-supplied catalog, not the authenticated site."""
    candidates = metadata_candidates(spec["vendor"], fields, links)
    need(spec["due_field"] in {f["id"] for f in candidates["date_fields"]},
         "configured date field not in supplied catalog")
    if spec["vendor"] == "jira":
        need(links is not None, "supply Jira link type catalog")
        need(set(spec["jira_dependency_type_ids"]) <= {l["id"] for l in candidates["link_types"]},
             "configured link type not in supplied catalog")
    return {"source_id": spec["source_id"], "mapping_in_catalog": True,
            "catalog_authenticated": False, "scope_verified": False,
            "operator_semantic_review_required": True}


def status(bundle):
    report = normalize(bundle)
    return {"combined_gate": report["combined_gate"],
            "sources": [{"source_id": s["source_id"], "vendor": s["vendor"],
                         "coverage": s["coverage"], "records_retrieved": s["retrieved_count"],
                         "scope_attested": s["scope_attested"],
                         "findings": s["collection_findings"]} for s in report["source_receipts"]],
            "external_actions_authorized": False, "launch_approval_authorized": False}


def wizard(ask=input):
    print("Personal fictional read-only sandbox setup. Never enter credentials here.")
    need(ask("Confirm personal sandbox only (type YES): ").strip() == "YES",
         "personal sandbox confirmation required")
    sources = []
    while True:
        need(len(sources) < MAX_SOURCES, "source limit exceeded")
        vendor = ask("Source type (ado/jira): ").strip().lower()
        need(vendor in ("ado", "jira"), "unsupported vendor")
        sid = ask("Unique source ID (e.g. engineering): ").strip()
        if vendor == "ado":
            tenant = ask("ADO organization slug: ").strip()
            project = ask("ADO project name: ").strip()
            due = ask("Reviewed date field reference name: ").strip()
            links = []
        else:
            tenant = ask("Jira Cloud ID (UUID): ").strip()
            project = ask("Jira numeric project ID: ").strip()
            due = ask("Reviewed date field ID (e.g. duedate): ").strip()
            links = [x.strip() for x in ask("Reviewed dependency link type IDs (comma-separated): ").split(",")]
        spec = {"source_id": sid, "vendor": vendor, "tenant": tenant, "project": project,
                "due_field": due, "jira_dependency_type_ids": links}
        source_spec(spec)
        sources.append(spec)
        config = {"schema_version": CONFIG_VERSION, "mode": MODE, "sources": sources}
        configured_sources(config)
        answer = ask("Add another source (y/n): ").strip().lower()
        need(answer in ("y", "n"), "answer y or n")
        if answer == "n":
            return config


def reviewed_discovery(receipt):
    """Validate local receipt shape; this does not authenticate the saved receipt."""
    from discover_source import target_spec
    obj(receipt, {"schema_version", "mode", "target", "resolved_project", "observed_at",
                  "errors", "candidates", "scope_verified"}, "metadata receipt")
    need(receipt["schema_version"] == "1.0" and receipt["mode"] == MODE,
         "unsupported discovery receipt")
    need(receipt["scope_verified"] is False and receipt["errors"] == [], "successful unverified receipt required")
    utc_timestamp(receipt["observed_at"], "metadata observation")
    t = target_spec(receipt["target"])
    project = receipt["resolved_project"]
    if t["vendor"] == "ado":
        need(project == t["project"], "ADO target mismatch")
    else:
        identifier(project, r"[1-9][0-9]*", "invalid resolved Jira project")
        need(not t["project"].isdigit() or project == t["project"], "Jira target mismatch")
    c = obj(receipt["candidates"], {"vendor", "date_fields", "link_types", "scope_verified",
                                   "selection_required"}, "metadata candidates")
    need(c["vendor"] == t["vendor"] and c["scope_verified"] is False and c["selection_required"] is True,
         "candidate scope/selection mismatch")
    dates, links = items(c["date_fields"], "date fields"), items(c["link_types"], "link types")
    date_ids, link_ids = [], []
    for f in dates:
        obj(f, {"id", "name"}, "date candidate")
        date_ids.append(identifier(f["id"], r"[A-Za-z][A-Za-z0-9_.]*", "invalid date ID"))
        label(f["name"])
    for link in links:
        obj(link, {"id", "name", "inward", "outward"}, "link candidate")
        link_ids.append(identifier(link["id"], r"[1-9][0-9]*", "invalid link ID"))
        for k in ("name", "inward", "outward"):
            label(link[k])
    need(bool(date_ids) and len(date_ids) == len(set(date_ids)), "no unique date candidates")
    need(len(link_ids) == len(set(link_ids)), "duplicate link candidates")
    need((t["vendor"] == "ado" and not links) or (t["vendor"] == "jira" and bool(links)),
         "missing or unexpected link candidates")
    return t, project, c


def wizard_from_discovery(receipts, ask=input, show=print):
    need(1 <= len(receipts) <= MAX_SOURCES, "invalid receipt count")
    reviewed = [reviewed_discovery(r) for r in receipts]
    show("Local discovery receipts are untrusted evidence; review target and meaning of each mapping.")
    need(ask("Confirm personal fictional sandboxes only (type YES): ").strip() == "YES",
         "personal sandbox confirmation required")
    sources = []
    for t, project, c in reviewed:
        show(f"Target: {t['vendor']} / {t['tenant']} / {project}")
        sid = ask("Unique source ID: ").strip()
        show("Date field candidates (select commitment due date, not updated date):")
        for f in c["date_fields"]:
            show(f"  {f['id']} | {f['name']}")
        due = ask("Reviewed date field ID: ").strip()
        need(due in {f["id"] for f in c["date_fields"]}, "date not in receipt")
        links = []
        if t["vendor"] == "jira":
            show("Link candidates (review execution dependency semantics):")
            for link in c["link_types"]:
                show(f"  {link['id']} | {link['name']} ({link['inward']} / {link['outward']})")
            links = [x.strip() for x in ask("Reviewed dependency IDs (comma-separated): ").split(",")]
            need(set(links) <= {l["id"] for l in c["link_types"]}, "link ID not in receipt")
        need(ask("Confirm target and mapping semantics reviewed (type YES): ").strip() == "YES",
             "mapping review required")
        sources.append({"source_id": sid, "vendor": t["vendor"], "tenant": t["tenant"],
                        "project": project, "due_field": due, "jira_dependency_type_ids": links})
    config = {"schema_version": CONFIG_VERSION, "mode": MODE, "sources": sources}
    configured_sources(config)
    return config


def emit(value):
    print(json.dumps(value, indent=2, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("init", help="interactive local configuration; no tokens")
    q.add_argument("--out", type=Path, required=True)
    q.add_argument("--discovery", type=Path, action="append", help="use one saved discovery receipt per source")
    q = sub.add_parser("validate", help="validate configuration syntax and target uniqueness")
    q.add_argument("--config", type=Path, required=True)
    q = sub.add_parser("build", help="combine config and an independent program inventory")
    q.add_argument("--config", type=Path, required=True)
    q.add_argument("--program", type=Path, required=True)
    q.add_argument("--out", type=Path, required=True)
    q = sub.add_parser("inspect-metadata", help="list date and link candidates from saved metadata")
    q.add_argument("--vendor", choices=["ado", "jira"], required=True)
    q.add_argument("--fields", type=Path, required=True)
    q.add_argument("--links", type=Path)
    q = sub.add_parser("check-mapping", help="check configured selection against saved catalog")
    q.add_argument("--config", type=Path, required=True)
    q.add_argument("--source", required=True)
    q.add_argument("--fields", type=Path, required=True)
    q.add_argument("--links", type=Path)
    q = sub.add_parser("status", help="minimized local coverage summary; no identifiers or assignees beyond source ID")
    q.add_argument("--bundle", type=Path, required=True)
    args = p.parse_args()
    try:
        if args.command == "init":
            need(sys.stdin.isatty(), "interactive terminal required")
            need(not args.out.exists(), "output exists")
            validate_output(args.out)
            config = wizard_from_discovery([read_json(f) for f in args.discovery]) if args.discovery else wizard()
            safe_output(args.out, config)
        elif args.command == "validate":
            sources = configured_sources(read_json(args.config))
            emit({"valid": True, "source_count": len(sources), "connected": False,
                  "scope_verified": False})
        elif args.command == "build":
            safe_output(args.out, build(read_json(args.config), read_json(args.program)))
        elif args.command == "inspect-metadata":
            emit(metadata_candidates(args.vendor, read_json(args.fields),
                                     read_json(args.links) if args.links else None))
        elif args.command == "check-mapping":
            sources = configured_sources(read_json(args.config))
            specs = [s for s in sources if s["source_id"] == args.source]
            need(len(specs) == 1, "unknown source")
            emit(verify_metadata(specs[0], read_json(args.fields),
                                 read_json(args.links) if args.links else None))
        else:
            emit(status(read_json(args.bundle)))
    except (ValueError, TypeError, KeyError, OSError, EOFError, KeyboardInterrupt):
        p.exit(2, "Invalid input, mapping or output path; no authorized collection performed. Review configuration and setup guide.\n")


if __name__ == "__main__":
    main()
