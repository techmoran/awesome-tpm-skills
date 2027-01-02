#!/usr/bin/env python3
"""Explicitly authorized sandbox-only read requests; output a minimized local adapter bundle.

Credentials are prompted in the user's terminal, never placed in arguments or output.
No create/update/delete calls, arbitrary URLs, redirects, or automatic retries.
"""
import argparse
import base64
import copy
import getpass
import hashlib
import json
import os
import re
import socket
import ssl
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPSHandler, HTTPRedirectHandler, ProxyHandler, Request, build_opener
from program_data_integrity import day, items, need, obj, reject_duplicates, string
from source_adapters import native_id, relation_target_ado, rows, utc_timestamp

ADO_VERSION = "7.1"
MAX_RESPONSE = 8 * 1024 * 1024
SOURCE_KEYS = ["source_id", "vendor", "tenant", "project", "query_scope", "evidence_ref",
               "due_field", "jira_dependency_type_ids", "capture"]


class CollectionError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def clean_token(value):
    need(isinstance(value, str) and bool(value) and not any(c.isspace() for c in value), "invalid credential")
    return value


def basic(user, token):
    need(isinstance(user, str) and ":" not in user and not any(c in user for c in "\r\n"), "invalid credential identity")
    return "Basic " + base64.b64encode((user + ":" + clean_token(token)).encode()).decode("ascii")


