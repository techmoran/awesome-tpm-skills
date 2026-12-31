# Preliminary benchmark findings — review candidate

These are small paired, manually reviewed synthetic experiments, not a statistically validated benchmark. ORION and VEGA were evaluated with Claude; ATLAS was evaluated with Gemini, using hand-supplied skills and records. Exact model/version, settings and native activation were not independently verified. Scores are reviewer-assigned; ATLAS uses a distinct rubric. Do not pool scores or claim model superiority.

| Scenario | Baseline | Latest tested skill | Observation |
| --- | ---: | ---: | --- |
| ORION | 95 | 97 | Stronger evidence and decision context; new unsupported assumptions |
| VEGA | 95 | 98 | Both passed governance checks; enhanced output better classified decision options |
| ATLAS | 87 | 91 | Baseline mislabeled Week 3 Amber; enhanced output retained Red but failed one semantic field |

ATLAS: six initial v1.0 outputs conformed to JSON Schema, five passed deterministic arithmetic/reference checks. The enhanced Week 3 output used an actual-to-prior-forecast difference in a forecast-to-forecast field with null current forecast. Both tracks retained historical late acceptance evidence without calculating corrected historical counts. Neither track is qualified for unsupervised action.

v1.1 adds a separate contract, policy persistence, scope and history checks, and curated three-period ATLAS reference records. These are constructed regression fixtures, not provider outputs or fresh benchmark scores. For clarity the curated charter explicitly designates the sponsor as funding/recovery approver in addition to the original purchase/rebaseline authority. The new validator deliberately supports one conservative policy profile rather than a general policy engine. It rejects incompatible/custom policies for review; it cannot authenticate evidence or authorize actions.

Rerun the paired ATLAS evaluation with v1.1 after review. Provide both tracks the same new contract and schema, keep raw outputs unchanged, validate each chain, and report failures. Do not attach the reference records to the agents or claim the new revision passed behavioral testing until that test is performed. Raw uploaded reports have not been included in this repository package.
