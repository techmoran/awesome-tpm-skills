# v0.2.0 — Program Risk Intelligence (experimental)

This release enhances the existing `program-risk-analyzer` skill without changing its installation name. The v0.1.0 tag and frozen ATLAS benchmark remain unchanged.

- Evidence-backed risk lifecycle, escalation, residual exposure, and scoped acceptance.
- Append-only risk record, deterministic assembler/validator, five fictional NOVA proposals and twelve additional behavioral fixtures (86 total).
- Offline regression suite and GitHub Actions checks; 16 risk tests including 19 invalid mutation subcases. Behavioral fixture integrity is not equivalent to model validation.
- Frozen VELA pilot: 3/3 sequential first-attempt Gemini proposals accepted, zero retries. One synthetic conversation, no control arm or independent repeats; exact model version/settings not recorded. The assembler derives state and governance fields. See [actual results and limitations](benchmarks/vela-risk-v1/BENCHMARK_RESULTS.md) and [offline validation](docs/risk-intelligence-validation.md).

The pilot has a documented semantic limitation: one carried-forward impact rating lacked rating-specific attribution and a closed item retains its historical mitigation label. The validator checks consistency, not source truth, authority or real-world compliance. No autonomous external actions are authorized. All sample data is fictional.

---

# v0.1.0 — experimental baseline

The initial collection contains ten portable AI agent skills for technical program management. The flagship Executive Program Intelligence skill uses the v1.2 workflow: a model produces program intelligence and proposed state changes; a deterministic Python layer assembles historical evidence and commitment state and validates supported governance invariants.

- Ten skill directories, synthetic examples, 74 behavioral test criteria, compatibility guidance, Apache-2.0 license, and individual skill packaging.
- Local checks for v1.0/v1.1 wire records and v1.2 deterministic handoffs.
- Frozen synthetic Gemini pilot: enhanced arm 3/3 first-attempt v1.2 handoffs, baseline arm 2/3, with the rejected proposal preserved. Historical evidence retained exactly in accepted records.
- Reproducible offline benchmark scripts and documented limitations. This is a pilot, not a claim of broad model reliability.

The other nine skills have not received equivalent multi-period behavioral evaluation. The validation gate checks supported invariants; it does not authenticate evidence or authorize external actions. All examples and benchmark data are fictional.
