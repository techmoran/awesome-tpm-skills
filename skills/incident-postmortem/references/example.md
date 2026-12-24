# Worked example — Incident postmortem

All names, dates and figures below are fictional and are not derived from employer data.

## Input

UTC 10:00 error alert, 10:04 rollback initiated, 10:12 error metric returned to threshold, 10:18 synthetic checks passed. 50 failed of 2,000 measured requests. A config change preceded errors; causality unverified.

## Illustrative output

Measured failed requests 2.5% (50/2,000); alert-to-metric recovery 12 min, validation at 18 min. Configuration change is a hypothesis. Action: reproduce in staging and add regression test; owner/due TBD.

## Review

Verify the output against the input; do not infer omitted information. Format a full deliverable using the schema in SKILL.md when executing an actual request.
