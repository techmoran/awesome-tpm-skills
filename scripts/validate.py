#!/usr/bin/env python3
"""Offline structural checks. Behavioral claims require actual model evaluation."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
errors = []
def require(condition, message):
    if not condition:
        errors.append(message)

skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
require(len(skills) >= 10, "Expected at least ten skills.")
seen = set()
count = 0
for skill in skills:
    name = skill.name
    require(bool(NAME.fullmatch(name)) and len(name) <= 64, f"{name}: invalid directory name")
    path = skill / "SKILL.md"
    if not path.is_file():
        errors.append(f"{name}: missing SKILL.md")
        continue
    text = path.read_text(encoding="utf-8")
    front = re.match(r'\A---\nname: (.+)\ndescription: ("[^"\n]+"|[^\n]+)\n---\n', text)
    require(front is not None, f"{name}: expected minimal YAML frontmatter")
    if front:
        require(front.group(1) == name, f"{name}: name mismatch")
        desc = front.group(2).strip('"')
        require(0 < len(desc) <= 1024, f"{name}: invalid description length")
    require(len(text.splitlines()) <= 500, f"{name}: body too long")
    for heading in ("Establish inputs", "Workflow", "Deliverable", "Final quality check"):
        require("## " + heading in text, f"{name}: missing {heading}")
    example = skill / "references/example.md"
    require(example.is_file(), f"{name}: missing synthetic example")
    if example.is_file():
        require("fictional" in example.read_text(encoding="utf-8"), f"{name}: example not labeled fictional")
    require(name in (ROOT / "README.md").read_text(), f"{name}: missing from catalog")
    fixture = ROOT / "tests" / (name + ".json")
    try:
        cases = json.loads(fixture.read_text(encoding="utf-8"))
        require(isinstance(cases, list) and len(cases) >= 4, f"{name}: insufficient fixtures")
        for case in cases:
            count += 1
            require(case["skill"] == name, f"{name}: fixture skill mismatch")
            require(case["id"].startswith(name + "-"), f"{name}: invalid fixture ID")
            require(case["id"] not in seen, f"{name}: duplicate fixture ID")
            seen.add(case["id"])
            require(all(isinstance(case[k], str) and case[k].strip() for k in ("title","prompt","must_not")),
                    f"{name}: empty or invalid fixture fields")
            require(isinstance(case["expected"], list) and bool(case["expected"]) and
                    all(isinstance(x,str) and x.strip() for x in case["expected"]),
                    f"{name}: invalid expected criteria")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"{name}: invalid fixtures: {exc}")
for path in ROOT.rglob("*.md"):
    if "dist" in path.parts:
        continue
    for target in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding="utf-8")):
        if not target.startswith(("https://", "http://", "#", "mailto:")):
            rel = target.split("#",1)[0]
            require((path.parent / rel).exists(), f"{path.relative_to(ROOT)}: broken link {target}")
for fixture in (ROOT/"tests").glob("*.json"):
    require(fixture.stem in {p.name for p in skills}, f"Orphan fixture: {fixture.name}")
if errors:
    print("\n".join("FAIL: " + e for e in errors))
    raise SystemExit(1)
print(f"PASS: {len(skills)} skill directories, {count} behavioral fixtures, metadata and Markdown links.")
print("Behavioral execution: NOT RUN by this validator.")
