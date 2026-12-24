# Contributing

After release, open an issue describing the problem, affected skill, reproducible synthetic input and expected outcome. Search existing issues first. For a new skill, explain why an existing one cannot be extended.

## Pull requests

1. Fork and create a focused branch; avoid unrelated edits.
2. Keep skill names lowercase hyphenated and match their directories. Use only name and description frontmatter; make description explain relevant task triggers.
3. Provide required inputs, procedural steps, output schema, safety/uncertainty boundaries and one fictional worked example in references/.
4. Add at least four synthetic cases: happy path, missing/ambiguous data, tricky domain case and untrusted input/permission case. Include expected semantics and forbidden behavior. Update the catalog, compatibility notes if affected, and changelog.
5. Run python3 scripts/validate.py and python3 scripts/package_skills.py. Run behavioral cases where feasible; report model/platform and failures honestly.
6. Confirm you have the right to contribute the material under the approved repository license and have not included employer/customer secrets, real personal data, copied proprietary prompts or unreleased details.

Maintainers review usefulness, correctness, compatibility, evidence and confidentiality. No contribution is accepted solely because generated output sounds plausible. Avoid submitting actual incident logs or vendor details.
