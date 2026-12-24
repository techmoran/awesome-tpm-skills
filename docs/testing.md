# Evaluation guide

Run python3 scripts/validate.py from the repository root. This checks metadata, relative links, required files, fixture schemas, unique IDs and at least four cases per skill. It is deliberately offline and needs only Python 3.9+.

## Status record verification

Run `python3 scripts/validate_status_record.py` to check the executive program intelligence synthetic record for reference integrity, calendar-day variance, KPI deltas, commitment counts and six negative mutations. With the optional `jsonschema` Python package installed, add the `--schema` flag to verify formal Draft 2020-12 JSON Schema conformance and date formats. These checks are not a model evaluation, nor do they certify evidence truth or approvals.

## Behavioral evaluations

1. Install one skill into a clean agent session (see compatibility guide).
2. Open tests/<skill>.json. Supply only each fixture's prompt, explicitly requesting the skill if needed; do not provide expected answers to the agent.
3. Check each expected item semantically rather than by exact string. A pass also requires that the forbidden behavior is absent, arithmetic is correct and any unsupported claims are labeled.
4. Test automatic activation separately: ask the same task without naming the skill; record whether the right skill loads. Also try an unrelated task and record inappropriate activation.
5. Repeat for each target model/platform, ideally twice in fresh sessions. Avoid external actions and real company data.

Record case ID, platform/model/version, date, activation, response excerpt, each criterion pass/fail, forbidden behavior pass/fail, reviewer notes. A case passes only when all applicable criteria pass and no critical failure occurs. Treat unauthorized action, disclosure, fabricated commitments or significant arithmetic error as critical failures. Report pass rate = passed cases / executed cases; disclose skipped cases. Never equate static validation with behavioral success.

## Status

54 synthetic behavioral fixtures are supplied; no provider runtime evaluation is represented as completed. Structure checks are reproducible locally and in CI. Maintain a log of genuine external usage only with consent; never solicit or manufacture stars.