def validate_source(s):
    obj(s, SOURCE_KEYS, "source")
    for k in ("source_id", "tenant", "project", "query_scope", "evidence_ref", "due_field"):
        string(s[k], k)
    need(s["vendor"] in ("ado", "jira"), "unsupported vendor")
    need(bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9_.]*", s["due_field"])), "invalid due field name")
    if s["vendor"] == "ado":
        need(bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,62}", s["tenant"])), "invalid ADO organization slug")
        need(bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,63}", s["project"])), "invalid sandbox ADO project name")
        need(not s["jira_dependency_type_ids"], "Jira link type IDs only for Jira")
    else:
        need(bool(re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", s["tenant"])), "Jira tenant must be cloud ID UUID")
        need(bool(re.fullmatch(r"[1-9][0-9]*", s["project"])), "Jira project must be immutable numeric ID")
        types = items(s["jira_dependency_type_ids"], "Jira dependency type IDs")
        need(bool(types) and all(isinstance(t, str) and bool(re.fullmatch(r"[1-9][0-9]*", t)) for t in types)
             and len(types) == len(set(types)), "configure reviewed Jira dependency link type IDs")
    return s


def endpoints(s):
    if s["vendor"] == "ado":
        prefix = "https://dev.azure.com/" + quote(s["tenant"], safe="") + "/" + quote(s["project"], safe="") + "/_apis/wit/"
        return {"wiql": prefix + "wiql", "items": prefix + "workitems"}
    return {"search": "https://api.atlassian.com/ex/jira/" + s["tenant"] + "/rest/api/3/search/jql"}


class ReadOnlyHTTP:
    """Endpoint and method allowlist plus no redirect, no ambient proxy, bounded JSON."""
    def __init__(self, source, authorization, timeout=15, opener=None):
        self.allowed = endpoints(validate_source(source))
        self.auth = authorization
        need(type(timeout) is int and 1 <= timeout <= 30, "timeout must be 1–30 seconds")
        self.timeout = timeout
        # Do not route credentials through environment proxy settings.
        self.opener = opener or build_opener(ProxyHandler({}), NoRedirect(),
                                             HTTPSHandler(context=ssl.create_default_context()))

    def request(self, endpoint, method, query=None, body=None):
        need(endpoint in self.allowed, "endpoint not allowed")
        expected = "GET" if endpoint == "items" else "POST"
        need(method == expected and ((body is None) == (method == "GET")), "method/body not allowed")
        # Callers cannot set a destination or endpoint path.
        q = urlencode(query or {})
        url = self.allowed[endpoint] + ("?" + q if q else "")
        data = None if body is None else json.dumps(body, separators=(",", ":")).encode()
        req = Request(url, data=data, method=method,
                      headers={"Authorization": self.auth, "Accept": "application/json",
                               "Content-Type": "application/json"})
        try:
            with self.opener.open(req, timeout=self.timeout) as r:
                if r.status != 200 or r.geturl() != url:
                    raise CollectionError("other")
                if r.headers.get_content_type() != "application/json":
                    raise CollectionError("other")
                raw = r.read(MAX_RESPONSE + 1)
                if len(raw) > MAX_RESPONSE:
                    raise CollectionError("truncated")
                value = json.loads(raw, object_pairs_hook=reject_duplicates)
                if not isinstance(value, dict):
                    raise CollectionError("other")
                return value
        except HTTPError as e:
            e.close()
            raise CollectionError("access_denied" if e.code in (401, 403) else
                                  "rate_limited" if e.code == 429 else
                                  "timeout" if e.code in (408, 504) else "other") from None
        except (TimeoutError, socket.timeout):
            raise CollectionError("timeout") from None
        except ssl.SSLCertVerificationError:
            raise CollectionError("tls_certificate") from None
        except URLError as e:
            if isinstance(e.reason, ssl.SSLCertVerificationError):
                raise CollectionError("tls_certificate") from None
            raise CollectionError("timeout" if isinstance(e.reason, TimeoutError) else "other") from None
        except (ValueError, OSError, UnicodeError):
            raise CollectionError("other") from None


def only_field(out, raw, key, convert=lambda v: v):
    if key in raw:
        out[key] = convert(raw[key])


def identity(value):
    if value is None:
        return None
    name = rows(value, "identity").get("displayName")
    if name is not None:
        string(name, "display name")
        need(len(name) <= 256 and not any(ord(c) < 32 for c in name), "invalid display name")
    return {"displayName": name}


def safe_due(value):
    if value is not None:
        string(value, "due field")
        if "T" in value:
            utc_timestamp(value, "due timestamp")
        else:
            day(value, "due date")
    return value


def project_ado_item(raw, source):
    r = rows(raw, "ADO work item")
    f = rows(r["fields"], "ADO fields")
    need(f.get("System.TeamProject") == source["project"], "out-of-scope ADO work item")
    native_id(r.get("id"), "ado")
    utc_timestamp(f.get("System.ChangedDate"), "ADO update")
    need(type(r.get("rev")) is int and r["rev"] > 0, "invalid ADO revision")
    fields = {"System.TeamProject": f["System.TeamProject"], "System.ChangedDate": f["System.ChangedDate"]}
    only_field(fields, f, source["due_field"], safe_due)
    only_field(fields, f, "System.AssignedTo", identity)
    out = {"id": r["id"], "rev": r["rev"], "fields": fields}
    if "relations" in r:
        rels = []
        for l in items(r["relations"], "ADO relations"):
            rel = rows(l, "ADO relation")
            if rel.get("rel") not in ("System.LinkTypes.Dependency-Forward", "System.LinkTypes.Dependency-Reverse"):
                continue
            target = relation_target_ado(rel.get("url"), source["tenant"])
            rels.append({"rel": rel["rel"], "url": None if target is None else
                "https://dev.azure.com/" + source["tenant"] + "/_apis/wit/workItems/" + target})
        out["relations"] = rels
    return out


def project_jira_issue(raw, source):
    r = rows(raw, "Jira issue")
    f = rows(r["fields"], "Jira fields")
    need(rows(f["project"], "Jira project").get("id") == source["project"], "out-of-scope Jira issue")
    native_id(r.get("id"), "jira")
    fields = {"project": {"id": f["project"]["id"]}}
    utc_timestamp(f.get("updated"), "Jira update")
    fields["updated"] = f["updated"]
    only_field(fields, f, source["due_field"], safe_due)
    only_field(fields, f, "assignee", identity)
    if "issuelinks" in f:
        rels = []
        for l in items(f["issuelinks"], "Jira links"):
            rel = rows(l, "Jira link")
            typ = rows(rel.get("type"), "link type").get("id")
            if typ not in source["jira_dependency_type_ids"]:
                continue
            direction = [k for k in ("inwardIssue", "outwardIssue") if k in rel]
            need(len(direction) == 1, "ambiguous Jira link direction")
            d = direction[0]
            target = rows(rel[d], "linked issue").get("id")
            if target is not None:
                native_id(target, "jira")
            rels.append({"type": {"id": typ}, d: {} if target is None else {"id": target}})
        fields["issuelinks"] = rels
    return {"id": r["id"], "fields": fields}


def token_fingerprint(token):
    if token is None:
        return None
    need(isinstance(token, str) and bool(token), "invalid page token")
    return "sha256:" + hashlib.sha256(token.encode()).hexdigest()


def collect_ado(source, http, max_items, max_pages):
    errors = set()
    result = None
    try:
        # The project is fixed by endpoint and macro, not by interpolated untrusted query text.
        raw = http.request("wiql", "POST", {"api-version": ADO_VERSION, "$top": max_items + 1},
                           {"query": "SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project ORDER BY [System.Id]"})
        need(raw.get("queryType") == "flat", "expected flat WIQL response")
        ids = [int(native_id(rows(i, "WIQL item").get("id"), "ado")) for i in items(raw.get("workItems"), "WIQL workItems")]
        need(len(ids) == len(set(ids)), "duplicate WIQL IDs")
        query_as_of = raw.get("asOf")
        if query_as_of is not None:
            utc_timestamp(query_as_of, "WIQL asOf")
        else:
            # Never claim a consistent snapshot when the query time isn't supplied.
            errors.add("other")
        # Exact cap or above must be conservative even if there may be no more.
        limited = len(ids) >= max_items + 1
        if limited:
            errors.add("truncated")
        kept = ids[:max_items]
        result = {"query": {"queryType": "flat", "workItems": [{"id": i} for i in kept]},
                  "query_limited": limited, "batches": []}
        # The retrieval budget applies also to multi-batch requests.
        batches = [kept[i:i+100] for i in range(0, len(kept), 100)]
        if len(batches) > max_pages:
            errors.add("truncated")
        for batch in batches[:max_pages]:
            params = {"api-version": ADO_VERSION, "ids": ",".join(map(str, batch)), "$expand": "Relations",
                      "errorPolicy": "Omit"}
            if query_as_of is not None:
                params["asOf"] = query_as_of
            r = http.request("items", "GET", params)
            values = items(r.get("value"), "ADO work items")
            need(type(r.get("count")) is int, "invalid ADO count")
            projected = [project_ado_item(x, source) for x in values]
            returned = [x["id"] for x in projected]
            need(len(returned) == len(set(returned)) and set(returned) <= set(batch), "unexpected ADO batch IDs")
            if set(returned) != set(batch):
                errors.add("other")
            result["batches"].append({"count": r["count"], "value": projected})
    except CollectionError as exc:
        errors.add(exc.code)
    except (ValueError, TypeError, KeyError, OverflowError):
        errors.add("other")
    return result, sorted(errors)


def collect_jira(source, http, max_items, max_pages):
    errors, pages, token, seen, count, seen_ids = set(), [], None, set(), 0, set()
    try:
        for _ in range(max_pages):
            if count >= max_items:
                errors.add("truncated")
                break
            body = {"jql": "project = " + source["project"] + " ORDER BY key ASC",
                    "maxResults": min(50, max_items - count),
                    "fields": sorted({"project", "updated", "assignee", source["due_field"], "issuelinks"})}
            if token is not None:
                body["nextPageToken"] = token
            response = http.request("search", "POST", body=body)
            raw_issues = items(response.get("issues"), "Jira issues")
            projected = [project_jira_issue(x, source) for x in raw_issues]
            ids = [r["id"] for r in projected]
            need(len(ids) == len(set(ids)) and not (seen_ids & set(ids)), "duplicate Jira issue")
            if len(projected) > max_items - count:
                errors.add("truncated")
                break
            last, next_token = response.get("isLast"), response.get("nextPageToken")
            pages.append({"request_token": token_fingerprint(token),
                          "response": {"isLast": last, "nextPageToken": token_fingerprint(next_token),
                                       "issues": projected}})
            count += len(projected)
            seen_ids.update(ids)
            if type(last) is not bool or (last is True and next_token is not None):
                errors.add("other")
                break
            if last is True:
                break
            if next_token is None or next_token == token or next_token in seen:
                errors.add("other")
                break
            seen.add(token)
            token = next_token
        else:
            errors.add("truncated")
        if not pages or pages[-1]["response"]["isLast"] is not True:
            errors.add("truncated")
    except CollectionError as exc:
        errors.add(exc.code)
    except (ValueError, TypeError, KeyError, OverflowError):
        errors.add("other")
    return ({"pages": pages} if pages else None), sorted(errors)


def collect(bundle, source_id, http, *, attest_scope=False, max_items=500, max_pages=20, clock=None):
    obj(bundle, ["schema_version", "program", "sources", "crosswalk", "link_reviews"], "bundle")
    need(bundle["schema_version"] == "1.0", "unsupported bundle contract")
    need(type(max_items) is int and 1 <= max_items <= 1000 and type(max_pages) is int and 1 <= max_pages <= 30,
         "sandbox bounds: 1–1000 items, 1–30 pages/batches")
    need(type(attest_scope) is bool, "scope attestation must be boolean")
    result = copy.deepcopy(bundle)
    sources = [s for s in items(result["sources"], "sources") if rows(s, "source").get("source_id") == source_id]
    need(len(sources) == 1, "select one unique declared source")
    src = validate_source(sources[0])
    fn = collect_ado if src["vendor"] == "ado" else collect_jira
    payload, errors = fn(src, http, max_items, max_pages)
    observed = (clock or (lambda: datetime.now(timezone.utc)))()
    need(observed.tzinfo is not None, "clock needs timezone")
    # A fresh capture may be newer than the old program date. Do not modify independent program as_of;
    # the setup guide instructs the operator to set it appropriately before running the gate.
    src["capture"] = {"observed_at": observed.astimezone(timezone.utc).isoformat(),
                      "scope_attested": attest_scope and not errors, "error_codes": errors, "payload": payload}
    return result


def write_new(path, value):
    # Explicit output, never overwrite prior evidence. Mode 0600 on POSIX; Windows uses inherited ACL.
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w", encoding="utf-8") as f:
        json.dump(value, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def prompt_secret(label):
    if not sys.stdin.isatty():
        raise ValueError("run in a private interactive terminal")
    # Fail closed if echo suppression isn't supported.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        return getpass.getpass(label)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("--source", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--confirm-personal-sandbox", action="store_true",
                   help="confirm this one source is a personally controlled fictional sandbox")
    p.add_argument("--attest-scope", action="store_true",
                   help="operator attests scope and permission coverage; never implied by HTTP success")
    p.add_argument("--max-items", type=int, default=500)
    p.add_argument("--max-pages", type=int, default=20)
    args = p.parse_args()
    try:
        need(args.confirm_personal_sandbox, "explicit personal fictional sandbox confirmation required")
        need(1 <= args.max_items <= 1000 and 1 <= args.max_pages <= 30, "sandbox retrieval budget exceeded")
        need(sys.stdin.isatty(), "run in a private interactive terminal")
        need(not args.out.exists(), "output exists; choose a new file")
        # Even a fictional live export is intentionally local. Prevent accidental repository output
        # except within an explicitly ignored .local directory.
        resolved = args.out.resolve()
        for parent in resolved.parents:
            if (parent / ".git").exists():
                need(".local" in resolved.relative_to(parent).parts[:-1], "place captures in ignored .local or outside Git checkout")
                break
        data = json.loads(args.bundle.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicates)
        obj(data, ["schema_version", "program", "sources", "crosswalk", "link_reviews"], "bundle")
        need(data["schema_version"] == "1.0", "unsupported bundle contract")
        source = [s for s in items(data["sources"], "sources") if rows(s, "source").get("source_id") == args.source]
        need(len(source) == 1, "select one unique source")
        s = validate_source(source[0])
        print(f"Read-only sandbox target: {s['vendor']} / {s['tenant']} / {s['project']}", file=sys.stderr)
        if s["vendor"] == "ado":
            auth = basic("", prompt_secret("Organization-scoped Work Items (Read) PAT: "))
        else:
            email = input("Personal Atlassian account email: ").strip()
            need(bool(email) and "@" in email, "Atlassian account email required")
            auth = basic(email, prompt_secret("Scoped Jira read API token: "))
        result = collect(data, args.source, ReadOnlyHTTP(s, auth), attest_scope=args.attest_scope,
                         max_items=args.max_items, max_pages=args.max_pages)
        write_new(args.out, result)
        cap = next(s["capture"] for s in result["sources"] if s["source_id"] == args.source)
        print("Capture saved locally. Coverage is NOT inferred from HTTP success.", file=sys.stderr)
        print("Collection status: " + (", ".join(cap["error_codes"]) if cap["error_codes"] else "no transport errors"), file=sys.stderr)
        if "tls_certificate" in cap["error_codes"]:
            print("TLS certificate verification failed. Check Python's trusted CA setup; "
                  "do not disable certificate verification. See docs/live-sandbox-pilot.md.", file=sys.stderr)
        return 1 if cap["error_codes"] or not cap["scope_attested"] else 0
    except (ValueError, TypeError, KeyError, OSError, getpass.GetPassWarning):
        # Avoid echoing source content, credential values, HTTP bodies, URLs or stack traces.
        p.exit(2, "Invalid configuration, credential input or local output path; no successful capture written. Review sandbox settings.\n")


if __name__ == "__main__":
    raise SystemExit(main())
