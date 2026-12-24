# Worked example — Executive Program Intelligence

All dates, organizations, names and figures are fictional, not drawn from employer data.

## Input

Program ORION: deliver an infrastructure expansion. Scope and KPI definitions unchanged. Reporting windows: 2027-04-01–04-07 and 2027-04-08–04-14, calendar days.

| Evidence | Observation |
| --- | --- |
| E1 | Approved plan, Mar 28: launch baseline Apr 21. Milestone owner Imani. No approved rebaseline. |
| E2 | Prior review, Apr 7: forecast Apr 24 (3 days late), completion 60% (60/100 accepted units), quality 92% (92/100 checks), health Amber; approved, evidence-backed recovery plan in progress, not yet verified. |
| E3 | Current review, Apr 14: forecast Apr 28 (7 days late), completion 75% (75/100 accepted units) vs 80% target, quality 98% (98/100 checks) vs 95% target. Prior recovery invalidated by supplier delay; no replacement recovery approved. |
| E4 | Supplier confirmation, Apr 14: required equipment delivery moved from Apr 17 to Apr 24. Imani must validate alternate availability by Apr 16. Supplier delay affects launch; alternate cost and feasibility unknown. |
| E5 | Current commitment ledger, Apr 14: ten commitments due this week, eight accepted on time, two verified missed. |
| E6 | Governance note, Apr 14: alternate supplier requires leadership authorization; sponsor is the decision authority; decision needed Apr 17 to pursue that option. Business impact beyond launch delay not measured. |

## Illustrative executive brief

**Red | Changed from Amber | As of Apr 14.** Delivery completion rose from 60% to 75% (+15 percentage points), still 5 points below target; quality improved 6 points to 98%, 3 above target. Launch forecast moved four days later to Apr 28, seven days after the original and effective approved Apr 21 baseline. There is no approved recovery. Eight of ten due commitments were met (80%); two were missed. [E1–E5]

**Business impact:** Launch delay is forecast; downstream customer or financial impact is unknown. Supplier equipment arrival moved seven days later, affecting launch. [E3, E4, E6]

**Leadership ask:** Sponsor to decide by Apr 17 whether to authorize an alternate supplier (subject to Imani validating availability, feasibility and cost) or request a revised plan acknowledging the delay. This is a pending decision, not an approved order. [E4, E6]

**Next checkpoint:** Imani to validate alternate options by Apr 16; no new date promised. [E4]

## Structured output

The [sample status record](sample-status-record.json) captures the current report including prior comparison and original baseline without assuming historical access. Use its data structure, never its fictional inputs, for live work.

A missing prior record would produce a current-only report, null prior deltas, and a request for the previous snapshot.
