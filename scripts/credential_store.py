#!/usr/bin/env python3
"""Optional, explicitly selected OS credential store for personal sandbox read tokens."""
import argparse
import getpass
import json
import re
import sys
from datetime import date, datetime, timezone
from program_data_integrity import day, need, obj, reject_duplicates

ACCOUNT = "sandbox-read"
MAX_DAYS = 30


def service(vendor, tenant):
    need(isinstance(tenant, str), "invalid tenant")
    patterns = {"ado": r"[A-Za-z0-9][A-Za-z0-9-]{0,62}",
                "jira": r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"}
    need(isinstance(vendor, str) and vendor in patterns and re.fullmatch(patterns[vendor], tenant),
         "invalid vendor or tenant")
    return "awesome-tpm-skills:v1:" + vendor + ":" + tenant.lower()


def today_utc():
    return datetime.now(timezone.utc).date()


def system_backend():
    # Instantiate a specifically supported native backend; never auto-select or fall
    # back to plaintext, an external plugin, a file, or an environment variable.
    try:
        if sys.platform == "darwin":
            from keyring.backends.macOS import Keyring
            backend = Keyring()
        elif sys.platform == "win32":
            from keyring.backends.Windows import WinVaultKeyring
            backend = WinVaultKeyring()
            backend.persist = "local machine"
        else:
            raise ValueError("unsupported platform")
        need(backend.priority > 0, "native store unavailable")
        return backend
    except Exception:
        raise ValueError("Native credential store unavailable; use interactive prompt mode.") from None


def _call(backend, method, *args):
    try:
        return getattr(backend, method)(*args)
    except Exception:
        raise ValueError("Native credential store operation failed.") from None


def _record(vendor, tenant, email, token, expires_on, today):
    from collect_source import basic
    key = service(vendor, tenant)
    need(isinstance(today, date), "invalid clock")
    expiry = day(expires_on, "expiration")
    need(0 < (expiry - today).days <= MAX_DAYS, "expiration must be 1–30 days ahead in UTC")
    need(isinstance(email, str) and (email == "" if vendor == "ado" else
         bool(re.fullmatch(r"[^\s@:]+@[^\s@:]+", email))), "invalid identity")
    basic(email, token)  # Validate without printing or storing the authorization header.
    return {"schema_version": "1.0", "target": key, "email": email, "token": token,
            "expires_on": expires_on}


def save(backend, vendor, tenant, email, token, expires_on, *, replace=False, today=None):
    value = _record(vendor, tenant, email, token, expires_on, today or today_utc())
    key = value["target"]
    if not replace:
        need(_call(backend, "get_password", key, ACCOUNT) is None, "credential already exists; explicitly replace")
    _call(backend, "set_password", key, ACCOUNT, json.dumps(value, separators=(",", ":")))


def load(backend, vendor, tenant, *, today=None):
    key = service(vendor, tenant)
    raw = _call(backend, "get_password", key, ACCOUNT)
    need(isinstance(raw, str), "no saved credential; enroll or use prompt mode")
    try:
        r = obj(json.loads(raw, object_pairs_hook=reject_duplicates),
                {"schema_version", "target", "email", "token", "expires_on"}, "credential")
        need(r["schema_version"] == "1.0" and r["target"] == key, "credential target mismatch")
        return _record(vendor, tenant, r["email"], r["token"], r["expires_on"], today or today_utc())
    except (ValueError, TypeError, KeyError):
        raise ValueError("Stored credential invalid or expired; replace or use prompt mode.") from None


def remove(backend, vendor, tenant):
    _call(backend, "delete_password", service(vendor, tenant), ACCOUNT)


def authorization(vendor, tenant, *, use_store=False):
    from collect_source import basic, prompt_secret
    service(vendor, tenant)
    if use_store:
        r = load(system_backend(), vendor, tenant)
        return basic(r["email"], r["token"])
    email = "" if vendor == "ado" else input("Personal Atlassian account email: ").strip()
    need(vendor == "ado" or bool(re.fullmatch(r"[^\s@:]+@[^\s@:]+", email)), "Jira email required")
    token = prompt_secret("Organization-scoped Work Items (Read) PAT: " if vendor == "ado"
                          else "Scoped Jira read API token: ")
    return basic(email, token)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["save", "remove"])
    p.add_argument("--vendor", choices=["ado", "jira"], required=True)
    p.add_argument("--tenant", required=True)
    p.add_argument("--expires-on", help="UTC date on which local access stops (YYYY-MM-DD)")
    p.add_argument("--replace", action="store_true")
    p.add_argument("--confirm-personal-sandbox", action="store_true")
    args = p.parse_args()
    try:
        need(args.confirm_personal_sandbox and sys.stdin.isatty(), "private terminal and sandbox confirmation required")
        service(args.vendor, args.tenant)
        if args.action == "save":
            need(args.expires_on is not None and 0 < (day(args.expires_on, "expiration") - today_utc()).days <= MAX_DAYS,
                 "expiration must be 1–30 days ahead")
        else:
            need(not args.replace and args.expires_on is None, "invalid removal arguments")
        print("Local credential target:", args.vendor, "/", args.tenant, file=sys.stderr)
        backend = system_backend()
        if args.action == "remove":
            remove(backend, args.vendor, args.tenant)
            print("Local entry removed. Revoke the token separately at the vendor.", file=sys.stderr)
        else:
            from collect_source import prompt_secret
            email = "" if args.vendor == "ado" else input("Personal Atlassian account email: ").strip()
            token = prompt_secret("Short-lived read-only token: ")
            save(backend, args.vendor, args.tenant, email, token, args.expires_on, replace=args.replace)
            print("Local native credential entry saved; vendor scope and expiration are not verified.", file=sys.stderr)
        return 0
    except (ValueError, TypeError, OSError, EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        p.exit(2, "Credential operation refused or failed. Check native store, sandbox confirmation, expiry and existing entry; no secret printed.\n")


if __name__ == "__main__":
    raise SystemExit(main())
