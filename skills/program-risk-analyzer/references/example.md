# Worked example: Program Risk Intelligence

All data, dates, names and decisions are fictional, not derived from employer information.

## NOVA: five reporting periods

The [NOVA proposals](nova-proposals.json) show a fictional equipment delivery risk and a dependent integration commitment. The initial program uses an ordinal 1–5 likelihood and impact scale, with a named fictional sponsor authorized to accept risk.

| Date | New evidence | R1 state | Score | Review implication |
| --- | --- | --- | --- | --- |
| Feb 1 | Allocation uncertain, P3 I4 | Open risk | 12 (medium) | Proposed alternate allocation; no verified mitigation |
| Feb 8 | Forecast Feb 19 against Feb 12 commitment, P4 I5 | Accepted risk | 20 (high) | Documented temporary acceptance until Feb 10 only; still escalate for high/critical exposure and overdue checkpoint |
| Feb 15 | Shipment commitment missed | Open issue | null | Keep R1 stable; remove likelihood and impact rating pending observed impact assessment; acceptance no longer applies |
| Feb 22 | Alternate allocation confirmed, delivery pending | Open issue | null | Mitigation verified for allocation only; current impact rated 4; issue remains open |
| Feb 28 | Equipment received and accepted by receiving lead | Closed issue | null | Closure evidence recorded; no proof integration milestone M2 was met |

D1 is a linked dependency, not a risk with a numeric probability. Its observation is omitted after the first period, so its current state remains not_reported. When R1 has an active escalation, D1 displays potential upstream exposure. Do not manufacture an integration delay or automatically close D1 when R1 closes.

Example deliverable: On Feb 8, route the high, critical shipment risk to the program sponsor with the documented temporary acceptance and decision checkpoint already overdue; ask the supply lead to validate the alternate before assuming recovery. Identify the downstream M2 evidence gap. The acceptance explicitly does not authorize procurement, a policy waiver, or a rebaseline.

## Reproduce

Read [risk record contract](risk-record.md). Split the array into individual proposal files and run the assembler and validator in sequence. The tests exercise the same inputs plus deliberately invalid mutations. A passing replay establishes consistency, not that the fictional supplier, sponsor or claims exist. No model evaluation was run against these examples.
