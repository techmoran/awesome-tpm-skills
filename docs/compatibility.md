# Platform compatibility

The source follows the open Agent Skills format: directories named after the skill, with a SKILL.md containing name and description plus relative references. These skills have no required external tool integration. Compatibility is design intent; native installation and model behavior have not yet been independently verified.

| Environment | Installation | Invocation |
| --- | --- | --- |
| Codex CLI / IDE | Copy to project .agents/skills/ or personal ~/.agents/skills/ | Request by name or select the skill in the client |
| Claude Code | Copy to project .claude/skills/ or personal ~/.claude/skills/ | /executive-program-intelligence or natural language |
| Claude custom skills | Upload one generated skill ZIP via Customize > Skills (if available and enabled) | Enable the skill and ask for its workflow |
| ChatGPT desktop | Use supported local skill creation/import workflow for your version; standalone skills may be available in desktop | Select the skill or ask by name |
| Other Agent Skills clients | Consult client-specific discovery path | Request by name; activation varies |
| Any text-only assistant | Paste SKILL.md and relevant reference manually | Ask it to apply instructions; no native installation implied |

## Copy one skill

After extracting the repository, from its root, run these examples **only after you have reviewed the content**, replacing the project path with your own. Avoid overwriting existing same-name skills; check the destination first.

POSIX shell (Codex project):
```sh
target="/path/to/project/.agents/skills"
mkdir -p "$target"
test ! -e "$target/executive-program-intelligence" && cp -R skills/executive-program-intelligence "$target/"
```
Claude Code: substitute `/path/to/project/.claude/skills` for target.
Windows PowerShell: create the appropriate project folder, then copy the entire skill directory with Copy-Item -Recurse after checking Test-Path. Restart or open a new agent session if skill discovery has not refreshed.

The former executive-status-report skill has been renamed executive-program-intelligence. Remove old installed copies to prevent duplicate activation.

## Package for Claude

Run `python3 scripts/package_skills.py`. Each archive contains exactly one top-level skill folder (with SKILL.md and references). Upload an individual ZIP rather than the repository archive. Access and controls depend on plan and organizational settings.

## Verification

Use the official platform documentation before installing; UI, paths and permissions may change. After installation run nominal, missing-data and permission test fixtures. Record product/version, model, date, prompts and outputs in an evaluation report.

- [Agent Skills specification](https://agentskills.io/specification)
- [OpenAI skill authoring](https://learn.chatgpt.com/docs/build-skills)
- [OpenAI CLI installation guidance](https://developers.openai.com/api/reference/cli)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude custom skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)

## Deterministic handoffs

Any agent that can return JSON can produce a v1.2 proposal. Run the [assembly workflow](../skills/executive-program-intelligence/references/status-record-v1.2.md) locally using Python 3.9+ and the optional validation dependency. Chat-only agents may receive the schema and skill as text, but must not claim local validation was run. Supply only the validated assembled record to the next session. Native activation remains unverified. Fresh manually supplied Gemini proposals were evaluated for the flagship workflow only.
