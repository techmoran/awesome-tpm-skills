#!/usr/bin/env python3
"""Offline configuration, privacy and mocked end-to-end tests."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from collect_source import collect
from configure_sources import (build, configured_sources, metadata_candidates, read_json,
                               safe_output, status, verify_metadata, wizard)
from source_adapters import normalize

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/connector-config"
SCRIPT = ROOT / "scripts/configure_sources.py"


class FakeTransport:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def request(self, endpoint, method, query=None, body=None):
        self.calls.append((endpoint, method, query, body))
        return copy.deepcopy(next(self.responses))


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.config = read_json(FIXTURE / "config.json")
        self.program = read_json(FIXTURE / "program.json")
        self.ado = read_json(FIXTURE / "ado-fields.json")
        self.jira = read_json(FIXTURE / "jira-fields.json")
        self.links = read_json(FIXTURE / "jira-links.json")

    def test_generic_config_and_program_keep_independent_inventory(self):
        bundle = build(self.config, self.program)
        self.assertEqual(bundle["program"], self.program)
        self.assertEqual([s["project"] for s in bundle["sources"]], ["ORBIT-DELIVERY", "6001"])
        self.assertEqual(bundle["crosswalk"], [])
        self.assertEqual(bundle["link_reviews"], [])
        self.assertTrue(all(s["capture"] is None for s in bundle["sources"]))
        self.assertEqual(normalize(bundle)["combined_gate"], "blocked")
        self.assertNotIn("RIDGE", json.dumps(bundle))

    def test_reject_credentials_and_unknown_fields(self):
        for key in ("token", "password", "api_key", "url", "allow_write", "headers", "capture"):
            with self.subTest(key=key):
                cfg = copy.deepcopy(self.config)
                cfg["sources"][0][key] = "fictional-not-a-secret"
                with self.assertRaises(ValueError):
                    configured_sources(cfg)

    def test_reject_mode_or_schema_version(self):
        for key, value in (("mode", "production"), ("mode", "read-write"), ("schema_version", "2")):
            with self.subTest(key=key, value=value):
                cfg = copy.deepcopy(self.config)
                cfg[key] = value
                with self.assertRaises(ValueError):
                    configured_sources(cfg)

    def test_reject_duplicate_source_ids(self):
        self.config["sources"][1]["source_id"] = self.config["sources"][0]["source_id"]
        with self.assertRaises(ValueError):
            configured_sources(self.config)

    def test_reject_duplicate_target_case_insensitive(self):
        duplicate = copy.deepcopy(self.config["sources"][0])
        duplicate.update(source_id="another", tenant="FICTIONAL-ORBIT-LAB", project="orbit-delivery")
        self.config["sources"].append(duplicate)
        with self.assertRaises(ValueError):
            configured_sources(self.config)

    def test_multiple_projects_in_same_vendor_allowed(self):
        duplicate = copy.deepcopy(self.config["sources"][0])
        duplicate.update(source_id="operations", project="ORBIT-OPS")
        self.config["sources"].append(duplicate)
        self.assertEqual(len(configured_sources(self.config)), 3)

    def test_reject_unsupported_target_and_bad_identifiers(self):
        for index, key, value in [(0, "tenant", "https://example.invalid/"), (0, "project", "../ops"),
                                  (1, "project", "ORBIT"), (1, "tenant", "site.atlassian.net"),
                                  (0, "vendor", "rally"), (0, "due_field", "bad field"),
                                  (0, "source_id", "../x"), (1, "jira_dependency_type_ids", []),
                                  (1, "jira_dependency_type_ids", ["bad"]), (0, "jira_dependency_type_ids", ["1"])]:
            with self.subTest(key=key, value=value):
                cfg = copy.deepcopy(self.config)
                cfg["sources"][index][key] = value
                with self.assertRaises(ValueError):
                    configured_sources(cfg)

    def test_reject_empty_too_many_sources(self):
        for value in ([], self.config["sources"] * 11):
            self.config["sources"] = value
            with self.assertRaises(ValueError):
                configured_sources(self.config)

    def test_reject_unknown_expectation_source(self):
        self.program["expectations"][0]["tracking_sources"] = ["not-declared"]
        with self.assertRaises(ValueError):
            build(self.config, self.program)

    def test_reject_missing_inventory_duplicate_expectations_bad_date(self):
        for mutation in ("empty", "duplicate", "date", "extra"):
            with self.subTest(mutation=mutation):
                p = copy.deepcopy(self.program)
                if mutation == "empty": p["expectations"] = []
                elif mutation == "duplicate": p["expectations"].append(p["expectations"][0])
                elif mutation == "date": p["as_of"] = "tomorrow"
                else: p["api_token"] = "fictional"
                with self.assertRaises(ValueError):
                    build(self.config, p)

    def test_ado_metadata_only_date_candidates(self):
        r = metadata_candidates("ado", self.ado)
        self.assertEqual([x["id"] for x in r["date_fields"]], ["Custom.CommitmentDue", "System.ChangedDate"])
        self.assertFalse(r["scope_verified"])
        self.assertTrue(r["selection_required"])

    def test_jira_custom_date_and_all_link_types_for_review(self):
        self.jira[0]["private"] = "not exported"
        r = metadata_candidates("jira", self.jira, self.links)
        self.assertEqual([x["id"] for x in r["date_fields"]], ["customfield_11002", "updated"])
        self.assertEqual([x["id"] for x in r["link_types"]], ["12000", "12001"])
        self.assertNotIn("not exported", json.dumps(r))
        self.assertTrue(r["selection_required"])

    def test_bad_metadata_rejected(self):
        for mutation in ("dup", "id", "label"):
            with self.subTest(mutation=mutation):
                data = copy.deepcopy(self.ado)
                if mutation == "dup": data["value"].append(data["value"][0])
                elif mutation == "id": data["value"][0]["referenceName"] = "https://bad.invalid"
                else: data["value"][0]["name"] = "unsafe\nlabel"
                with self.assertRaises(ValueError):
                    metadata_candidates("ado", data)

    def test_mapping_membership_does_not_attest_scope(self):
        specs = configured_sources(self.config)
        for spec, fields, links in ((specs[0], self.ado, None), (specs[1], self.jira, self.links)):
            r = verify_metadata(spec, fields, links)
            self.assertTrue(r["mapping_in_catalog"])
            self.assertFalse(r["scope_verified"])
            self.assertFalse(r["catalog_authenticated"])
            self.assertTrue(r["operator_semantic_review_required"])

    def test_mapping_rejects_missing_date_or_link_type(self):
        specs = configured_sources(self.config)
        with self.assertRaises(ValueError):
            verify_metadata(specs[0], {"value": []})
        with self.assertRaises(ValueError):
            verify_metadata(specs[1], self.jira, {"issueLinkTypes": []})
        with self.assertRaises(ValueError):
            verify_metadata(specs[1], self.jira)

    def test_wizard_two_sources_and_no_capture(self):
        answers = iter(["YES", "ado", "engineering", "fictional-orbit-lab", "ORBIT-DELIVERY",
                        "Custom.CommitmentDue", "y", "jira", "vendor-delivery",
                        "11111111-2222-4333-8444-555555555555", "6001",
                        "customfield_11002", "12000", "n"])
        self.assertEqual(wizard(lambda _: next(answers)), self.config)

    def test_wizard_requires_confirmation(self):
        with self.assertRaises(ValueError):
            wizard(lambda _: "NO")

    def test_safe_output_no_overwrite_and_checkout_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".local").mkdir()
            with self.assertRaises(ValueError):
                safe_output(root / "config.json", self.config)
            output = root / ".local/config.json"
            safe_output(output, self.config)
            self.assertEqual(read_json(output), self.config)
            with self.assertRaises(FileExistsError):
                safe_output(output, self.config)

    def test_read_json_rejects_duplicate_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "duplicate.json"
            path.write_text('{"mode":"one","mode":"two"}')
            with self.assertRaises(ValueError):
                read_json(path)

    def test_cli_rejects_extra_field_without_echo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            self.config["token"] = "fictional-secret-marker"
            path.write_text(json.dumps(self.config))
            result = subprocess.run([sys.executable, str(SCRIPT), "validate", "--config", str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("fictional-secret-marker", result.stdout + result.stderr)

    def test_cli_build_and_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bundle.json"
            run = subprocess.run([sys.executable, str(SCRIPT), "build", "--config", str(FIXTURE/"config.json"),
                                  "--program", str(FIXTURE/"program.json"), "--out", str(out)], capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            run = subprocess.run([sys.executable, str(SCRIPT), "status", "--bundle", str(out)], capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout)["combined_gate"], "blocked")

    def test_mocked_custom_fields_and_status_never_attests(self):
        b = build(self.config, self.program)
        clock = lambda: datetime(2027, 1, 8, 20, tzinfo=timezone.utc)
        stamp = "2027-01-08T19:00:00Z"
        ado = FakeTransport([
            {"queryType": "flat", "asOf": stamp, "workItems": [{"id": 15}]},
            {"count": 1, "value": [{"id": 15, "rev": 2, "fields": {
                "System.TeamProject": "ORBIT-DELIVERY", "System.ChangedDate": stamp,
                "Custom.CommitmentDue": "2027-01-12", "System.AssignedTo": {"displayName": "Fictional A"}},
                "relations": []}]}
        ])
        jira = FakeTransport([{"issues": [{"id": "7001", "fields": {
            "project": {"id": "6001"}, "updated": stamp, "customfield_11002": "2027-01-16",
            "assignee": {"displayName": "Fictional B"}, "issuelinks": []}}], "isLast": True}])
        b = collect(b, "engineering", ado, clock=clock)
        b = collect(b, "vendor-delivery", jira, clock=clock)
        r = normalize(b)
        self.assertEqual([o["due_on"] for o in r["observations"]], ["2027-01-12", "2027-01-16"])
        self.assertIn("customfield_11002", jira.calls[0][3]["fields"])
        summary = status(b)
        self.assertEqual([x["coverage"] for x in summary["sources"]], ["partial", "partial"])
        self.assertEqual([x["records_retrieved"] for x in summary["sources"]], [1, 1])
        self.assertEqual(summary["combined_gate"], "blocked")
        self.assertNotIn("Fictional", json.dumps(summary))
        self.assertNotIn("fictional-orbit-lab", json.dumps(summary))
        self.assertFalse(summary["external_actions_authorized"])


if __name__ == "__main__":
    unittest.main()
