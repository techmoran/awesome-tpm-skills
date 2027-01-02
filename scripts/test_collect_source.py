#!/usr/bin/env python3
"""Mocked HTTP tests only. No real credentials, network, or live organizations."""
import copy
import io
import json
import ssl
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from email.message import Message

from collect_source import (CollectionError, ReadOnlyHTTP, NoRedirect, basic, collect,
                            endpoints, project_ado_item, project_jira_issue, validate_source, write_new)
from source_adapters import normalize
from init_sandbox import build_bundle

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/source-adapters/bundle.json"
CLOCK = lambda: datetime(2027, 1, 8, 19, tzinfo=timezone.utc)


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, endpoint, method, query=None, body=None):
        self.calls.append((endpoint, method, query, body))
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return copy.deepcopy(result)


class Response:
    def __init__(self, request, body, *, status=200, content_type="application/json", url=None):
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = content_type
        self.url = url or request.full_url
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()
    def geturl(self): return self.url
    def read(self, n): return self.body[:n]
    def __enter__(self): return self
    def __exit__(self, *args): pass


class FakeOpener:
    def __init__(self, factory):
        self.factory = factory
        self.requests = []
    def open(self, request, timeout):
        self.requests.append((request, timeout))
        return self.factory(request)


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads(FIXTURE.read_text())
        self.ado = self.bundle["sources"][0]
        self.jira = self.bundle["sources"][1]
        self.jira["tenant"] = "12345678-1234-1234-1234-123456789abc"
        self.ado_raw = copy.deepcopy(self.ado["capture"]["payload"]["batches"][0]["value"])
        self.jira_raw = copy.deepcopy(self.jira["capture"]["payload"]["pages"][0]["response"]["issues"][0])
        self.manifest = {"queryType": "flat", "asOf": "2027-01-08T18:00:00Z", "workItems": [{"id": r["id"]} for r in self.ado_raw]}
        for s in self.bundle["sources"]: s["capture"] = None

    def run_capture(self, src, responses, **kwargs):
        t = FakeTransport(responses)
        b = collect(self.bundle, src, t, clock=CLOCK, **kwargs)
        return b, next(x["capture"] for x in b["sources"] if x["source_id"] == src), t

    def test_ado_query_and_batch_scope(self):
        b, c, t = self.run_capture("ado-ridge", [self.manifest, {"count":3,"value": self.ado_raw}], attest_scope=True)
        self.assertEqual(c["error_codes"], [])
        self.assertTrue(c["scope_attested"])
        self.assertEqual(t.calls[0][0:2], ("wiql","POST"))
        self.assertIn("@project", t.calls[0][3]["query"])
        self.assertEqual(t.calls[1][0:2], ("items","GET"))
        self.assertEqual(t.calls[1][2]["asOf"], self.manifest["asOf"])
        self.assertEqual(t.calls[1][2]["ids"], "101,105,120")
        self.assertEqual(t.calls[1][2]["api-version"], "7.1")
        self.assertIsNone(self.bundle["sources"][0]["capture"])
        self.assertEqual(normalize(b)["source_receipts"][0]["coverage"], "complete")

    def test_jira_pagination_and_token_minimization(self):
        pages = [{"issues":[self.jira_raw],"isLast":False,"nextPageToken":"opaque-secret-page"},
                 {"issues":[],"isLast":True}]
        b,c,t = self.run_capture("jira-ridge", pages, attest_scope=True)
        self.assertEqual(c["error_codes"], [])
        self.assertEqual(t.calls[0][3]["jql"], "project = 700 ORDER BY key ASC")
        self.assertEqual(t.calls[1][3]["nextPageToken"], "opaque-secret-page")
        self.assertNotIn("opaque-secret-page", json.dumps(b))
        self.assertEqual(c["payload"]["pages"][0]["response"]["nextPageToken"], c["payload"]["pages"][1]["request_token"])
        self.assertEqual(normalize(b)["source_receipts"][1]["coverage"], "complete")

    def test_attestation_not_implicit(self):
        b,c,_ = self.run_capture("ado-ridge", [self.manifest, {"count":3,"value":self.ado_raw}])
        self.assertFalse(c["scope_attested"])
        self.assertEqual(normalize(b)["source_receipts"][0]["coverage"], "partial")

    def test_ado_denied_never_empty_complete(self):
        b,c,t = self.run_capture("ado-ridge",[CollectionError("access_denied")],attest_scope=True)
        self.assertEqual(c["error_codes"], ["access_denied"])
        self.assertIsNone(c["payload"])
        self.assertEqual(len(t.calls),1)
        self.assertEqual(normalize(b)["source_receipts"][0]["coverage"],"unavailable")

    def test_ado_omitted_id_is_partial(self):
        b,c,_ = self.run_capture("ado-ridge",[self.manifest,{"count":2,"value":self.ado_raw[:2]}],attest_scope=True)
        self.assertEqual(c["error_codes"], ["other"])
        self.assertEqual(normalize(b)["source_receipts"][0]["coverage"],"partial")

    def test_ado_max_items_truncation(self):
        b,c,t = self.run_capture("ado-ridge",[self.manifest,{"count":1,"value":self.ado_raw[:1]}],max_items=1,attest_scope=True)
        self.assertTrue(c["payload"]["query_limited"])
        self.assertIn("truncated",c["error_codes"])
        self.assertEqual(t.calls[1][2]["ids"],"101")
        self.assertEqual(normalize(b)["source_receipts"][0]["coverage"],"partial")

    def test_ado_missing_as_of(self):
        del self.manifest["asOf"]
        b,c,t = self.run_capture("ado-ridge",[self.manifest,{"count":3,"value":self.ado_raw}],attest_scope=True)
        self.assertIn("other",c["error_codes"])
        self.assertFalse(c["scope_attested"])

    def test_ado_timeout_after_manifest(self):
        b,c,t = self.run_capture("ado-ridge",[self.manifest,CollectionError("timeout")],attest_scope=True)
        self.assertEqual(c["error_codes"],["timeout"])
        self.assertEqual(len(t.calls),2)
        self.assertFalse(c["scope_attested"])
        self.assertEqual(normalize(b)["source_receipts"][0]["coverage"],"unavailable")

    def test_jira_denial_mid_pages_retains_valid_items(self):
        b,c,t = self.run_capture("jira-ridge",[{"issues":[self.jira_raw],"isLast":False,"nextPageToken":"next"},CollectionError("access_denied")],attest_scope=True)
        self.assertIn("access_denied",c["error_codes"])
        self.assertEqual(len(c["payload"]["pages"]),1)
        self.assertEqual(normalize(b)["source_receipts"][1]["coverage"],"partial")

    def test_jira_repeated_token_no_loop(self):
        b,c,t = self.run_capture("jira-ridge",[{"issues":[self.jira_raw],"isLast":False,"nextPageToken":"next"},{"issues":[],"isLast":False,"nextPageToken":"next"}],attest_scope=True)
        self.assertIn("other",c["error_codes"])
        self.assertEqual(len(t.calls),2)
        self.assertFalse(c["scope_attested"])

    def test_jira_page_budget(self):
        b,c,t = self.run_capture("jira-ridge",[{"issues":[self.jira_raw],"isLast":False,"nextPageToken":"next"}],max_pages=1,attest_scope=True)
        self.assertIn("truncated",c["error_codes"])
        self.assertEqual(len(t.calls),1)

    def test_jira_item_budget(self):
        b,c,t = self.run_capture("jira-ridge",[{"issues":[self.jira_raw],"isLast":False,"nextPageToken":"next"}],max_items=1,attest_scope=True)
        self.assertIn("truncated",c["error_codes"])
        self.assertEqual(len(t.calls),1)

    def test_jira_duplicate_id_partial(self):
        b,c,t = self.run_capture("jira-ridge",[{"issues":[self.jira_raw],"isLast":False,"nextPageToken":"next"},{"issues":[self.jira_raw],"isLast":True}],attest_scope=True)
        self.assertEqual(c["error_codes"],["other"])
        self.assertEqual(len(c["payload"]["pages"]),1)

    def test_jira_unexpected_project_discarded(self):
        self.jira_raw["fields"]["project"]["id"] = "999"
        b,c,t = self.run_capture("jira-ridge",[{"issues":[self.jira_raw],"isLast":True}],attest_scope=True)
        self.assertIn("other",c["error_codes"])
        self.assertIsNone(c["payload"])

    def test_ado_unexpected_project_discarded(self):
        self.ado_raw[0]["fields"]["System.TeamProject"] = "other"
        b,c,t = self.run_capture("ado-ridge",[self.manifest,{"count":3,"value":self.ado_raw}],attest_scope=True)
        self.assertIn("other",c["error_codes"])
        self.assertEqual(c["payload"]["batches"],[])

    def test_ado_omit_raw_sensitive_fields(self):
        self.ado_raw[0]["fields"].update({"System.Description":"not collected","System.History":"not collected"})
        self.ado_raw[0]["fields"]["System.AssignedTo"]["uniqueName"] = "private@example.invalid"
        projected = project_ado_item(self.ado_raw[0], self.ado)
        self.assertNotIn("not collected",json.dumps(projected))
        self.assertNotIn("private@example",json.dumps(projected))

    def test_foreign_ado_link_url_not_persisted(self):
        self.ado_raw[0]["relations"][0]["url"] = "https://evil.invalid/secret"
        self.assertIsNone(project_ado_item(self.ado_raw[0],self.ado)["relations"][0]["url"])

    def test_jira_omit_raw_fields_and_email(self):
        self.jira_raw["fields"]["description"] = "not collected"
        self.jira_raw["fields"]["assignee"]["emailAddress"] = "private@example.invalid"
        self.jira_raw["fields"]["issuelinks"][0]["outwardIssue"]["self"] = "https://evil.invalid/secret"
        s = json.dumps(project_jira_issue(self.jira_raw,self.jira))
        for value in ("not collected","private@example","evil.invalid","VEND-5"):
            self.assertNotIn(value,s)

    def test_malformed_due_not_emitted(self):
        self.jira_raw["fields"]["duedate"] = "private arbitrary text"
        with self.assertRaises(ValueError):
            project_jira_issue(self.jira_raw,self.jira)

    def test_allowlisted_hosts_and_methods(self):
        self.assertTrue(endpoints(self.ado)["wiql"].startswith("https://dev.azure.com/fictional-org/RIDGE/"))
        self.assertEqual(endpoints(self.jira)["search"],"https://api.atlassian.com/ex/jira/12345678-1234-1234-1234-123456789abc/rest/api/3/search/jql")
        opener = FakeOpener(lambda r: Response(r,{"ok":True}))
        http = ReadOnlyHTTP(self.ado,basic("","fictional-token"),opener=opener)
        self.assertEqual(http.request("wiql","POST",body={"query":"fictional"}),{"ok":True})
        req,timeout=opener.requests[0]
        self.assertEqual(req.get_method(),"POST")
        self.assertTrue(req.get_header("Authorization").startswith("Basic "))
        self.assertEqual(timeout,15)
        for endpoint,method,body in [("wiql","DELETE",None),("items","POST",{}),("https://evil.invalid","GET",None)]:
            with self.assertRaises(ValueError):
                http.request(endpoint,method,body=body)
        self.assertEqual(len(opener.requests),1)

    def test_redirect_not_followed_by_handler(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,"Found",{}, "https://evil.invalid"))
        opener=FakeOpener(lambda r:Response(r,{},url="https://evil.invalid"))
        with self.assertRaisesRegex(CollectionError,"other"):
            ReadOnlyHTTP(self.ado,basic("","fake"),opener=opener).request("wiql","POST",body={})

    def test_http_error_classification_and_no_retry(self):
        for code, expected in [(401,"access_denied"),(403,"access_denied"),(429,"rate_limited"),(503,"other"),(504,"timeout"),(302,"other")]:
            def fail(req):
                raise HTTPError(req.full_url,code,"secret error",{},io.BytesIO(b"secret body"))
            opener = FakeOpener(fail)
            with self.subTest(code=code), self.assertRaisesRegex(CollectionError,expected):
                ReadOnlyHTTP(self.ado,basic("","fake"),opener=opener).request("wiql","POST",body={})
            self.assertEqual(len(opener.requests),1)

    def test_timeout_and_invalid_json(self):
        def fail(req): raise URLError(TimeoutError())
        for opener, expected in [(FakeOpener(fail),"timeout"),(FakeOpener(lambda r:Response(r,b"not json")),"other"),
                                (FakeOpener(lambda r:Response(r,{},content_type="text/html")),"other"),
                                (FakeOpener(lambda r:Response(r,b"x"* (8*1024*1024+1))),"truncated")]:
            with self.subTest(expected=expected),self.assertRaisesRegex(CollectionError,expected):
                ReadOnlyHTTP(self.ado,basic("","fake"),opener=opener).request("wiql","POST",body={})

    def test_tls_certificate_errors_are_sanitized_and_not_retried(self):
        for wrapped in (False, True):
            def fail(req):
                err = ssl.SSLCertVerificationError(1, "private certificate details")
                raise URLError(err) if wrapped else err
            opener = FakeOpener(fail)
            with self.subTest(wrapped=wrapped), self.assertRaises(CollectionError) as ctx:
                ReadOnlyHTTP(self.ado, basic("", "fake"), opener=opener).request("wiql", "POST", body={})
            self.assertEqual(str(ctx.exception), "tls_certificate")
            self.assertEqual(len(opener.requests), 1)

    def test_tls_failure_blocks_scope_attestation(self):
        b, c, t = self.run_capture("ado-ridge", [CollectionError("tls_certificate")], attest_scope=True)
        self.assertEqual(c["error_codes"], ["tls_certificate"])
        self.assertFalse(c["scope_attested"])
        self.assertIsNone(c["payload"])
        receipt = normalize(b)["source_receipts"][0]
        self.assertEqual(receipt["coverage"], "unavailable")
        self.assertIn("COLLECTION_TLS_CERTIFICATE", receipt["collection_findings"])

    def test_invalid_source_credentials_and_limits(self):
        for source,key,value in [(self.ado,"tenant","evil.invalid/path"),(self.ado,"project","../escape"),
                                 (self.jira,"tenant","mysite.atlassian.net"),(self.jira,"project","700 OR 1=1")]:
            # '..' in this string also contains a slash, which is refused.
            d=copy.deepcopy(source);d[key]=value
            with self.assertRaises(ValueError):validate_source(d)
        with self.assertRaises(ValueError):basic("person","token\n")
        with self.assertRaises(ValueError):collect(self.bundle,"ado-ridge",FakeTransport([]),max_items=1001)
        with self.assertRaises(ValueError):collect(self.bundle,"unknown",FakeTransport([]))

    def test_init_sandbox_no_capture_no_credentials(self):
        b = build_bundle("fictional-org","RIDGE","Microsoft.VSTS.Scheduling.DueDate",
                         "12345678-1234-1234-1234-123456789abc","700",["10000"],"2027-01-08")
        self.assertEqual(len(b["program"]["expectations"]),5)
        self.assertEqual(b["program"]["expectations"][0]["needed_by"],"2027-01-20")
        self.assertTrue(all(x["capture"] is None for x in b["sources"]))
        self.assertEqual(normalize(b)["combined_gate"],"blocked")
        self.assertEqual(b["crosswalk"],[])

    def test_output_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"capture.json"
            write_new(f,{"safe":True})
            with self.assertRaises(FileExistsError):write_new(f,{"safe":False})
            self.assertEqual(json.loads(f.read_text()),{"safe":True})


if __name__ == "__main__":
    unittest.main()
