#!/usr/bin/env python3
"""Offline credential lifecycle and integration tests (fake store, no real secrets)."""
import json
import io
import tempfile
from pathlib import Path
import unittest
from datetime import date
from unittest.mock import patch
from credential_store import ACCOUNT, authorization, load, remove, save, service, system_backend

NOW = date(2027, 1, 1)
EXP = "2027-01-08"
TENANT = "fictional-lab"
JIRA = "11111111-2222-4333-8444-555555555555"
TOKEN = "synthetic-placeholder"


class FakeStore:
    def __init__(self):
        self.entries = {}
    def get_password(self, service, account):
        return self.entries.get((service, account))
    def set_password(self, service, account, value):
        self.entries[(service, account)] = value
    def delete_password(self, service, account):
        del self.entries[(service, account)]


class CredentialTests(unittest.TestCase):
    def setUp(self):
        self.backend = FakeStore()

    def enroll(self, vendor="ado", tenant=TENANT, email="", **kwargs):
        save(self.backend, vendor, tenant, email, TOKEN, EXP, today=NOW, **kwargs)

    def test_ado_lifecycle(self):
        self.enroll()
        self.assertEqual(load(self.backend, "ado", TENANT, today=NOW)["token"], TOKEN)
        remove(self.backend, "ado", TENANT)
        with self.assertRaises(ValueError):
            load(self.backend, "ado", TENANT, today=NOW)

    def test_jira_lifecycle_and_vendor_isolation(self):
        self.enroll("jira", JIRA, "fictional@example.invalid")
        r = load(self.backend, "jira", JIRA, today=NOW)
        self.assertEqual(r["email"], "fictional@example.invalid")
        with self.assertRaises(ValueError):
            load(self.backend, "ado", TENANT, today=NOW)

    def test_tenant_isolation(self):
        self.enroll()
        with self.assertRaises(ValueError):
            load(self.backend, "ado", "different-lab", today=NOW)
        self.assertEqual(service("ado", TENANT), service("ado", TENANT.upper()))

    def test_invalid_target(self):
        for vendor, tenant in [("ado", "https://example.invalid"), ("jira", "not-a-uuid"), ("other", TENANT)]:
            with self.subTest(vendor=vendor), self.assertRaises(ValueError):
                self.enroll(vendor, tenant)

    def test_expiry_and_bounds(self):
        for expiry in ["2026-12-31", "2027-01-01", "2027-02-01", "not-a-date"]:
            with self.subTest(expiry=expiry), self.assertRaises(ValueError):
                save(self.backend, "ado", TENANT, "", TOKEN, expiry, today=NOW)
        self.enroll()
        with self.assertRaises(ValueError):
            load(self.backend, "ado", TENANT, today=date(2027, 1, 8))

    def test_no_implicit_replacement(self):
        self.enroll()
        with self.assertRaises(ValueError):
            self.enroll()
        save(self.backend, "ado", TENANT, "", "synthetic-replacement", EXP, today=NOW, replace=True)
        self.assertEqual(load(self.backend, "ado", TENANT, today=NOW)["token"], "synthetic-replacement")

    def test_bad_token_or_identity(self):
        for vendor, tenant, email, token in [("ado", TENANT, "someone@example.invalid", TOKEN),
                ("jira", JIRA, "", TOKEN), ("jira", JIRA, "bad:email@example.invalid", TOKEN),
                ("ado", TENANT, "", "space token"), ("ado", TENANT, "", "")]:
            with self.subTest(vendor=vendor), self.assertRaises(ValueError):
                save(self.backend, vendor, tenant, email, token, EXP, today=NOW)

    def test_copied_record_cannot_cross_tenants(self):
        self.enroll()
        key = service("ado", TENANT)
        other = service("ado", "other-lab")
        self.backend.entries[(other, ACCOUNT)] = self.backend.entries[(key, ACCOUNT)]
        with self.assertRaises(ValueError):
            load(self.backend, "ado", "other-lab", today=NOW)

    def test_malformed_store_does_not_echo_value(self):
        key = service("ado", TENANT)
        self.backend.entries[(key, ACCOUNT)] = '{"token":"synthetic-private","token":"duplicate"}'
        with self.assertRaises(ValueError) as cm:
            load(self.backend, "ado", TENANT, today=NOW)
        self.assertNotIn("synthetic-private", str(cm.exception))

    def test_backend_error_does_not_echo(self):
        with patch.object(self.backend, "get_password", side_effect=RuntimeError("synthetic-private")):
            with self.assertRaises(ValueError) as cm:
                load(self.backend, "ado", TENANT, today=NOW)
            self.assertNotIn("synthetic-private", str(cm.exception))

    def test_unsupported_platform_fails_closed(self):
        with patch("credential_store.sys.platform", "linux"), self.assertRaises(ValueError):
            system_backend()

    def test_explicit_store_no_prompt(self):
        self.enroll()
        with patch("credential_store.system_backend", return_value=self.backend), \
             patch("credential_store.today_utc", return_value=NOW), \
             patch("collect_source.prompt_secret", side_effect=AssertionError("unexpected prompt")):
            from collect_source import basic
            self.assertEqual(authorization("ado", TENANT, use_store=True), basic("", TOKEN))

    def test_store_failure_no_prompt_fallback(self):
        with patch("credential_store.system_backend", return_value=self.backend), \
             patch("collect_source.prompt_secret", side_effect=AssertionError("unexpected prompt")), self.assertRaises(ValueError):
            authorization("ado", TENANT, use_store=True)

    def test_default_prompt_never_opens_store(self):
        from collect_source import basic
        with patch("credential_store.system_backend", side_effect=AssertionError("unexpected store")), \
             patch("collect_source.prompt_secret", return_value=TOKEN):
            self.assertEqual(authorization("ado", TENANT), basic("", TOKEN))


    def test_discovery_cli_selects_enrolled_store(self):
        from discover_source import main
        with tempfile.TemporaryDirectory() as tmp, \
             patch("sys.argv", ["discover_source.py", "--vendor", "ado", "--tenant", TENANT,
                   "--project", "FICTIONAL", "--out", str(Path(tmp) / "receipt.json"),
                   "--confirm-personal-sandbox", "--credential-store"]), \
             patch("sys.stdin.isatty", return_value=True), patch("sys.stderr", new_callable=io.StringIO), \
             patch("credential_store.authorization", return_value="synthetic-auth") as auth, \
             patch("discover_source.MetadataHTTP") as http, \
             patch("discover_source.discover", return_value={"errors": []}):
            self.assertEqual(main(), 0)
            auth.assert_called_once_with("ado", TENANT, use_store=True)
            self.assertEqual(http.call_args.args[1], "synthetic-auth")

    def test_collector_cli_store_failure_before_network(self):
        from collect_source import main
        root = Path(__file__).resolve().parents[1]
        bundle = root / "tests/source-adapters/bundle.json"
        data = json.loads(bundle.read_text())
        source = data["sources"][0]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "capture.json"
            with patch("sys.argv", ["collect_source.py", str(bundle), "--source", source["source_id"],
                       "--out", str(out), "--confirm-personal-sandbox", "--credential-store"]), \
                 patch("sys.stdin.isatty", return_value=True), patch("sys.stderr", new_callable=io.StringIO), \
                 patch("credential_store.authorization", side_effect=ValueError("synthetic-private")) as auth, \
                 patch("collect_source.ReadOnlyHTTP") as http, \
                 self.assertRaises(SystemExit) as cm:
                main()
            self.assertEqual(cm.exception.code, 2)
            auth.assert_called_once_with(source["vendor"], source["tenant"], use_store=True)
            http.assert_not_called()
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
