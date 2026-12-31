# Private release approval checklist

Before public release, the maintainer should review and explicitly approve:

- [ ] Project name, identity, README and scope.
- [ ] All ten skill instructions and synthetic examples; confirm no confidential or employer-owned code, processes, internal metrics or architecture.
- [ ] Relevant employer outside-activity, intellectual property and open-source contribution rules; obtain required approvals.
- [ ] Proposed Apache-2.0 license and copyright/attribution (add the appropriate copyright holder if approved).
- [ ] Static checks and independent behavioral smoke tests on actual target platforms.
- [ ] Scan archive for secrets, personal information and hidden files.
- [ ] Confirm GitHub account, repository visibility, and release tag; create only after explicit approval.
- [ ] Review sponsorship/monetization or other activity with counsel when relevant; no monetization planned here.

Suggested initial GitHub description: Evidence-first AI agent skills for technical program management and infrastructure delivery.

Suggested topics: agent-skills, technical-program-management, tpm, codex, claude, infrastructure, program-management.

Proposed public release tag: v0.1.0. Do not tag or publish until approval. First release notes: ten instruction-only skills, synthetic examples, 70 behavioral fixtures, structural validator and per-skill packaging. State runtime test status honestly.

The private review repository already exists. After approval, verify the intended commit, release checklist and visibility before making it public or tagging a release. Do not claim adoption before independent evidence exists.

- v1.1 release gate: run chained reference and negative handoff tests, then rerun paired ATLAS model evaluations. Document policy profile limitations and both original failures before release.

- v1.2 release gate: review [recorded ATLAS results](../benchmarks/atlas-v11/BENCHMARK_RESULTS.md), run the state-manager tests, run fresh paired model sessions using the proposal workflow, and review policy and evidence-source limitations. Keep private until maintainer approval.
