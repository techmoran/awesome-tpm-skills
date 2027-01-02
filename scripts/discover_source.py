#!/usr/bin/env python3
"""Discover local mapping candidates from fixed read-only personal sandbox APIs."""
import argparse
import json
import re
import socket
import ssl
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener

from collect_source import (CollectionError, MAX_RESPONSE, NoRedirect, basic, prompt_secret)
from configure_sources import metadata_candidates, safe_output
from program_data_integrity import items, need, obj, reject_duplicates
from source_adapters import rows

ERRORS = ("access_denied", "not_found", "rate_limited", "timeout", "tls_certificate",
          "connection_error", "http_error", "invalid_response", "truncated")

def target_spec(target):
    obj(target, {"vendor", "tenant", "project", "work_item_type"}, "discovery target")
    vendor, tenant, project, kind = (target[k] for k in ("vendor", "tenant", "project", "work_item_type"))
    need(vendor in ("ado", "jira"), "unsupported discovery vendor")
    def matches(value, pattern):
        return isinstance(value, str) and bool(re.fullmatch(pattern, value))
    if vendor == "ado":
        need(matches(tenant, r"[A-Za-z0-9][A-Za-z0-9-]{0,62}"), "invalid ADO organization")
        need(matches(project, r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,63}") and ".." not in project,
             "invalid ADO project")
        need(kind is None or matches(kind, r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,63}") and ".." not in kind,
             "invalid work item type")
    else:
        need(matches(tenant, r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"),
             "Jira Cloud ID required")
        need(matches(project, r"(?:[1-9][0-9]*|[A-Z][A-Z0-9_]{0,63})"), "invalid Jira project key or ID")
        need(kind is None, "work item type filter is ADO-only")
    return dict(target)


def endpoints(target):
    t = target_spec(target)
    if t["vendor"] == "ado":
        base = "https://dev.azure.com/" + quote(t["tenant"], safe="") + "/" + quote(t["project"], safe="") + "/_apis/wit/"
        urls = {"fields": base + "fields?api-version=7.1"}
        if t["work_item_type"] is not None:
            urls["type_fields"] = base + "workitemtypes/" + quote(t["work_item_type"], safe="") + "/fields?api-version=7.1"
        return urls
    base = "https://api.atlassian.com/ex/jira/" + t["tenant"] + "/rest/api/3/"
    return {"project": base + "project/" + quote(t["project"], safe=""),
            "fields": base + "field", "links": base + "issueLinkType"}


class MetadataHTTP:
    """Fixed GET paths only; no arbitrary method, body, query, redirect or proxy."""
    def __init__(self, target, authorization, *, opener=None):
        self.target = target_spec(target)
        self.allowed = endpoints(self.target)
        self.auth = authorization
        self.opener = opener or build_opener(ProxyHandler({}), NoRedirect(),
                                             HTTPSHandler(context=ssl.create_default_context()))

    def request(self, operation):
        need(operation in self.allowed, "metadata operation not allowed")
        url = self.allowed[operation]
        req = Request(url, method="GET", headers={"Authorization": self.auth, "Accept": "application/json"})
        try:
            with self.opener.open(req, timeout=15) as r:
                if r.status != 200 or r.geturl() != url or r.headers.get_content_type() != "application/json":
                    raise CollectionError("invalid_response")
                # No pagination is followed in this bounded slice.
                if r.headers.get("x-ms-continuationtoken") or r.headers.get("Link"):
                    raise CollectionError("truncated")
                raw = r.read(MAX_RESPONSE + 1)
                if len(raw) > MAX_RESPONSE:
                    raise CollectionError("truncated")
                value = json.loads(raw, object_pairs_hook=reject_duplicates)
                expected = list if self.target["vendor"] == "jira" and operation == "fields" else dict
                if not isinstance(value, expected):
                    raise CollectionError("invalid_response")
                return value
        except HTTPError as e:
            code = e.code
            e.close()
            raise CollectionError("access_denied" if code in (401, 403) else "not_found" if code == 404 else
                                  "rate_limited" if code == 429 else "timeout" if code in (408, 504) else
                                  "http_error") from None
        except (TimeoutError, socket.timeout):
            raise CollectionError("timeout") from None
        except ssl.SSLCertVerificationError:
            raise CollectionError("tls_certificate") from None
        except URLError as e:
            raise CollectionError("tls_certificate" if isinstance(e.reason, ssl.SSLCertVerificationError) else
                                  "timeout" if isinstance(e.reason, TimeoutError) else "connection_error") from None
        except (ValueError, UnicodeError):
            raise CollectionError("invalid_response") from None
        except OSError:
            raise CollectionError("connection_error") from None


def ado_values(value):
    value = rows(value, "ADO catalog")
    entries = items(value.get("value"), "ADO catalog entries")
    if "count" in value:
        need(type(value["count"]) is int and value["count"] == len(entries), "ADO catalog count mismatch")
    return entries


def discover(target, http, clock=None):
    t = target_spec(target)
    resolved = None
    result = None
    errors = []
    try:
        if t["vendor"] == "ado":
            fields = ado_values(http.request("fields"))
            if t["work_item_type"] is not None:
                type_fields = ado_values(http.request("type_fields"))
                ids = [rows(f, "type field").get("referenceName") for f in type_fields]
                need(all(isinstance(x, str) and x for x in ids) and len(ids) == len(set(ids)),
                     "invalid work item type field list")
                allowed = set(ids)
                fields = [f for f in fields if rows(f, "field").get("referenceName") in allowed]
            result = metadata_candidates("ado", {"value": fields})
            # The WIT project route is selected, not an independent identity proof.
            resolved = t["project"]
        else:
            project = rows(http.request("project"), "Jira project")
            pid = project.get("id")
            key = project.get("key")
            need(isinstance(pid, str) and bool(re.fullmatch(r"[1-9][0-9]*", pid)), "invalid Jira project ID")
            if t["project"].isdigit():
                need(pid == t["project"], "Jira project ID mismatch")
            else:
                need(key == t["project"], "Jira project key mismatch")
            fields = http.request("fields")
            links = http.request("links")
            result = metadata_candidates("jira", fields, links)
            resolved = pid
    except CollectionError as e:
        errors = [e.code if e.code in ERRORS else "invalid_response"]
    except (ValueError, TypeError, KeyError, OverflowError):
        errors = ["invalid_response"]
    if errors:
        result, resolved = None, None
    observed = (clock or (lambda: datetime.now(timezone.utc)))()
    need(observed.tzinfo is not None, "explicit timezone required")
    return {"schema_version": "1.0", "mode": "personal-sandbox-read-only",
            "target": t, "resolved_project": resolved, "observed_at": observed.astimezone(timezone.utc).isoformat(),
            "errors": errors, "candidates": result, "scope_verified": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--vendor", choices=["ado", "jira"], required=True)
    p.add_argument("--tenant", required=True, help="ADO organization slug or Jira Cloud ID; not a URL")
    p.add_argument("--project", required=True, help="ADO project name or Jira project key/numeric ID")
    p.add_argument("--work-item-type", help="Optional ADO type for candidate intersection")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--confirm-personal-sandbox", action="store_true")
    args = p.parse_args()
    try:
        need(args.confirm_personal_sandbox, "confirm personal fictional scope")
        need(sys.stdin.isatty(), "private interactive terminal required")
        need(not args.out.exists(), "output exists")
        t = target_spec({"vendor": args.vendor, "tenant": args.tenant, "project": args.project,
                         "work_item_type": args.work_item_type})
        # Reject inappropriate output paths before requesting credentials or contacting a source.
        from configure_sources import validate_output
        validate_output(args.out)
        print("Read-only metadata target:", t["vendor"], "/", t["tenant"], "/", t["project"], file=sys.stderr)
        if t["vendor"] == "ado":
            auth = basic("", prompt_secret("Organization-scoped Work Items (Read) PAT: "))
        else:
            email = input("Personal Atlassian account email: ").strip()
            need(bool(email) and "@" in email, "personal Jira email required")
            auth = basic(email, prompt_secret("Scoped Jira read API token: "))
        receipt = discover(t, MetadataHTTP(t, auth))
        safe_output(args.out, receipt)
        print("Local metadata receipt saved. Scope is NOT verified.", file=sys.stderr)
        if receipt["errors"]:
            print("Discovery status:", ", ".join(receipt["errors"]), file=sys.stderr)
            return 1
        print("Discovery status: candidates retrieved; operator selection required.", file=sys.stderr)
        return 0
    except (ValueError, OSError, TypeError, KeyError, EOFError, KeyboardInterrupt):
        p.exit(2, "Invalid target, credentials or output path; no successful discovery receipt saved.\n")


if __name__ == "__main__":
    raise SystemExit(main())
