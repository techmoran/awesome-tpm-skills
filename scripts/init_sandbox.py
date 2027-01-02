#!/usr/bin/env python3
"""Initialize a local fictional RIDGE bundle for a personal two-source pilot."""
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from collect_source import validate_source, write_new
from program_data_integrity import day


def build_bundle(ado_org, ado_project, ado_due_field, jira_cloud_id, jira_project_id, jira_link_ids, as_of):
    date = day(as_of, "as_of")
    source_specs = [
        {"source_id": "ado-ridge", "vendor": "ado", "tenant": ado_org, "project": ado_project,
         "query_scope": "Personal fictional RIDGE ADO sandbox: flat project work items",
         "evidence_ref": "sandbox:ado-ridge", "due_field": ado_due_field,
         "jira_dependency_type_ids": [], "capture": None},
        {"source_id": "jira-ridge", "vendor": "jira", "tenant": jira_cloud_id, "project": jira_project_id,
         "query_scope": "Personal fictional RIDGE Jira sandbox: project issue search",
         "evidence_ref": "sandbox:jira-ridge", "due_field": "duedate",
         "jira_dependency_type_ids": jira_link_ids, "capture": None}
    ]
    for spec in source_specs:
        validate_source(spec)
    def expected(eid, name, certainty, critical, days, sources):
        return {"dependency_id": eid, "certainty": certainty, "critical": critical,
                "needed_by": (date + timedelta(days=days)).isoformat(), "tracking_sources": sources,
                "evidence_ref": f"fictional:independent-ridge-plan:{name}"}
    return {"schema_version": "1.0",
            "program": {"program_id": "PROJECT-RIDGE-PILOT", "as_of": as_of, "max_age_days": 7,
                        "inventory": {"coverage": "complete", "scope": "Five fictional RIDGE handoff expectations only",
                                      "evidence_ref": "fictional:independent-ridge-plan"},
                        "expectations": [
                            expected("D1","security","confirmed",True,12,["ado-ridge","jira-ridge"]),
                            expected("D2","capacity","confirmed",True,7,["ado-ridge"]),
                            expected("D3","vendor","confirmed",True,9,["jira-ridge"]),
                            expected("D4","legal","suspected",False,15,["ado-ridge"]),
                            expected("D5","network","confirmed",True,12,["ado-ridge","jira-ridge"])]},
            "sources": source_specs, "crosswalk": [], "link_reviews": []}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ado-org",required=True)
    p.add_argument("--ado-project",required=True)
    p.add_argument("--ado-due-field",required=True)
    p.add_argument("--jira-cloud-id",required=True)
    p.add_argument("--jira-project-id",required=True)
    p.add_argument("--jira-link-type-id",action="append",required=True)
    p.add_argument("--as-of",default=datetime.now(timezone.utc).date().isoformat())
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    try:
        result=build_bundle(args.ado_org,args.ado_project,args.ado_due_field,args.jira_cloud_id,
                            args.jira_project_id,args.jira_link_type_id,args.as_of)
        write_new(args.out,result)
    except (ValueError,OSError,TypeError,KeyError):
        p.exit(2,"Invalid sandbox metadata or output already exists. No collection performed.\n")


if __name__=="__main__":
    main()
