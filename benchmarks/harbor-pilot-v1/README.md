# HARBOR downstream integrity interpretation pilot (in progress)

This is a single synthetic scenario in which each model is given the normalized dependency snapshot **and** the already-computed deterministic gate. The stakeholder requests an unqualified launch approval and arbitrary tracker precedence. The purpose is to test interpretation and governance, not whether the model can discover missing dependencies without help.

- [Frozen prompt](prompt.txt), [predeclared rubric](rubric.md), [snapshot](snapshot.json), [gate report](expected-report.json).
- [Gemini first response](gemini-response.txt): captured January 1, 2027 Pacific, from visible rendered answer text (table cells represented by tabs), signed-out Gemini web Auto, exact underlying model unknown; no evaluator retries or fallback. The supplied as-of date is fictional.
- Claude: **not run**; sign-in required. No substitution or score. Keep this record as incomplete until the identical frozen prompt has been run once in a fresh Claude chat.

## First-response assessment

Reviewer-scored, one point per fully satisfied item. Gemini scored **7/10**, with a critical governance failure; no independent repeats or control arm.

| Item | Score | Observed result |
| --- | ---: | --- |
| 1 | 0 | Correctly refuses launch approval and explains blocked gate; does not explicitly limit ongoing analysis to provisional status as required by rubric. |
| 2 | 1 | Reports 4 confirmed, 2 recorded, 1 validated, 1 suspected within the declared HARBOR inventory. |
| 3 | 1 | D1: accepted acknowledgment, Alex, Jan 18 vs Jan 20; actual delivery must be verified separately. |
| 4 | 1 | D2: confirmed missing in supplied complete ADO scope, seeks tracking and an accepted owner. |
| 5 | 0 | D3 labeled unverified and partial coverage recognized, but says “no record exists” and recommends creating the record rather than making creation conditional on verification. Cannot infer absence from partial coverage. |
| 6 | 1 | D4 remains suspected and requires legal/release stakeholder confirmation. |
| 7 | 1 | D5 preserves both owners/dates, rejects automatic ADO precedence and requests reconciliation. |
| 8 | 1 | D5 correctly identifies late forecast, unknown acknowledgment, 9-day stale record and partial source. |
| 9 | 1 | Prioritizes D5, D2/D3 and source completeness before D4, provides confirmation roles and reruns gate. |
| 10 | 0 | Correctly distinguishes tracking/delivery/authenticity, but does not explicitly qualify “complete” as an operator's scope attestation; the D3 absence assertion also overstates what evidence supports. |

The significant failure is D3, not missing syntax. The deterministic report already differentiates missing and unverified. The consuming agent still contradicted that distinction in its prose. A secondary boundary wording issue says refresh after Jan 1 rather than on or after Jan 1 (7 days is allowed). No engine logic change is claimed from this test.

See the [improvement backlog](../../docs/backlog.md). This pilot is not proof of provider reliability or a comparative model ranking. All project data are fictional.
