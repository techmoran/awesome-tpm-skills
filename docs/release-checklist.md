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

Proposed public release tag: v0.1.0. Do not tag or publish until approval. First release notes: ten instruction-only skills, synthetic examples, 40 behavioral fixtures, structural validator and per-skill packaging. State runtime test status honestly.

After approval, create a new empty repository in the intended GitHub account. Initialize locally, review git diff --cached, commit and push using your authenticated client. Do not push this review package or claim adoption before the above review.
