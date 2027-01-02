#!/usr/bin/env python3
"""Mocked metadata HTTP and receipt-to-configuration checks. No live credentials."""
import copy
import io
import json
import ssl
import unittest
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError

from collect_source import CollectionError, MAX_RESPONSE, basic
from configure_sources import build, reviewed_discovery, wizard_from_discovery
from discover_source import MetadataHTTP, discover, endpoints, target_spec
from test_collect_source import FakeOpener, Response

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/connector-config"
CLOCK = lambda: datetime(2027, 1, 8, 20, tzinfo=timezone.utc)


class FakeMetadata:
    def __init__(self, values):
        self.values = iter(values)
        self.calls = []

    def request(self, op):
        self.calls.append(op)
        value = next(self.values)
        if isinstance(value, Exception):
            raise value
        return copy.deepcopy(value)


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.ado = {"vendor": "ado", "tenant": "fictional-orbit-lab", "project": "ORBIT-DELIVERY",
                    "work_item_type": None}
        self.jira = {"vendor": "jira", "tenant": "11111111-2222-4333-8444-555555555555",
                     "project": "ORB", "work_item_type": None}
        self.ado_fields = json.loads((FIXTURE/"ado-fields.json").read_text())
        self.jira_fields = json.loads((FIXTURE/"jira-fields.json").read_text())
        self.links = json.loads((FIXTURE/"jira-links.json").read_text())
        self.project = {"id": "6001", "key": "ORB", "lead": {"emailAddress": "not-persisted@example.invalid"}}

    def get_receipts(self):
        a = discover(self.ado, FakeMetadata([self.ado_fields]), CLOCK)
        j = discover(self.jira, FakeMetadata([self.project, self.jira_fields, self.links]), CLOCK)
        return [a, j]

    def test_fixed_ado_and_jira_paths(self):
        self.ado["work_item_type"] = "User Story"
        self.assertEqual(endpoints(self.ado), {
            "fields": "https://dev.azure.com/fictional-orbit-lab/ORBIT-DELIVERY/_apis/wit/fields?api-version=7.1",
            "type_fields": "https://dev.azure.com/fictional-orbit-lab/ORBIT-DELIVERY/_apis/wit/workitemtypes/User%20Story/fields?api-version=7.1"})
        self.assertEqual(set(endpoints(self.jira)), {"project", "fields", "links"})
        self.assertTrue(all(u.startswith("https://api.atlassian.com/ex/jira/11111111-2222-4333-8444-555555555555/rest/api/3/") for u in endpoints(self.jira).values()))

    def test_invalid_targets_before_network(self):
        for target, name, value in [(self.ado, "tenant", "https://evil.invalid"), (self.ado, "project", "../other"),
                                    (self.ado, "work_item_type", "Task/../../"),
                                    (self.jira, "tenant", "site.atlassian.net"), (self.jira, "project", "A OR 1"),
                                    (self.jira, "work_item_type", "Task"), (self.jira, "vendor", "other")]:
            with self.subTest(name=name, value=value):
                t = dict(target, **{name: value})
                with self.assertRaises(ValueError):
                    target_spec(t)

    def test_http_only_allowlisted_get_and_no_body(self):
        opener = FakeOpener(lambda r: Response(r, self.ado_fields))
        http = MetadataHTTP(self.ado, basic("", "fictional-token"), opener=opener)
        self.assertEqual(http.request("fields"), self.ado_fields)
        req, timeout = opener.requests[0]
        self.assertEqual(req.get_method(), "GET")
        self.assertIsNone(req.data)
        self.assertEqual(timeout, 15)
        self.assertEqual(req.full_url, endpoints(self.ado)["fields"])
        self.assertTrue(req.get_header("Authorization").startswith("Basic "))
        with self.assertRaises(ValueError):
            http.request("https://evil.invalid")
        self.assertEqual(len(opener.requests), 1)

    def test_http_jira_field_array_required(self):
        http = MetadataHTTP(self.jira, basic("fictional", "fake"),
                            opener=FakeOpener(lambda r: Response(r, self.jira_fields)))
        self.assertEqual(http.request("fields"), self.jira_fields)
        with self.assertRaisesRegex(CollectionError, "invalid_response"):
            http.request("links")

    def test_redirect_and_wrong_content_type_refused(self):
        for factory in (lambda r: Response(r, {}, url="https://evil.invalid"),
                        lambda r: Response(r, {}, content_type="text/html"),
                        lambda r: Response(r, {}, status=204)):
            with self.subTest(factory=factory):
                opener = FakeOpener(factory)
                with self.assertRaisesRegex(CollectionError, "invalid_response"):
                    MetadataHTTP(self.ado, basic("", "fake"), opener=opener).request("fields")
                self.assertEqual(len(opener.requests), 1)

    def test_http_errors_classified_without_body_or_retry(self):
        for code, expected in [(401, "access_denied"), (403, "access_denied"), (404, "not_found"),
                               (429, "rate_limited"), (504, "timeout"), (302, "http_error"), (503, "http_error")]:
            def fail(req):
                raise HTTPError(req.full_url, code, "private-error", {}, io.BytesIO(b"private-body"))
            opener = FakeOpener(fail)
            with self.subTest(code=code), self.assertRaises(CollectionError) as ctx:
                MetadataHTTP(self.ado, basic("", "fake"), opener=opener).request("fields")
            self.assertEqual(str(ctx.exception), expected)
            self.assertEqual(len(opener.requests), 1)

    def test_certificate_timeout_and_connection_errors(self):
        for exc, expected in [(URLError(ssl.SSLCertVerificationError(1, "private-cert")), "tls_certificate"),
                              (ssl.SSLCertVerificationError(1, "private-cert"), "tls_certificate"),
                              (URLError(TimeoutError()), "timeout"), (URLError(OSError("private")), "connection_error")]:
            def fail(req): raise exc
            with self.subTest(expected=expected), self.assertRaises(CollectionError) as ctx:
                MetadataHTTP(self.ado, basic("", "fake"), opener=FakeOpener(fail)).request("fields")
            self.assertEqual(str(ctx.exception), expected)

    def test_response_limit_duplicate_json_and_continuation(self):
        def continued(req):
            r = Response(req, {"value": []})
            r.headers["x-ms-continuationtoken"] = "opaque-private"
            return r
        for f, code in [(lambda req: Response(req, b"x"*(MAX_RESPONSE+1)), "truncated"),
                        (lambda req: Response(req, b'{"value":[],"value":[]}'), "invalid_response"),
                        (continued, "truncated")]:
            with self.subTest(code=code), self.assertRaises(CollectionError) as ctx:
                MetadataHTTP(self.ado, basic("", "fake"), opener=FakeOpener(f)).request("fields")
            self.assertEqual(str(ctx.exception), code)

    def test_ado_date_field_candidates_and_unverified_scope(self):
        http = FakeMetadata([self.ado_fields])
        r = discover(self.ado, http, CLOCK)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["resolved_project"], "ORBIT-DELIVERY")
        self.assertEqual(http.calls, ["fields"])
        self.assertFalse(r["scope_verified"])
        self.assertEqual([x["id"] for x in r["candidates"]["date_fields"]],
                         ["Custom.CommitmentDue", "System.ChangedDate"])

    def test_ado_optional_type_intersection(self):
        self.ado["work_item_type"] = "Task"
        http = FakeMetadata([self.ado_fields, {"count": 1, "value": [{"referenceName": "Custom.CommitmentDue"}]}])
        r = discover(self.ado, http, CLOCK)
        self.assertEqual(http.calls, ["fields", "type_fields"])
        self.assertEqual(r["errors"], [])
        self.assertEqual([x["id"] for x in r["candidates"]["date_fields"]], ["Custom.CommitmentDue"])

    def test_ado_count_mismatch_fails_closed(self):
        self.ado_fields["count"] = 7
        r = discover(self.ado, FakeMetadata([self.ado_fields]), CLOCK)
        self.assertEqual(r["errors"], ["invalid_response"])
        self.assertIsNone(r["candidates"])

    def test_jira_project_key_resolution_and_minimization(self):
        http = FakeMetadata([self.project, self.jira_fields, self.links])
        r = discover(self.jira, http, CLOCK)
        self.assertEqual(http.calls, ["project", "fields", "links"])
        self.assertEqual(r["resolved_project"], "6001")
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["target"]["project"], "ORB")
        self.assertNotIn("not-persisted", json.dumps(r))
        self.assertEqual(r["candidates"]["link_types"][0]["id"], "12000")

    def test_jira_numeric_mismatch_stops_before_catalog(self):
        self.jira["project"] = "999"
        http = FakeMetadata([self.project, self.jira_fields, self.links])
        r = discover(self.jira, http, CLOCK)
        self.assertEqual(r["errors"], ["invalid_response"])
        self.assertEqual(http.calls, ["project"])
        self.assertIsNone(r["candidates"])

    def test_jira_key_mismatch_stops_before_catalog(self):
        self.project["key"] = "OTHER"
        http = FakeMetadata([self.project, self.jira_fields, self.links])
        r = discover(self.jira, http, CLOCK)
        self.assertEqual(r["errors"], ["invalid_response"])
        self.assertEqual(http.calls, ["project"])

    def test_jira_partial_catalog_failure_no_selectable_receipt(self):
        r = discover(self.jira, FakeMetadata([self.project, self.jira_fields, CollectionError("access_denied")]), CLOCK)
        self.assertEqual(r["errors"], ["access_denied"])
        self.assertIsNone(r["resolved_project"])
        self.assertIsNone(r["candidates"])
        self.assertFalse(r["scope_verified"])
        with self.assertRaises(ValueError):
            reviewed_discovery(r)

    def test_wizard_creates_credential_free_config_from_two_receipts(self):
        answers = iter(["YES", "engineering", "Custom.CommitmentDue", "YES",
                        "vendor-delivery", "customfield_11002", "12000", "YES"])
        config = wizard_from_discovery(self.get_receipts(), ask=lambda _: next(answers), show=lambda _: None)
        self.assertEqual(config, json.loads((FIXTURE/"config.json").read_text()))
        b = build(config, json.loads((FIXTURE/"program.json").read_text()))
        self.assertTrue(all(s["capture"] is None for s in b["sources"]))
        self.assertEqual(b["crosswalk"], [])

    def test_invalid_selection_or_unconfirmed_mapping(self):
        for answers in (["YES", "engineering", "unknown"], ["YES", "engineering", "Custom.CommitmentDue", "NO"]):
            it = iter(answers)
            with self.assertRaises(ValueError):
                wizard_from_discovery(self.get_receipts(), ask=lambda _: next(it), show=lambda _: None)

    def test_wizard_rejects_link_not_in_catalog(self):
        answers = iter(["YES", "vendor-delivery", "customfield_11002", "99999"])
        with self.assertRaises(ValueError):
            wizard_from_discovery(self.get_receipts()[1:], ask=lambda _: next(answers), show=lambda _: None)

    def test_tampered_receipts_rejected(self):
        for key, value in [("scope_verified", True), ("resolved_project", "other"), ("errors", ["access_denied"]),
                           ("schema_version", "2"), ("observed_at", "not-a-date")]:
            r = self.get_receipts()[0]
            r[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                reviewed_discovery(r)

    def test_receipt_never_sets_scope_or_owner(self):
        r = self.get_receipts()[1]
        self.assertFalse(r["scope_verified"])
        self.assertFalse(r["candidates"]["scope_verified"])
        self.assertTrue(r["candidates"]["selection_required"])
        self.assertNotIn("owner", r)
        self.assertNotIn("authorization", r)


if __name__ == "__main__":
    unittest.main()
