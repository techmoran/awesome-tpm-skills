# Worked example — recovery decision and escalation

Fictional scenario; all names, dates and figures are invented for testing. This is a separate example, not additional evidence for the original ORION benchmark.

## Input

Program LANTERN, as of 2027-06-02. Approved launch 2027-06-12; forecast 2027-06-18. A required component from the current supplier is now confirmed for June 15. No replacement recovery plan is approved. Alternate supplier availability, cost, qualification and lead time are unknown. Engineering lead Kai is assigned to validate alternate availability by June 3. Sponsor approval is required for purchasing and baseline changes; decision due June 4. The team may request quotations and do internal qualification planning; no execution is authorized by this report. Integration duration is not supplied.

## Illustrative decision analysis

Health: Red (recommended). The launch forecast is six calendar days late; no approved recovery. A component delivery date is not a launch date.

| Option | Benefit | Tradeoff / unknown | Gate |
| --- | --- | --- | --- |
| Continue current supplier | Uses confirmed June 15 delivery | Current forecast June 18; integration duration unverified | Confirm integration plan; preserve approved June 12 baseline |
| Conditional alternate | Might improve component arrival | Availability, qualification, cost and lead time unknown; no recovery date supported | Kai's validation, documented qualification and cost, explicit sponsor authorization before purchase |
| Defer decision | More time to gather evidence | Recovery window may narrow; current forecast remains | Escalate to sponsor by June 4; do not assume approval or deadline shift |

Recommendation: obtain alternate evidence and verify integration dependencies before the June 4 sponsor decision. Do not recommend an unconditional purchase. If no viable alternate is established, ask the sponsor to review the current path and any proposed rebaseline; neither is an approved change.

## Operational follow-up and escalation

| Follow-up | Owner | Date | Acceptance evidence / trigger |
| --- | --- | --- | --- |
| Validate alternate availability | Kai | June 3 (agreed) | Dated supplier confirmation and achievable delivery window; if absent by June 3, flag to sponsor through confirmed escalation route |
| Assess qualification, quote and integration duration | TBD | June 3 (proposed) | Written technical assessment, quote, dependency and duration; if unavailable, identify unresolved decision exposure |
| Decide alternate authorization or request revised plan | Sponsor | June 4 (agreed decision deadline) | Recorded decision and conditions; if missing by June 4, escalate to sponsor and confirm next authorized decision route |

The authority of a backup approver is unknown. The team may request quotes and plan qualification under its supplied delegation; no purchase, baseline shift or external communication has been performed. Drafts below are optional, not sent.

**Owner follow-up draft:** Kai, please confirm alternate availability by June 3, including the supplier's written delivery window. Please flag missing qualification and cost evidence so the sponsor can assess the decision on June 4.

**Sponsor decision draft:** LANTERN is forecast June 18 against June 12. The current supplier confirmed June 15 delivery; alternate availability, qualification, cost and lead time remain unknown. A decision is needed June 4 on the alternate path or a request for a revised plan. No alternate purchase or baseline change is approved.

## JSON compatibility

The existing v1 status record contract remains unchanged. Record supported status, risks, decisions and unknowns using its defined fields; keep richer option tables and draft communications in prose, not invented JSON properties. When JSON-only is requested, return only the schema-conforming record.
